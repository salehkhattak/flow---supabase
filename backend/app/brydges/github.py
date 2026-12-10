from typing import List, Dict, Any
from app.brydges.base import BaseBrydge
import httpx


class GitHubBrydge(BaseBrydge):
    """GitHub brydge for fetching repositories, issues, PRs, commits, and code"""
    
    BASE_URL = "https://api.github.com"
    
    def fetch_data(self) -> List[Dict[str, Any]]:
        """
        Fetch data from GitHub
        
        Fetches:
        - Repository README files
        - Issues (with comments)
        - Pull Requests (with comments and diff)
        - Recent commits
        - Code files (optional)
        """
        import time
        
        all_data = []
        
        # Get user's repositories
        repos = self._fetch_repositories()
        
        for repo in repos:
            repo_name = f"{repo['owner']['login']}/{repo['name']}"
            print(f"Processing repo: {repo_name}")
            
            try:
                # Fetch README
                readme = self._fetch_readme(repo["owner"]["login"], repo["name"])
                if readme:
                    all_data.append({
                        "type": "readme",
                        "repo": repo,
                        "content": readme,
                    })
                
                # Add small delay to avoid rate limiting
                time.sleep(0.1)
                
                # Fetch issues (with comments)
                issues = self._fetch_issues(repo["owner"]["login"], repo["name"])
                for issue in issues:
                    # Skip PRs (they show up in issues endpoint too)
                    if 'pull_request' not in issue:
                        comments = self._fetch_issue_comments(repo["owner"]["login"], repo["name"], issue["number"])
                        all_data.append({
                            "type": "issue",
                            "repo": repo,
                            "data": issue,
                            "comments": comments
                        })
                        # Small delay between API calls
                        time.sleep(0.1)
                
                # Fetch pull requests
                prs = self._fetch_pull_requests(repo["owner"]["login"], repo["name"])
                for pr in prs:
                    comments = self._fetch_pr_comments(repo["owner"]["login"], repo["name"], pr["number"])
                    diff = self._fetch_pr_diff(repo["owner"]["login"], repo["name"], pr["number"])
                    all_data.append({
                        "type": "pr",
                        "repo": repo,
                        "data": pr,
                        "comments": comments,
                        "diff": diff
                    })
                    # Small delay between API calls
                    time.sleep(0.1)
                
                # Fetch recent commits
                commits = self._fetch_commits(repo["owner"]["login"], repo["name"], limit=20)
                for commit in commits:
                    all_data.append({
                        "type": "commit",
                        "repo": repo,
                        "data": commit
                    })
                
                # Uncomment to enable code file indexing (can be slow for large repos)
                # code_files = self._fetch_code_files(repo["owner"]["login"], repo["name"])
                # all_data.extend([{"type": "code_file", "repo": repo, "data": f} for f in code_files])
                
            except Exception as e:
                print(f"Error processing repo {repo_name}: {e}")
                # Continue with other repos even if one fails
                continue
        
        return all_data
    
    def parse_documents(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Parse GitHub data into documents"""
        documents = []
        
        for item in raw_data:
            item_type = item["type"]
            
            if item_type == "readme":
                doc = self._parse_readme(item)
            elif item_type == "issue":
                doc = self._parse_issue(item)
            elif item_type == "pr":
                doc = self._parse_pr(item)
            elif item_type == "commit":
                doc = self._parse_commit(item)
            elif item_type == "code_file":
                doc = self._parse_code_file(item)
            else:
                continue
            
            if doc:
                documents.append(doc)
        
        return documents
    
    def _fetch_repositories(self) -> List[Dict[str, Any]]:
        """Fetch user's repositories"""
        try:
            response = self._make_request("GET", f"{self.BASE_URL}/user/repos", params={
                "sort": "updated",
                "per_page": 100,
            })
            return response
        except Exception as e:
            print(f"Error fetching repositories: {e}")
            return []
    
    def _fetch_readme(self, owner: str, repo: str) -> str:
        """Fetch repository README"""
        try:
            response = self._make_request("GET", f"{self.BASE_URL}/repos/{owner}/{repo}/readme")
            
            # Decode base64 content
            import base64
            content = base64.b64decode(response["content"]).decode("utf-8")
            return content
        except Exception as e:
            print(f"Error fetching README for {owner}/{repo}: {e}")
            return ""
    
    def _fetch_issues(self, owner: str, repo: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch repository issues"""
        try:
            response = self._make_request("GET", f"{self.BASE_URL}/repos/{owner}/{repo}/issues", params={
                "state": "all",
                "sort": "updated",
                "per_page": limit,
            })
            return response
        except Exception as e:
            print(f"Error fetching issues for {owner}/{repo}: {e}")
            return []
    
    def _fetch_pull_requests(self, owner: str, repo: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch repository pull requests"""
        try:
            response = self._make_request("GET", f"{self.BASE_URL}/repos/{owner}/{repo}/pulls", params={
                "state": "all",
                "sort": "updated",
                "per_page": limit,
            })
            return response
        except Exception as e:
            print(f"Error fetching PRs for {owner}/{repo}: {e}")
            return []
    
    def _fetch_issue_comments(self, owner: str, repo: str, issue_number: int) -> List[Dict[str, Any]]:
        """Fetch comments for an issue"""
        try:
            response = self._make_request(
                "GET",
                f"{self.BASE_URL}/repos/{owner}/{repo}/issues/{issue_number}/comments"
            )
            return response
        except Exception as e:
            print(f"Error fetching comments for issue #{issue_number}: {e}")
            return []
    
    def _fetch_pr_comments(self, owner: str, repo: str, pr_number: int) -> List[Dict[str, Any]]:
        """Fetch comments for a PR"""
        try:
            response = self._make_request(
                "GET",
                f"{self.BASE_URL}/repos/{owner}/{repo}/issues/{pr_number}/comments"
            )
            return response
        except Exception as e:
            print(f"Error fetching PR comments for #{pr_number}: {e}")
            return []
    
    def _fetch_pr_diff(self, owner: str, repo: str, pr_number: int) -> str:
        """Fetch PR diff"""
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/vnd.github.v3.diff"
            }
            with httpx.Client(timeout=30.0) as client:
                response = client.get(
                    f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}",
                    headers=headers
                )
                response.raise_for_status()
                return response.text
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code} fetching PR diff for #{pr_number}: {e.response.text}")
            return ""
        except httpx.ConnectError as e:
            print(f"Connection error fetching PR diff for #{pr_number}: {e}")
            return ""
        except httpx.TimeoutException as e:
            print(f"Timeout error fetching PR diff for #{pr_number}: {e}")
            return ""
        except Exception as e:
            print(f"Error fetching PR diff for #{pr_number}: {e}")
            return ""
    
    def _fetch_commits(self, owner: str, repo: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Fetch recent commits"""
        try:
            response = self._make_request(
                "GET",
                f"{self.BASE_URL}/repos/{owner}/{repo}/commits",
                params={"per_page": limit}
            )
            return response
        except Exception as e:
            print(f"Error fetching commits for {owner}/{repo}: {e}")
            return []
    
    def _fetch_code_files(self, owner: str, repo: str, path: str = "") -> List[Dict[str, Any]]:
        """Fetch code files from repo (OPTIONAL - can be slow)"""
        try:
            response = self._make_request(
                "GET",
                f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}"
            )
            
            files = []
            for item in response:
                if item["type"] == "file":
                    # Only index important files
                    if any(item["name"].endswith(ext) for ext in ['.py', '.js', '.ts', '.java', '.go', '.md', '.yml', '.yaml', '.json']):
                        # Fetch file content
                        file_content = self._fetch_file_content(item["download_url"])
                        if file_content:
                            item["content"] = file_content
                            files.append(item)
                elif item["type"] == "dir" and item["name"] not in ['.git', 'node_modules', '__pycache__', '.venv', 'dist', 'build']:
                    # Recursively fetch from subdirectories (be careful with depth)
                    files.extend(self._fetch_code_files(owner, repo, item["path"]))
            
            return files
        except Exception as e:
            print(f"Error fetching code files: {e}")
            return []
    
    def _fetch_file_content(self, url: str) -> str:
        """Fetch raw file content"""
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(url)
                response.raise_for_status()
                return response.text
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code} fetching file content from {url}: {e.response.text}")
            return ""
        except httpx.ConnectError as e:
            print(f"Connection error fetching file content from {url}: {e}")
            return ""
        except httpx.TimeoutException as e:
            print(f"Timeout error fetching file content from {url}: {e}")
            return ""
        except Exception as e:
            print(f"Error fetching file content from {url}: {e}")
            return ""
    
    def _parse_readme(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse README into document format"""
        repo = item["repo"]
        content = item["content"]
        
        return {
            "source_id": f"github-readme-{repo['id']}",
            "title": f"{repo['full_name']} - README",
            "content": content,
            "url": repo["html_url"],
            "metadata": {
                "type": "readme",
                "repo_name": repo["full_name"],
                "repo_description": repo.get("description", ""),
                "language": repo.get("language", ""),
                "stars": repo.get("stargazers_count", 0),
            }
        }
    
    def _parse_issue(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse issue into document format"""
        repo = item["repo"]
        issue = item["data"]
        comments = item.get("comments", [])
        
        # Combine title, body, and comments
        content = f"{issue['title']}\n\n{issue.get('body', '')}"
        
        if comments:
            content += "\n\nComments:\n"
            for comment in comments[:5]:  # Limit to first 5 comments
                content += f"\n- {comment['user']['login']}: {comment['body'][:200]}\n"
        
        return {
            "source_id": f"github-issue-{issue['id']}",
            "title": f"Issue #{issue['number']}: {issue['title']}",
            "content": content,
            "url": issue["html_url"],
            "metadata": {
                "type": "issue",
                "repo_name": repo["full_name"],
                "number": issue["number"],
                "state": issue["state"],
                "labels": [label["name"] for label in issue.get("labels", [])],
                "created_at": issue["created_at"],
                "updated_at": issue["updated_at"],
                "comments_count": len(comments),
            }
        }
    
    def _parse_pr(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse pull request into document format"""
        repo = item["repo"]
        pr = item["data"]
        comments = item.get("comments", [])
        diff = item.get("diff", "")
        
        # Combine title, body, comments, and diff summary
        content = f"{pr['title']}\n\n{pr.get('body', '')}"
        
        if comments:
            content += "\n\nComments:\n"
            for comment in comments[:5]:
                content += f"\n- {comment['user']['login']}: {comment['body'][:200]}\n"
        
        if diff:
            # Include a summary of the diff, not the full thing (too long)
            lines_changed = len(diff.split('\n'))
            content += f"\n\nCode Changes: {lines_changed} lines changed"
        
        return {
            "source_id": f"github-pr-{pr['id']}",
            "title": f"PR #{pr['number']}: {pr['title']}",
            "content": content,
            "url": pr["html_url"],
            "metadata": {
                "type": "pull_request",
                "repo_name": repo["full_name"],
                "number": pr["number"],
                "state": pr["state"],
                "created_at": pr["created_at"],
                "updated_at": pr["updated_at"],
                "merged": pr.get("merged", False),
                "comments_count": len(comments),
            }
        }
    
    def _parse_commit(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse commit into document format"""
        repo = item["repo"]
        commit = item["data"]
        
        content = f"{commit['commit']['message']}\n\nAuthor: {commit['commit']['author']['name']}\nDate: {commit['commit']['author']['date']}"
        
        return {
            "source_id": f"github-commit-{commit['sha']}",
            "title": f"Commit: {commit['commit']['message'][:50]}...",
            "content": content,
            "url": commit["html_url"],
            "metadata": {
                "type": "commit",
                "repo_name": repo["full_name"],
                "sha": commit["sha"],
                "author": commit['commit']['author']['name'],
                "date": commit['commit']['author']['date'],
            }
        }
    
    def _parse_code_file(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Parse code file into document format"""
        repo = item["repo"]
        file_data = item["data"]
        
        return {
            "source_id": f"github-file-{file_data['sha']}",
            "title": f"{repo['full_name']}/{file_data['path']}",
            "content": file_data.get("content", ""),
            "url": file_data["html_url"],
            "metadata": {
                "type": "code_file",
                "repo_name": repo["full_name"],
                "path": file_data["path"],
                "language": file_data["name"].split('.')[-1] if '.' in file_data["name"] else "unknown"
            }
        }