"""
LLM Query Rewriting Tool - Consolidated Implementation
Takes natural language queries and generates structured execution plans.
"""

import os
import json
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

from tools.knowledge_graph_tools import (
    get_user_identities,
    list_open_issues,
    list_unread_emails,
    list_recent_chats,
    get_project_progress,
    get_code_coverage_goal_progress
)

try:
    import google.genai as genai
    LLM_AVAILABLE = True
    USE_NEW_API = True
except ImportError:
    try:
        import google.generativeai as genai
        LLM_AVAILABLE = True
        USE_NEW_API = False
    except ImportError:
        LLM_AVAILABLE = False
        USE_NEW_API = False


class QueryRewriter:
    """Main class for query rewriting using LLM."""
    
    TOOLS = {
        "get_user_identities": {
            "description": "Finds all identities of a given user across various integrated tools",
            "parameters": ["user_name"]
        },
        "list_open_issues": {
            "description": "Retrieves all open issues assigned to a specific user identity within a given tool",
            "parameters": ["tool_id", "user_identity"]
        },
        "list_unread_emails": {
            "description": "Lists all unread emails for a given user identity",
            "parameters": ["user_identity"]
        },
        "list_recent_chats": {
            "description": "Retrieves recent chat messages for a user identity from a specific tool since a given date",
            "parameters": ["tool_id", "user_identity", "since_date"]
        },
        "get_project_progress": {
            "description": "Provides a summary of the current progress for a specified project",
            "parameters": ["project_name"]
        },
        "get_code_coverage_goal_progress": {
            "description": "Returns the current progress towards the company's code coverage goal",
            "parameters": []
        }
    }
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-1.5-flash"):
        """
        Initialize the Query Rewriter.
        
        Args:
            api_key: Google Gemini API key. If None, reads from GEMINI_API_KEY environment variable.
            model: Gemini model to use (default: gemini-1.5-flash)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", model)
        self.use_llm = LLM_AVAILABLE and self.api_key is not None
        
        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "query_rewriting_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                self.prompt_template = f.read()
        except FileNotFoundError:
            self.prompt_template = """Generate a step-by-step execution plan for the query: {query}
Available tools: {tools}
Entities: {entities}
User name: {user_name}

Return ONLY a JSON array of plan steps."""
        
        self.use_new_api = USE_NEW_API
        if self.use_llm:
            try:
                if USE_NEW_API:
                    self.client = genai.Client(api_key=self.api_key)
                else:
                    genai.configure(api_key=self.api_key)
                    self.client = genai.GenerativeModel(self.model)
            except Exception as e:
                print(f"Warning: Failed to initialize LLM client: {e}")
                self.use_llm = False
                self.client = None
                self.use_new_api = False
        else:
            self.client = None
            self.use_new_api = False
    
    def extract_entities(self, query: str) -> Dict:
        """
        Extract entities from the query (person names, project names, dates, etc.).
        
        Args:
            query: The natural language query
            
        Returns:
            Dictionary of extracted entities
        """
        entities = {}
        query_lower = query.lower()
        
        project_match = re.search(r"\bproject\s+([A-Z][a-zA-Z0-9\s]+?)(?:\s|\.|$|for|summary|status|progress)", query, re.IGNORECASE)
        if project_match:
            project_name = project_match.group(1).strip()
            project_name = re.sub(r'\s+(summary|status|progress|report).*$', '', project_name, flags=re.IGNORECASE)
            if "project" not in project_name.lower():
                project_name = f"Project {project_name}"
            entities["project_name"] = project_name
        
        if not entities.get("project_name"):
            person_match = re.search(r"for\s+([A-Za-z][a-z]+(?:\s+[A-Za-z][a-z]+){0,2})(?=\s+(?:across|all|in|from|with|on|at|for|the|a|an|systems?|items?|tasks?|open|closed|unread|emails?|chats?|messages?)\b|$|\.|,)", query, re.IGNORECASE)
            if person_match:
                person_name = person_match.group(1).strip()
                words = person_name.split()
                if len(words) <= 3 and not any(word.lower() in ['project', 'phoenix', 'alpha', 'beta'] for word in words):
                    entities["person"] = " ".join(word.capitalize() for word in words)
        
        if not entities.get("person") and not entities.get("project_name"):
            person_match = re.search(r"\b(?:of|for)\s+([a-zA-Z][a-z]+(?:\s+[A-Za-z][a-z]+){0,2})(?:\s|$|\.|,)", query, re.IGNORECASE)
            if person_match:
                person_name = person_match.group(1).strip()
                words = person_name.split()
                if len(words) <= 3 and not any(word.lower() in ['me', 'the', 'a', 'an', 'my', 'i', 'show', 'list', 'give', 'project', 'phoenix', 'alpha', 'beta'] for word in words):
                    entities["person"] = " ".join(word.capitalize() for word in words)
        
        if not entities.get("person") and not entities.get("project_name"):
            person_match = re.search(r"^([A-Za-z][a-z]+(?:\s+[A-Za-z][a-z]+){0,2})\s+(?:unread|open|pending|recent|follow)", query, re.IGNORECASE)
            if person_match:
                person_name = person_match.group(1).strip()
                words = person_name.split()
                if len(words) <= 3 and not any(word.lower() in ['give', 'show', 'list', 'find', 'get', 'project'] for word in words):
                    entities["person"] = " ".join(word.capitalize() for word in words)
        
        if not entities.get("person") and re.search(r"\b(my|me|i)\b", query_lower):
            entities["is_current_user"] = True
        
        date_match = re.search(r"since\s+(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})", query, re.IGNORECASE)
        if date_match:
            entities["date"] = self._normalize_date(date_match.group(1))
        else:
            if re.search(r"\btoday\b", query_lower):
                entities["date"] = datetime.now().strftime("%Y-%m-%d")
            else:
                date_match = re.search(r"(?:for\s+)?last\s+(?:(\d+)\s+)?(?:one\s+)?(week|month|day|weeks?|months?|days?)", query, re.IGNORECASE)
                if date_match:
                    number = date_match.group(1)
                    unit = date_match.group(2).lower() if date_match.group(2) else None
                    entities["date"] = self._normalize_relative_date(number, unit)
        
        tool_match = re.search(r"(slack|jira|email|teams|google\s+drive)", query, re.IGNORECASE)
        if tool_match:
            entities["tool"] = tool_match.group(1).lower()
        
        return entities
    
    def _normalize_date(self, date_str: str) -> str:
        """Normalize date string to YYYY-MM-DD format."""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return date_str
        except ValueError:
            try:
                dt = datetime.strptime(date_str, "%m/%d/%Y")
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                return (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    
    def _normalize_relative_date(self, number: Optional[str], unit: Optional[str]) -> str:
        """Normalize relative date to YYYY-MM-DD format."""
        num = int(number) if number else 1
        unit_lower = unit.lower() if unit else "week"
        
        if "week" in unit_lower:
            days = num * 7
        elif "month" in unit_lower:
            days = num * 30
        elif "day" in unit_lower:
            days = num
        else:
            days = 7
        
        return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    
    def _replace_placeholders(self, steps: List[Dict], entities: Dict, user_name: Optional[str]) -> List[Dict]:
        """Replace placeholders in tool_call with actual values from entities."""
        processed_steps = []
        
        person_name = user_name or entities.get("person")
        if person_name:
            if person_name.islower() and len(person_name.split()) == 1:
                person_name = person_name.capitalize()
        elif entities.get("is_current_user") and user_name:
            person_name = user_name
        
        project_name = entities.get("project_name")
        date_value = entities.get("date")
        if not date_value:
            date_value = datetime.now().strftime("%Y-%m-%d")
        
        for step in steps:
            processed_step = step.copy()
            
            if "tool_call" in processed_step:
                tool_call = processed_step["tool_call"]
                
                if person_name:
                    tool_call = re.sub(r'<person>|<user_name>', f'"{person_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'user_name=<person>|user_name=<user_name>', f'user_name="{person_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'user_name="<person>"|user_name="<user_name>"', f'user_name="{person_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'user_name=([^",)\s]+)(?=[,)])', f'user_name="{person_name}"', tool_call)
                else:
                    if user_name:
                        tool_call = re.sub(r'<person>|<user_name>', f'"{user_name}"', tool_call, flags=re.IGNORECASE)
                        tool_call = re.sub(r'user_name=<person>|user_name=<user_name>', f'user_name="{user_name}"', tool_call, flags=re.IGNORECASE)
                        tool_call = re.sub(r'user_name="<person>"|user_name="<user_name>"', f'user_name="{user_name}"', tool_call, flags=re.IGNORECASE)
                
                if project_name:
                    tool_call = re.sub(r'<project>|<project_name>', f'"{project_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'project_name=([^",)]+)', f'project_name="{project_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'project_name="<project>"|project_name="<project_name>"', f'project_name="{project_name}"', tool_call, flags=re.IGNORECASE)
                    tool_call = re.sub(r'get_project_progress\(([^")]+)\)', f'get_project_progress("{project_name}")', tool_call, flags=re.IGNORECASE)
                
                tool_call = re.sub(r'since_date=<today>|since_date=<date>', f'since_date="{date_value}"', tool_call, flags=re.IGNORECASE)
                tool_call = re.sub(r'since_date="<today>"|since_date="<date>"', f'since_date="{date_value}"', tool_call, flags=re.IGNORECASE)
                tool_call = re.sub(r'<today>|<date>', f'"{date_value}"', tool_call, flags=re.IGNORECASE)
                if '<today>' not in tool_call and '<date>' not in tool_call:
                    tool_call = re.sub(r'since_date=([^",)\s]+)(?=[,)])', f'since_date="{date_value}"', tool_call)
                
                tool_call = re.sub(r'tool_id=tool_id', 'tool_id', tool_call, flags=re.IGNORECASE)
                tool_call = re.sub(r'user_identity=user_identity', 'user_identity', tool_call, flags=re.IGNORECASE)
                
                tool_call = re.sub(r'user_name=([^",)\s]+)(?=[,)])', r'user_name="\1"', tool_call)
                tool_call = re.sub(r'since_date=([^",)\s]+)(?=[,)])', r'since_date="\1"', tool_call)
                tool_call = re.sub(r'project_name=([^",)\s]+)(?=[,)])', r'project_name="\1"', tool_call)
                
                processed_step["tool_call"] = tool_call
            
            processed_steps.append(processed_step)
        
        return processed_steps
    
    def generate_plan(self, query: str, user_name: Optional[str] = None) -> Dict:
        """
        Generate a structured execution plan from a natural language query.
        
        Args:
            query: The natural language query
            user_name: Optional user name for queries about "my" tasks
            
        Returns:
            Dictionary containing query and plan structure with numbered steps
        """
        entities = self.extract_entities(query)
        
        if user_name and entities.get("is_current_user"):
            entities["person"] = user_name
        elif user_name and not entities.get("person"):
            entities["person"] = user_name
        
        if self.use_llm and self.client:
            plan_steps = self._generate_plan_with_llm(query, entities, user_name)
        else:
            plan_steps = self._generate_plan_fallback(query, entities, user_name)
        
        numbered_steps = []
        for idx, step in enumerate(plan_steps, 1):
            step_with_number = {"step": idx}
            step_with_number.update(step)
            numbered_steps.append(step_with_number)
        
        return {
            "query": query,
            "plan": numbered_steps
        }
    
    def _generate_plan_with_llm(self, query: str, entities: Dict, user_name: Optional[str]) -> List[Dict]:
        """Generate plan steps using LLM."""
        try:
            tools_json = json.dumps(self.TOOLS, indent=2)
            entities_json = json.dumps(entities, indent=2)
            
            prompt = self.prompt_template.format(
                tools=tools_json,
                query=query,
                entities=entities_json,
                user_name=user_name or "Not specified"
            )
            
            if self.use_new_api:
                try:
                    response = self.client.models.generate_content(
                        model=self.model,
                        contents=prompt,
                        config={
                            "temperature": 0.1,
                            "response_mime_type": "application/json"
                        }
                    )
                    plan_steps = json.loads(response.text)
                except (AttributeError, TypeError) as e:
                    print(f"New API format failed, trying alternative: {e}")
                    genai.configure(api_key=self.api_key)
                    model_client = genai.GenerativeModel(self.model)
                    response = model_client.generate_content(
                        prompt,
                        generation_config=genai.types.GenerationConfig(
                            temperature=0.1,
                            response_mime_type="application/json"
                        )
                    )
                    plan_steps = json.loads(response.text)
            else:
                response = self.client.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.1,
                        response_mime_type="application/json"
                    )
                )
                plan_steps = json.loads(response.text)
            
            if not isinstance(plan_steps, list):
                raise ValueError("LLM did not return a list")
            
            cleaned_steps = []
            for step in plan_steps:
                if isinstance(step, dict) and "description" in step:
                    cleaned_steps.append(step)
            
            if not cleaned_steps:
                raise ValueError("No valid steps generated")
            
            cleaned_steps = self._replace_placeholders(cleaned_steps, entities, user_name)
            
            query_lower = query.lower()
            needs_comprehensive_check = any(phrase in query_lower for phrase in [
                "pending", "follow up", "follow-up", "followup", 
                "unread items", "attention", "need my attention", "items that need"
            ])
            
            if needs_comprehensive_check:
                plan_text = json.dumps(cleaned_steps).lower()
                has_identities = "get_user_identities" in plan_text
                has_issues = "list_open_issues" in plan_text
                has_emails = "list_unread_emails" in plan_text
                has_chats = "list_recent_chats" in plan_text
                has_dedup = any(word in plan_text for word in ["deduplicate", "consolidate", "merge"])
                
                if not (has_identities and has_issues and has_emails and has_chats and has_dedup):
                    print("Warning: LLM plan incomplete for comprehensive query, using fallback")
                    return self._generate_plan_fallback(query, entities, user_name)
            
            is_project_query = any(phrase in query_lower for phrase in [
                "project status", "project summary", "project progress", "status summary", "weekly status"
            ]) or entities.get("project_name")
            
            if is_project_query:
                plan_text = json.dumps(cleaned_steps).lower()
                has_project_progress = "get_project_progress" in plan_text
                has_processing = any(word in plan_text for word in ["processing", "generate", "format", "summarize"])
                has_output = "output_format" in plan_text
                
                if not (has_project_progress and has_processing and has_output):
                    print("Warning: LLM plan incomplete for project query, using fallback")
                    return self._generate_plan_fallback(query, entities, user_name)
            
            return cleaned_steps
            
        except Exception as e:
            print(f"LLM plan generation failed: {e}")
            return self._generate_plan_fallback(query, entities, user_name)
    
    def _generate_plan_fallback(self, query: str, entities: Dict, user_name: Optional[str]) -> List[Dict]:
        """Fallback plan generation when LLM is not available."""
        steps = []
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["pending", "follow", "open", "task"]):
            person_name = user_name or entities.get("person") or "<person>"
            if person_name and person_name != "<person>" and person_name.islower() and len(person_name.split()) == 1:
                person_name = person_name.capitalize()
            
            steps.append({
                "description": "Find the user's identities across all integrated tools.",
                "tool_call": f'get_user_identities(user_name="{person_name}")'
            })
            steps.append({
                "description": "For each identified identity, retrieve currently open issues.",
                "tool_call": "list_open_issues(tool_id, user_identity)"
            })
            steps.append({
                "description": "For each email identity, retrieve unread emails that may indicate follow-up actions.",
                "tool_call": "list_unread_emails(user_identity)"
            })
            date_param = entities.get("date", "<date>")
            date_formatted = f'"{date_param}"' if date_param != "<date>" else date_param
            steps.append({
                "description": "For each chat identity, retrieve recent messages that may contain follow-up requests.",
                "tool_call": f"list_recent_chats(tool_id, user_identity, since_date={date_formatted})"
            })
            steps.append({
                "description": "Deduplicate and consolidate follow-up items across all sources.",
                "processing": "deduplicate_and_consolidate"
            })
            steps.append({
                "description": "Return the final list of pending follow-ups with source references.",
                "output_format": "json_with_source_links"
            })
        
        elif any(word in query_lower for word in ["unread", "email"]):
            person_name = user_name or entities.get("person") or "<person>"
            steps.append({
                "description": "Find the user's identities across all integrated tools.",
                "tool_call": f"get_user_identities(user_name={person_name})"
            })
            steps.append({
                "description": "For each identified email identity, retrieve unread emails.",
                "tool_call": "list_unread_emails(user_identity)"
            })
            steps.append({
                "description": "Present the unread emails in a readable format.",
                "output_format": "email_list"
            })
        
        elif any(word in query_lower for word in ["project", "progress", "status", "summary"]):
            project_name = entities.get("project_name", "Project X")
            steps.append({
                "description": f"Retrieve current progress details for '{project_name}'.",
                "tool_call": f'get_project_progress(project_name="{project_name}")'
            })
            steps.append({
                "description": "Summarize project health, completion, and last updates.",
                "processing": "generate_weekly_summary"
            })
            steps.append({
                "description": "Format summary as a weekly status report.",
                "output_format": "weekly_project_report"
            })
        
        elif "coverage" in query_lower:
            steps.append({
                "description": "Retrieve the current progress towards the company's code coverage goal.",
                "tool_call": "get_code_coverage_goal_progress()"
            })
            steps.append({
                "description": "Format the retrieved code coverage progress into a readable report.",
                "output_format": "code_coverage_progress_report"
            })
        
        else:
            steps.append({
                "description": "Process the query using available tools.",
                "processing": "general_processing"
            })
        
        return steps


class QueryRewriterCLI:
    """Command-line interface for Query Rewriter."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-1.5-flash"):
        """
        Initialize the CLI interface.
        
        Args:
            api_key: Google Gemini API key. If None, reads from GEMINI_API_KEY environment variable.
            model: Gemini model to use (default: gemini-1.5-flash)
        """
        self.rewriter = QueryRewriter(api_key=api_key, model=model)
    
    def run(self):
        """Run the interactive CLI."""
        print("=" * 80)
        print("LLM Query Rewriting Tool")
        print("=" * 80)
        print()
        
        if not self.rewriter.use_llm:
            print("Warning: LLM not available. Using fallback mode.")
            print("Set GEMINI_API_KEY in .env file to enable LLM-based plan generation.")
            print()
        
        try:
            query = input("Enter your query: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nNo query provided. Exiting.")
            return
        
        if not query:
            print("No query provided. Exiting.")
            return
        
        user_name = None
        entities = self.rewriter.extract_entities(query)
        
        query_lower = query.lower()
        is_project_query = entities.get("project_name") or "project" in query_lower
        
        if not is_project_query and entities.get("is_current_user") and not entities.get("person"):
            try:
                user_name = input("Enter your name (or press Enter for 'John Doe'): ").strip()
            except (EOFError, KeyboardInterrupt):
                pass
            if not user_name:
                user_name = "John Doe"
        elif entities.get("person"):
            user_name = entities["person"]
        
        print()
        print("Processing your query...")
        print("-" * 80)
        
        try:
            result = self.rewriter.generate_plan(query, user_name=user_name)
            
            print("\n" + "=" * 80)
            print("Generated Plan (JSON):")
            print("=" * 80)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
        except Exception as e:
            print(f"\n[ERROR] {e}")
            import traceback
            traceback.print_exc()


def main():
    """Main entry point for the application."""
    cli = QueryRewriterCLI()
    cli.run()


if __name__ == "__main__":
    main()

