from typing import List, Dict, Any
from app.brydges.base import BaseBrydge


class JiraBrydge(BaseBrydge):
    """Jira brydge for fetching tickets and comments"""
    
    def __init__(self, access_token: str, config: Dict[str, Any] = None):
        super().__init__(access_token, config)
        # Jira requires the cloud instance URL
        self.base_url = config.get("base_url", "")
    
    def fetch_data(self) -> List[Dict[str, Any]]:
        """
        Fetch data from Jira
        
        Fetches:
        - Issues/tickets
        - Comments
        - Project descriptions
        """
        all_data = []
        
        # TODO: Implement Jira API calls
        # This is a stub for the MVP
        
        # Example structure:
        # issues = self._fetch_issues()
        # all_data.extend([{"type": "issue", "data": issue} for issue in issues])
        
        return all_data
    
    def parse_documents(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Parse Jira data into documents"""
        documents = []
        
        for item in raw_data:
            if item["type"] == "issue":
                doc = self._parse_issue(item)
                if doc:
                    documents.append(doc)
        
        return documents
    
    def _parse_issue(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Jira issue into document format"""
        issue = item["data"]
        
        # Combine summary and description
        content = f"{issue.get('summary', '')}\n\n{issue.get('description', '')}"
        
        return {
            "source_id": f"jira-{issue['key']}",
            "metadata": {
                "type": "jira_issue",
                "key": issue["key"],
                "status": issue.get("status", ""),
                "priority": issue.get("priority", ""),
                "created": issue.get("created", ""),
                "updated": issue.get("updated", ""),
            }
        }