"""
Slack Agent - Specialized API Client (v1.0)

CURRENT ARCHITECTURE:
- This is a specialized API client that fetches and processes Slack data
- NO LLM capabilities - pure data fetching and structured response generation
- All reasoning and decision-making is handled by the OrchestratorAgent
- Streams thoughts and actions via WebSocket for real-time visibility

EVOLUTION PLAN (v2.0):
- Will be enhanced with individual LLM capabilities for Slack-specific reasoning
- Will be able to make autonomous decisions about Slack communications
- Will have specialized knowledge about team communication patterns, notification strategies
- Will communicate directly with other agents for complex multi-platform workflows

Current Role: Data Fetcher + API Wrapper
Future Role: Autonomous Slack Communication Specialist Agent
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.brydges.slack import SlackBrydge
from app.models.brydge import Brydge
# from nat.cli.register_workflow import register_function
# from nat.profiler.decorators.function_tracking import track_function
from datetime import datetime


class SlackAgent(BaseAgent):
    """
    Slack Agent - Specialized API Client for Slack Operations
    
    CURRENT IMPLEMENTATION (v1.0):
    - Acts as a specialized API client for Slack operations
    - Fetches data from Slack API and returns structured responses
    - No LLM capabilities - all reasoning handled by OrchestratorAgent
    - Provides real-time streaming of operations via WebSocket
    
    FUTURE IMPLEMENTATION (v2.0):
    - Will have individual LLM capabilities for Slack-specific reasoning
    - Will be able to make autonomous decisions about team communications
    - Will have specialized knowledge about communication patterns, notification strategies
    - Will communicate directly with other agents for complex workflows
    
    Methods:
    - get_conversation_context: Fetch conversation history and context
    - search_messages: Search across Slack conversations
    - get_user_info: Retrieve user profile and status information
    """
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id)
        
        # Query the database for the user's Slack brydge
        self.brydge = db.query(Brydge).filter(
            Brydge.user_id == user_id,
            Brydge.brydge_type == "slack",
            Brydge.is_active == True
        ).first()
        
        if not self.brydge:
            raise ValueError("No active Slack brydge found for user. Please connect your Slack account first.")
        
        # Instantiate SlackBrydge with credentials
        self.slack = SlackBrydge(
            access_token=self.brydge.access_token,
            config=self.brydge.brydge_config
        )
        
        # Store Slack API base URL
        self.base_url = "https://slack.com/api"

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a Slack action based on the context."""
        action = context.get("action")
        
        if action == "get_conversation_context":
            return await self.get_conversation_context(context)
        elif action == "search_messages":
            return await self.search_messages(context)
        elif action == "get_user_info":
            return await self.get_user_info(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")

        # @register_function
        # @track_function
    async def get_conversation_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get conversation context including messages from a specific Slack channel or thread.

        Args:
            context: Dictionary containing:
                - channel_id (str): Slack channel ID (e.g., 'C1234567890')
                - thread_ts (str, optional): Thread timestamp to get thread replies
                - limit (int, optional): Maximum number of messages. Defaults to 50.
                - oldest (str, optional): Only messages after this timestamp

        Returns:
            Dictionary with messages, channel info, and conversation metadata.
        """
        await self.stream_thought("Fetching conversation context from Slack...")
        
        # Extract parameters
        channel_id = context.get("channel_id")
        thread_ts = context.get("thread_ts")
        limit = context.get("limit", 50)
        oldest = context.get("oldest")
        
        if not channel_id:
            raise ValueError("channel_id parameter is required")
        
        # Start action
        step_id = await self.stream_action("get_conversation_context", {
            "channel_id": channel_id,
            "thread_ts": thread_ts,
            "limit": limit
        })
        
        try:
            if thread_ts:
                # Get thread replies
                response = self.slack._make_request(
                    "GET", 
                    f"{self.base_url}/conversations.replies",
                    params={
                        "channel": channel_id,
                        "ts": thread_ts,
                        "limit": limit
                    }
                )
                messages = response.get("messages", [])
                await self.stream_thought(f"Found {len(messages)} messages in thread")
            else:
                # Get channel messages
                messages = self.slack._fetch_conversation_history(
                    channel_id, 
                    oldest_ts=oldest
                )
                # Limit to specified number of messages
                messages = messages[:limit]
                await self.stream_thought(f"Found {len(messages)} messages in channel")
            
            # Fetch channel info
            channel_response = self.slack._make_request(
                "GET", 
                f"{self.base_url}/conversations.info",
                params={"channel": channel_id}
            )
            channel_info = channel_response["channel"]
            
            # Build structured result
            result = {
                "channel_id": channel_id,
                "channel_name": channel_info["name"],
                "is_thread": bool(thread_ts),
                "thread_ts": thread_ts,
                "messages": [
                    {
                        "ts": msg["ts"],
                        "user": msg.get("user", "unknown"),
                        "text": msg["text"],
                        "thread_ts": msg.get("thread_ts"),
                        "reply_count": msg.get("reply_count", 0)
                    }
                    for msg in messages
                ],
                "total_count": len(messages),
                "oldest_ts": messages[-1]["ts"] if messages else None,
                "latest_ts": messages[0]["ts"] if messages else None
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

        # @register_function
        # @track_function
    async def search_messages(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Search for messages across all Slack conversations.

        Args:
            context: Dictionary containing:
                - query (str): Search query string
                - sort (str, optional): Sort order ('timestamp' or 'score'). Defaults to 'score'.
                - count (int, optional): Number of results. Defaults to 20.

        Returns:
            Dictionary with matching messages, total count, and search metadata.
        """
        await self.stream_thought("Searching messages across Slack conversations...")
        
        # Extract parameters
        query = context.get("query")
        sort = context.get("sort", "score")
        count = context.get("count", 20)
        
        if not query:
            raise ValueError("query parameter is required")
        
        # Start action
        step_id = await self.stream_action("search_messages", {
            "query": query,
            "sort": sort,
            "count": count
        })
        
        try:
            # Call Slack search API
            response = self.slack._make_request(
                "GET", 
                f"{self.base_url}/search.messages",
                params={
                    "query": query,
                    "sort": sort,
                    "count": count
                }
            )
            
            messages = response["messages"]["matches"]
            await self.stream_thought(f"Found {len(messages)} messages matching '{query}'")
            
            # Build structured result
            result = {
                "query": query,
                "messages": [
                    {
                        "ts": msg["ts"],
                        "user": msg.get("user", msg.get("username", "unknown")),
                        "text": msg["text"],
                        "channel_id": msg["channel"]["id"],
                        "channel_name": msg["channel"]["name"],
                        "permalink": msg["permalink"],
                        "score": msg.get("score")
                    }
                    for msg in messages
                ],
                "total_count": response["messages"]["total"],
                "sort": sort
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

        # @register_function
        # @track_function
    async def get_user_info(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get information about a Slack user.

        Args:
            context: Dictionary containing:
                - user_id (str): Slack user ID (e.g., 'U1234567890')

        Returns:
            Dictionary with user profile, status, and metadata.
        """
        await self.stream_thought("Fetching Slack user information...")
        
        # Extract parameter
        user_id = context.get("user_id")
        
        if not user_id:
            raise ValueError("user_id parameter is required")
        
        # Start action
        step_id = await self.stream_action("get_user_info", {
            "user_id": user_id
        })
        
        try:
            # Call Slack users API
            response = self.slack._make_request(
                "GET", 
                f"{self.base_url}/users.info",
                params={"user": user_id}
            )
            
            user_data = response["user"]
            await self.stream_thought(f"Retrieved info for user {user_data['name']}")
            
            # Build structured result
            result = {
                "user_id": user_id,
                "name": user_data["name"],
                "real_name": user_data["real_name"],
                "display_name": user_data["profile"]["display_name"],
                "email": user_data["profile"].get("email"),
                "title": user_data["profile"].get("title"),
                "status_text": user_data["profile"].get("status_text"),
                "status_emoji": user_data["profile"].get("status_emoji"),
                "is_admin": user_data.get("is_admin", False),
                "is_bot": user_data.get("is_bot", False),
                "timezone": user_data.get("tz"),
                "avatar_url": user_data["profile"].get("image_192")
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
