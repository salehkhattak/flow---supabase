from typing import List, Dict, Any
from app.brydges.base import BaseBrydge


class SlackBrydge(BaseBrydge):
    """Slack brydge for fetching channels and messages across conversations"""

    BASE_URL = "https://slack.com/api"

    def fetch_data(self) -> List[Dict[str, Any]]:
        """
        Fetch data from Slack conversations

        - Lists conversations (public channels, private channels, IMs, MPIMs)
        - Fetches recent messages per conversation
        """
        print("=== SLACK BRYDGE FETCH_DATA CALLED ===")
        print("Starting Slack data fetch...")
        print(f"Access token length: {len(self.access_token) if self.access_token else 0}")
        print(f"Config: {self.config}")
        print(f"Access token (first 20 chars): {self.access_token[:20] if self.access_token else 'None'}")
        
        # Validate access token
        if not self.access_token:
            raise Exception("No access token provided for Slack brydge")
        
        try:
            conversations = self._list_conversations()
            print(f"Found {len(conversations)} conversations")
            
            if not conversations:
                print("WARNING: No conversations found. This might indicate:")
                print("1. Token doesn't have required scopes")
                print("2. Token is invalid or expired")
                print("3. No accessible channels/conversations")
                return []
                
        except Exception as e:
            print(f"ERROR in _list_conversations: {e}")
            print(f"Error type: {type(e).__name__}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            raise e
            
        all_data: List[Dict[str, Any]] = []

        # Load existing watermarks per conversation (last processed ts)
        self._watermarks: Dict[str, str] = {}
        self._updated_watermarks: Dict[str, str] = {}
        if isinstance(self.config, dict):
            self._watermarks = dict(self.config.get("watermarks", {}))

        for conv in conversations:
            conv_id = conv.get("id")
            conv_name = conv.get("name", "unknown")
            if not conv_id:
                print(f"Skipping conversation without ID: {conv}")
                continue

            print(f"Processing conversation: {conv_name} ({conv_id})")
            try:
                # Use watermark for incremental sync
                oldest_ts = self._watermarks.get(conv_id)
                messages = self._fetch_conversation_history(conv_id, oldest_ts=oldest_ts)
                print(f"Found {len(messages)} messages in {conv_name}")
                
                for msg in messages:
                    # Validate message has required fields
                    if not msg.get("ts") or not msg.get("text"):
                        print(f"Skipping message without ts or text: {msg}")
                        continue
                        
                    all_data.append({
                        "type": "message",
                        "conversation": conv,
                        "message": msg,
                    })
                    
            except Exception as conv_error:
                print(f"ERROR processing conversation {conv_name} ({conv_id}): {conv_error}")
                # Continue with other conversations instead of failing completely
                continue

        print(f"Total messages fetched: {len(all_data)}")
        return all_data

    def parse_documents(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Parse Slack messages into standardized documents"""
        documents: List[Dict[str, Any]] = []
        
        print(f"Parsing {len(raw_data)} raw data items into documents")

        for i, item in enumerate(raw_data):
            try:
                if item.get("type") != "message":
                    print(f"Skipping non-message item {i}: {item.get('type')}")
                    continue

                conv = item.get("conversation", {})
                msg = item.get("message", {})

                if not conv or not msg:
                    print(f"Skipping item {i} with missing conversation or message data")
                    continue

                conv_id = conv.get("id", "")
                conv_name = conv.get("name") or self._resolve_dm_name(conv)
                ts = msg.get("ts", "")
                user = msg.get("user") or msg.get("username") or "unknown"
                text = msg.get("text", "")
                thread_ts = msg.get("thread_ts")

                # Skip empty messages
                if not text.strip():
                    print(f"Skipping empty message from {user} in {conv_name}")
                    continue

                # Build URL in Slack client format if possible
                team_id = self.config.get("team_id", "")
                url = f"https://app.slack.com/client/{team_id}/{conv_id}/p{ts.replace('.', '')}" if team_id and conv_id and ts else ""

                title = f"Message in {('#' + conv_name) if conv_name else conv_id}"
                content = text

                metadata: Dict[str, Any] = {
                    "type": "message",
                    "channel_name": f"#{conv_name}" if conv_name else None,
                    "channel_id": conv_id,
                    "user": user,
                    "timestamp": ts,
                    "thread_ts": thread_ts,
                    "is_im": bool(conv.get("is_im")),
                    "is_mpim": bool(conv.get("is_mpim")),
                    "is_private": bool(conv.get("is_private")),
                }

                # Enhanced content for better retrieval
                enhanced_content = self.create_enhanced_content(
                    content=content,
                    title=title,
                    url=url,
                    metadata=metadata,
                )
                
                # Add mention detection to metadata for better prioritization
                metadata["has_mentions"] = "<@" in text or "<!@" in text
                metadata["mention_count"] = text.count("<@") + text.count("<!@")

                documents.append(self.standardize_document(
                    source_id=f"slack-{conv_id}-{ts}",
                    title=title,
                    content=enhanced_content,
                    url=url,
                    metadata=metadata,
                ))
                
            except Exception as parse_error:
                print(f"ERROR parsing document {i}: {parse_error}")
                print(f"Item data: {item}")
                # Continue with other documents instead of failing completely
                continue

        print(f"Successfully parsed {len(documents)} documents from {len(raw_data)} raw items")
        return documents

    def _list_conversations(self) -> List[Dict[str, Any]]:
        """List conversations the token can access"""
        conversations: List[Dict[str, Any]] = []
        cursor = None
        try:
            while True:
                params = {
                    "types": ",".join(["public_channel", "private_channel", "im", "mpim"]),
                    "limit": 200,
                }
                if cursor:
                    params["cursor"] = cursor

                print(f"Calling conversations.list with params: {params}")
                print(f"Making request to: {self.BASE_URL}/conversations.list")
                print(f"Using access token: {self.access_token[:20] if self.access_token else 'None'}...")
                
                try:
                    response = self._make_request("GET", f"{self.BASE_URL}/conversations.list", params=params)
                    print(f"conversations.list response status: {response.get('ok', False)}")
                    print(f"Response keys: {list(response.keys())}")
                    
                    # Check for Slack API errors
                    if not response.get("ok", False):
                        error_msg = response.get("error", "Unknown error")
                        print(f"=== SLACK API ERROR ===")
                        print(f"Error: {error_msg}")
                        print(f"Full response: {response}")
                        print(f"=== END SLACK API ERROR ===")
                        
                        # Provide specific error guidance
                        if error_msg == "invalid_auth":
                            raise Exception("Slack API error: Invalid authentication token. Please reconnect your Slack account.")
                        elif error_msg == "missing_scope":
                            raise Exception("Slack API error: Missing required scopes. Please check your Slack app configuration.")
                        elif error_msg == "account_inactive":
                            raise Exception("Slack API error: Account is inactive. Please check your Slack workspace status.")
                        else:
                            raise Exception(f"Slack API error: {error_msg}")
                    
                    # Check if we got channels
                    channels = response.get("channels", [])
                    print(f"Retrieved {len(channels)} channels in this batch")
                    
                except Exception as api_error:
                    print(f"API request failed: {api_error}")
                    print(f"Error type: {type(api_error).__name__}")
                    raise api_error
                
                channels = response.get("channels", [])
                conversations.extend(channels)

                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break
        except Exception as e:
            print(f"Error listing Slack conversations: {e}")

        return conversations

    def _fetch_conversation_history(self, conv_id: str, oldest_ts: str | None = None) -> List[Dict[str, Any]]:
        """Fetch recent messages for a conversation"""
        messages: List[Dict[str, Any]] = []
        cursor = None
        try:
            # Limit history per conversation to keep sync bounded for MVP
            fetched = 0
            max_messages = int(self.config.get("max_messages_per_conversation", 50))  # Reduced from 200 to 50
            while fetched < max_messages:
                params = {
                    "channel": conv_id,
                    "limit": min(50, max_messages - fetched),  # Reduced from 200 to 50
                }
                if oldest_ts:
                    params["oldest"] = oldest_ts
                if cursor:
                    params["cursor"] = cursor

                response = self._make_request("GET", f"{self.BASE_URL}/conversations.history", params=params)
                msgs = response.get("messages", [])
                messages.extend(msgs)
                fetched += len(msgs)

                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor or len(msgs) == 0:
                    break
            # Update watermark to the latest ts seen
            if messages:
                latest_ts = max((m.get("ts", "0") for m in messages), default="0")
                self._updated_watermarks[conv_id] = latest_ts
        except Exception as e:
            print(f"Error fetching Slack history for {conv_id}: {e}")

        return messages

    def _resolve_dm_name(self, conv: Dict[str, Any]) -> str:
        """Resolve DM/MPIM display name if available"""
        # Fallback: return 'direct-message' or 'group-message' for DMs
        if conv.get("is_im"):
            return "direct-message"
        if conv.get("is_mpim"):
            return "group-message"
        return conv.get("name", "")

    def get_updated_watermarks(self) -> Dict[str, str]:
        """Expose updated watermarks so caller can persist them"""
        return getattr(self, "_updated_watermarks", {})


