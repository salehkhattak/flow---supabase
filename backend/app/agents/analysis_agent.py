from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.services.llm import llm_service
import json
from datetime import datetime


class AnalysisAgent(BaseAgent):
    """
    Agent for synthesizing context from multiple data sources to identify root causes and generate fix strategies.
    
    This agent operates on data passed from other agents (GitHub, Slack, Jira, Confluence, Weaviate)
    and uses NVIDIA Nemotron for deep reasoning and root cause analysis. It generates fix strategies
    with evidence-based confidence scoring and returns structured recommendations.
    """
    
    def __init__(self, execution_id: str, db: Session, user_id: int):
        """Initialize the analysis agent."""
        super().__init__(execution_id, db, user_id)
        self.llm_service = llm_service
        # Note: No brydge query needed since this agent operates on data from other agents
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the appropriate action based on context."""
        action = context.get("action")
        
        if action == "synthesize_context":
            return await self.synthesize_context(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")
    
    async def synthesize_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Synthesize context from multiple data sources to identify root causes and generate fix strategies.

        Args:
            context: Dictionary containing:
                - github_data (dict, optional): Data from GitHubAgent (commits, PRs, files, blame info)
                - slack_data (dict, optional): Data from SlackAgent (conversations, messages, user info)
                - jira_data (dict, optional): Data from JiraAgent (tickets, assignee history)
                - confluence_data (dict, optional): Data from ConfluenceAgent (documentation pages)
                - weaviate_data (dict, optional): Data from WeaviateQueryAgent (semantic search results)
                - problem_description (str): Description of the problem to analyze

        Returns:
            Dictionary with root cause analysis, affected files, fix strategies, and confidence scores.
        """
        await self.stream_thought("Starting cross-source analysis...")
        
        # Extract all data sources from context
        github_data = context.get("github_data")
        slack_data = context.get("slack_data")
        jira_data = context.get("jira_data")
        confluence_data = context.get("confluence_data")
        weaviate_data = context.get("weaviate_data")
        problem_description = context.get("problem_description", "")
        
        # Validate that at least one data source is provided
        available_sources = []
        if github_data:
            available_sources.append("github")
        if slack_data:
            available_sources.append("slack")
        if jira_data:
            available_sources.append("jira")
        if confluence_data:
            available_sources.append("confluence")
        if weaviate_data:
            available_sources.append("weaviate")
        
        # Comment 4: Handle empty-sources case with consistent streaming semantics
        if not available_sources:
            step_id = await self.stream_action("synthesize_context", {"sources": []})
            await self.fail_action(step_id, "No data sources provided")
            raise ValueError("At least one data source must be provided")
        
        step_id = await self.stream_action("synthesize_context", {"sources": available_sources})
        
        try:
            # Build comprehensive context summary
            await self.stream_thought("Gathering context from all sources...")
            formatted_context_summary = self._format_context_summary(context)
            
            # Phase 1: Root Cause Analysis
            await self.stream_thought("Analyzing patterns to identify root cause...")
            
            analysis_prompt = f"""You are an expert software engineer and system analyst. Analyze the following data from multiple sources to identify the root cause of the problem.

Problem Description: {problem_description}

Available Data:
{formatted_context_summary}

Please analyze:
1. What is the root cause of this problem?
2. What evidence supports this conclusion?
3. Are there any patterns across different data sources?
4. What components/files are affected?

Provide a detailed analysis with specific references to the data."""
            
            root_cause_analysis = await self.llm_service.generate_answer(
                query=analysis_prompt,
                system_prompt="You are an expert system analyst specializing in root cause analysis. Provide detailed, evidence-based analysis."
            )
            
            await self.stream_thought("Root cause identified")
            
            # Phase 2: Identify Affected Files and Components
            await self.stream_thought("Identifying affected files and components...")
            
            affected_files_prompt = f"""Based on the root cause analysis and available data, identify all files and components that are affected.

Root Cause Analysis: {root_cause_analysis}

GitHub Data: {self._summarize_github_data(github_data) if github_data else "No GitHub data available"}

Return a JSON list of affected files with format:
[
  {{"file": "path/to/file.py", "reason": "why this file is affected", "priority": "high/medium/low"}},
  ...
]"""
            
            affected_files_response = await self.llm_service.generate_answer(
                query=affected_files_prompt,
                system_prompt="You are an expert code analyst. Return only valid JSON with no additional text."
            )
            
            # Comment 1: Guard type/shape of parsed JSON for affected files
            parsed_affected_files = self._extract_json_from_llm_response(affected_files_response)
            if isinstance(parsed_affected_files, dict):
                # Check for common keys that might contain the files list
                if "files" in parsed_affected_files:
                    affected_files = parsed_affected_files["files"]
                elif "affected_files" in parsed_affected_files:
                    affected_files = parsed_affected_files["affected_files"]
                else:
                    affected_files = []
            elif isinstance(parsed_affected_files, list):
                affected_files = parsed_affected_files
            else:
                affected_files = []
            
            await self.stream_thought(f"Identified {len(affected_files)} affected files")
            
            # Phase 3: Generate Fix Strategies
            await self.stream_thought("Generating fix strategies...")
            
            fix_strategy_prompt = f"""Based on the root cause analysis and affected files, generate multiple fix strategies.

Root Cause: {root_cause_analysis}
Affected Files: {json.dumps(affected_files, indent=2)}

For each strategy, provide:
1. Strategy name
2. Detailed description
3. Implementation steps
4. Pros and cons
5. Estimated complexity (low/medium/high)
6. Estimated impact (low/medium/high)

Return 3-5 strategies ranked by effectiveness.

Return as JSON array:
[
  {{
    "name": "Strategy name",
    "description": "Detailed description",
    "steps": ["step 1", "step 2", ...],
    "pros": ["pro 1", "pro 2", ...],
    "cons": ["con 1", "con 2", ...],
    "complexity": "medium",
    "impact": "high"
  }},
  ...
]"""
            
            strategies_response = await self.llm_service.generate_answer(
                query=fix_strategy_prompt,
                system_prompt="You are an expert solution architect. Return only valid JSON with no additional text."
            )
            
            # Comment 1: Guard type/shape of parsed JSON for strategies
            parsed_strategies = self._extract_json_from_llm_response(strategies_response)
            if isinstance(parsed_strategies, dict):
                # Check for common keys that might contain the strategies list
                if "strategies" in parsed_strategies:
                    strategies = parsed_strategies["strategies"]
                elif "fix_strategies" in parsed_strategies:
                    strategies = parsed_strategies["fix_strategies"]
                else:
                    strategies = []
            elif isinstance(parsed_strategies, list):
                strategies = parsed_strategies
            else:
                strategies = []
            
            await self.stream_thought(f"Generated {len(strategies)} fix strategies")
            
            # Phase 4: Calculate Confidence Scores
            # Comment 2: Cap confidence-scoring LLM calls to maximum number of strategies
            max_strategies_for_scoring = 5
            strategies_to_score = strategies[:max_strategies_for_scoring]
            await self.stream_thought(f"Calculating confidence scores for {len(strategies_to_score)} strategies (capped at {max_strategies_for_scoring})...")
            
            for i, strategy in enumerate(strategies_to_score):
                confidence_prompt = f"""Evaluate the confidence level for this fix strategy based on available evidence.

Strategy: {json.dumps(strategy, indent=2)}
Root Cause Analysis: {root_cause_analysis}
Available Evidence: {formatted_context_summary}

Consider:
- Strength of evidence supporting this approach
- Completeness of information
- Alignment with best practices
- Risk factors

Return a confidence score between 0.0 and 1.0, where:
- 0.9-1.0: Very high confidence (strong evidence, low risk)
- 0.7-0.9: High confidence (good evidence, manageable risk)
- 0.5-0.7: Medium confidence (some evidence, moderate risk)
- 0.3-0.5: Low confidence (weak evidence, high risk)
- 0.0-0.3: Very low confidence (insufficient evidence)

Return only the numeric score."""
                
                confidence_response = await self.llm_service.generate_answer(
                    query=confidence_prompt,
                    system_prompt="You are an expert risk assessor. Return only a numeric score between 0.0 and 1.0."
                )
                
                # Parse confidence score with error handling
                try:
                    confidence_score = float(confidence_response.strip())
                    confidence_score = max(0.0, min(1.0, confidence_score))  # Clamp to 0-1 range
                except (ValueError, AttributeError):
                    confidence_score = 0.5  # Default to medium confidence if parsing fails
                
                strategy["confidence"] = confidence_score
            
            # Sort strategies by confidence score (descending)
            # Note: Only the first max_strategies_for_scoring strategies have confidence scores
            strategies.sort(key=lambda x: x.get("confidence", 0), reverse=True)
            await self.stream_thought("Confidence scoring complete")
            
            # Phase 5: Generate Recommendations
            await self.stream_thought("Generating actionable recommendations...")
            
            # Comment 3: Improve recommendation extraction by requesting structured JSON
            recommendations_prompt = f"""Based on the analysis, provide actionable recommendations for the engineering team.

Root Cause: {root_cause_analysis}
Top Strategy: {json.dumps(strategies[0] if strategies else {}, indent=2)}
Affected Files: {json.dumps(affected_files, indent=2)}

Return a JSON object with the following structure:
{{
  "immediate": ["action 1", "action 2", ...],
  "short_term": ["action 1", "action 2", ...],
  "long_term": ["action 1", "action 2", ...],
  "monitoring": ["action 1", "action 2", ...],
  "testing": ["action 1", "action 2", ...]
}}

Each array should contain specific, actionable recommendations as strings."""
            
            recommendations_response = await self.llm_service.generate_answer(
                query=recommendations_prompt,
                system_prompt="You are an expert engineering advisor. Return only valid JSON with no additional text."
            )
            
            await self.stream_thought("Recommendations generated")
            
            # Try to parse structured JSON recommendations
            structured_recommendations = self._extract_json_from_llm_response(recommendations_response)
            if isinstance(structured_recommendations, dict) and all(
                key in structured_recommendations for key in ["immediate", "short_term", "long_term", "monitoring", "testing"]
            ):
                # Use the structured JSON directly
                recommendations = structured_recommendations
            else:
                # Fallback to heuristic extraction
                recommendations = {
                    "immediate": self._extract_recommendations_by_type(recommendations_response, "immediate"),
                    "short_term": self._extract_recommendations_by_type(recommendations_response, "short-term"),
                    "long_term": self._extract_recommendations_by_type(recommendations_response, "long-term"),
                    "monitoring": self._extract_recommendations_by_type(recommendations_response, "monitoring"),
                    "testing": self._extract_recommendations_by_type(recommendations_response, "testing")
                }
            
            # Build structured result
            result = {
                "root_cause": {
                    "summary": self._extract_summary_from_analysis(root_cause_analysis),
                    "detailed_analysis": root_cause_analysis,
                    "evidence": {
                        "github": self._extract_evidence_from_source(github_data, "GitHub") if github_data else None,
                        "slack": self._extract_evidence_from_source(slack_data, "Slack") if slack_data else None,
                        "jira": self._extract_evidence_from_source(jira_data, "Jira") if jira_data else None,
                        "confluence": self._extract_evidence_from_source(confluence_data, "Confluence") if confluence_data else None,
                        "weaviate": self._extract_evidence_from_source(weaviate_data, "Weaviate") if weaviate_data else None
                    }
                },
                "affected_files": affected_files,
                "fix_strategies": strategies,
                "recommendations": recommendations,
                "confidence": {
                    "overall": sum(s.get("confidence", 0) for s in strategies[:3]) / min(3, len(strategies)) if strategies else 0,
                    "data_completeness": len(available_sources) / 5.0  # Score based on number of data sources
                },
                "sources_analyzed": available_sources,
                "analysis_timestamp": datetime.utcnow().isoformat()
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
    
    def _format_context_summary(self, context: Dict[str, Any]) -> str:
        """Format all context data into a readable string for LLM."""
        summary_parts = []
        
        if context.get("github_data"):
            summary_parts.append("=== GITHUB DATA ===")
            summary_parts.append(self._summarize_github_data(context["github_data"]))
        
        if context.get("slack_data"):
            summary_parts.append("=== SLACK DATA ===")
            summary_parts.append(self._summarize_slack_data(context["slack_data"]))
        
        if context.get("jira_data"):
            summary_parts.append("=== JIRA DATA ===")
            summary_parts.append(self._summarize_jira_data(context["jira_data"]))
        
        if context.get("confluence_data"):
            summary_parts.append("=== CONFLUENCE DATA ===")
            summary_parts.append(self._summarize_confluence_data(context["confluence_data"]))
        
        if context.get("weaviate_data"):
            summary_parts.append("=== WEAVIATE DATA ===")
            summary_parts.append(self._summarize_weaviate_data(context["weaviate_data"]))
        
        return "\n\n".join(summary_parts)
    
    def _summarize_github_data(self, github_data: Dict[str, Any]) -> str:
        """Summarize GitHub data for context."""
        summary = []
        
        if github_data.get("commits"):
            summary.append(f"Recent commits: {len(github_data['commits'])} commits")
            for commit in github_data["commits"][:3]:  # Show first 3
                summary.append(f"  - {commit.get('sha', '')[:8]}: {commit.get('message', '')[:100]}")
        
        if github_data.get("prs"):
            summary.append(f"Related PRs: {len(github_data['prs'])} PRs")
            for pr in github_data["prs"][:3]:  # Show first 3
                summary.append(f"  - PR #{pr.get('number', '')}: {pr.get('title', '')}")
        
        if github_data.get("files"):
            summary.append(f"Modified files: {len(github_data['files'])} files")
            for file in github_data["files"][:5]:  # Show first 5
                summary.append(f"  - {file.get('filename', '')}")
        
        return "\n".join(summary) if summary else "No GitHub data available"
    
    def _summarize_slack_data(self, slack_data: Dict[str, Any]) -> str:
        """Summarize Slack data for context."""
        summary = []
        
        if slack_data.get("messages"):
            summary.append(f"Messages: {len(slack_data['messages'])} messages")
            for msg in slack_data["messages"][:3]:  # Show first 3
                summary.append(f"  - {msg.get('user', 'Unknown')}: {msg.get('text', '')[:100]}")
        
        if slack_data.get("conversations"):
            summary.append(f"Conversations: {len(slack_data['conversations'])} conversations")
        
        return "\n".join(summary) if summary else "No Slack data available"
    
    def _summarize_jira_data(self, jira_data: Dict[str, Any]) -> str:
        """Summarize Jira data for context."""
        summary = []
        
        if jira_data.get("tickets"):
            summary.append(f"Tickets: {len(jira_data['tickets'])} tickets")
            for ticket in jira_data["tickets"][:3]:  # Show first 3
                summary.append(f"  - {ticket.get('key', '')}: {ticket.get('summary', '')}")
        
        return "\n".join(summary) if summary else "No Jira data available"
    
    def _summarize_confluence_data(self, confluence_data: Dict[str, Any]) -> str:
        """Summarize Confluence data for context."""
        summary = []
        
        if confluence_data.get("pages"):
            summary.append(f"Pages: {len(confluence_data['pages'])} pages")
            for page in confluence_data["pages"][:3]:  # Show first 3
                summary.append(f"  - {page.get('title', '')}")
        
        return "\n".join(summary) if summary else "No Confluence data available"
    
    def _summarize_weaviate_data(self, weaviate_data: Dict[str, Any]) -> str:
        """Summarize Weaviate data for context."""
        summary = []
        
        if weaviate_data.get("results"):
            summary.append(f"Search results: {len(weaviate_data['results'])} results")
            for result in weaviate_data["results"][:3]:  # Show first 3
                summary.append(f"  - {result.get('title', '')} (confidence: {result.get('confidence', 0):.2f})")
        
        return "\n".join(summary) if summary else "No Weaviate data available"
    
    def _extract_json_from_llm_response(self, response: str) -> Any:
        """Extract JSON from LLM response, handling markdown code blocks."""
        if not response:
            return None
        
        # Try to parse as JSON directly
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON from markdown code blocks
        import re
        json_pattern = r'```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```'
        matches = re.findall(json_pattern, response, re.DOTALL)
        
        for match in matches:
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue
        
        # Try to find JSON-like structures without code blocks
        json_pattern = r'(\{.*?\}|\[.*?\])'
        matches = re.findall(json_pattern, response, re.DOTALL)
        
        for match in matches:
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue
        
        return None
    
    def _extract_summary_from_analysis(self, analysis: str) -> str:
        """Extract a brief summary from the detailed analysis."""
        # Take the first sentence or first 200 characters
        sentences = analysis.split('. ')
        if sentences:
            summary = sentences[0]
            if not summary.endswith('.'):
                summary += '.'
            return summary[:200]
        return analysis[:200]
    
    def _extract_evidence_from_source(self, data: Dict[str, Any], source_name: str) -> str:
        """Extract evidence from a specific data source."""
        if not data:
            return f"No {source_name} data available"
        
        # Create a brief summary of key evidence
        evidence_parts = []
        
        if source_name == "GitHub" and data.get("commits"):
            evidence_parts.append(f"Recent commits show changes in {len(data['commits'])} commits")
        
        if source_name == "Slack" and data.get("messages"):
            evidence_parts.append(f"Team discussions include {len(data['messages'])} relevant messages")
        
        if source_name == "Jira" and data.get("tickets"):
            evidence_parts.append(f"Related tickets: {len(data['tickets'])} issues")
        
        if source_name == "Confluence" and data.get("pages"):
            evidence_parts.append(f"Documentation includes {len(data['pages'])} relevant pages")
        
        if source_name == "Weaviate" and data.get("results"):
            evidence_parts.append(f"Semantic search found {len(data['results'])} related documents")
        
        return "; ".join(evidence_parts) if evidence_parts else f"{source_name} data available but no specific evidence extracted"
    
    def _extract_recommendations_by_type(self, recommendations: str, rec_type: str) -> List[str]:
        """Extract recommendations of a specific type from the recommendations text."""
        # Simple extraction based on keywords - in a real implementation, this could be more sophisticated
        lines = recommendations.split('\n')
        relevant_lines = []
        
        type_keywords = {
            "immediate": ["immediate", "right now", "urgent", "asap"],
            "short-term": ["short-term", "next 1-2 days", "this week", "soon"],
            "long-term": ["long-term", "preventive", "future", "ongoing"],
            "monitoring": ["monitor", "watch", "track", "observe"],
            "testing": ["test", "verify", "validate", "check"]
        }
        
        keywords = type_keywords.get(rec_type, [])
        
        for line in lines:
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in keywords):
                # Clean up the line
                clean_line = line.strip('- •*').strip()
                if clean_line and len(clean_line) > 10:  # Filter out very short lines
                    relevant_lines.append(clean_line)
        
        return relevant_lines[:5]  # Limit to 5 recommendations per type
