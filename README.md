# LLM Query Rewriting Tool

A Python tool that converts natural language queries into structured execution plans using Large Language Models (LLM). The tool analyzes user queries and generates step-by-step plans that can be executed using knowledge graph tools.

## Features

- **Dynamic Plan Generation**: Uses LLM to generate execution plans based on natural language queries
- **Entity Extraction**: Automatically extracts person names, project names, dates, and other entities from queries
- **Multiple Query Types**: Supports queries for:
  - Pending follow-ups and tasks
  - Unread items and attention items
  - Project status and progress
  - Code coverage goals
  - And more...
- **Smart Name Handling**: Only asks for user name when necessary (not for project queries)
- **Placeholder Replacement**: Automatically replaces placeholders with actual values
- **Fallback Support**: Works even without LLM API key (uses pattern-based fallback)

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your environment:
   - Copy `.env.example` to `.env` (or create `.env` file)
   - Add your Google Gemini API key:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```
   - Optional: Specify model (default: gemini-1.5-flash):
   ```
   GEMINI_MODEL=gemini-1.5-flash
   ```

## Usage

### Command Line Interface

Run the interactive CLI:
```bash
python rewriter.py
```

Enter your query when prompted. For example:
- `Show me unread items that need my attention today`
- `Give me a weekly status summary for Project Phoenix`
- `Find the progress on the current code-coverage goal for the company`
- `Find the pending follow ups of john`

### Programmatic Usage

```python
from rewriter import QueryRewriter

# Initialize the rewriter
rewriter = QueryRewriter(api_key="your_api_key", model="gemini-1.5-flash")

# Generate a plan
result = rewriter.generate_plan(
    query="Show me unread items that need my attention today",
    user_name="John Doe"
)

# Access the plan
print(result["query"])
for step in result["plan"]:
    print(f"Step {step['step']}: {step['description']}")
    if "tool_call" in step:
        print(f"  Tool: {step['tool_call']}")
```

## Project Structure

```
task/
├── rewriter.py                          # Main application file
├── requirements.txt                     # Python dependencies
├── .env                                 # Environment configuration (create this)
├── README.md                            # This file
├── prompts/
│   └── query_rewriting_prompt.txt      # LLM prompt template
└── tools/
    ├── __init__.py                      # Package initialization
    └── knowledge_graph_tools.py         # Knowledge graph tool functions
```

## Example Queries and Outputs

### Example 1: Pending Follow-ups
**Query:** `Show me unread items that need my attention today`

**Output:**
```json
{
  "query": "Show me unread items that need my attention today",
  "plan": [
    {
      "step": 1,
      "description": "Find the user's identities across all integrated tools.",
      "tool_call": "get_user_identities(user_name=\"priya\")"
    },
    {
      "step": 2,
      "description": "For each identified identity, retrieve currently open issues.",
      "tool_call": "list_open_issues(tool_id, user_identity)"
    },
    {
      "step": 3,
      "description": "For each email identity, retrieve unread emails.",
      "tool_call": "list_unread_emails(user_identity)"
    },
    {
      "step": 4,
      "description": "For each chat identity, retrieve recent messages since today.",
      "tool_call": "list_recent_chats(tool_id, user_identity, since_date=\"2025-12-26\")"
    },
    {
      "step": 5,
      "description": "Deduplicate and consolidate all items.",
      "processing": "deduplicate_and_consolidate"
    },
    {
      "step": 6,
      "description": "Format the consolidated list for display.",
      "output_format": "display_attention_items"
    }
  ]
}
```

### Example 2: Project Status
**Query:** `Give me a weekly status summary for Project Phoenix`

**Output:**
```json
{
  "query": "Give me a weekly status summary for Project Phoenix",
  "plan": [
    {
      "step": 1,
      "description": "Retrieve current progress details for Project Phoenix.",
      "tool_call": "get_project_progress(project_name=\"Project Phoenix\")"
    },
    {
      "step": 2,
      "description": "Summarize project health, completion, and last updates.",
      "processing": "generate_weekly_summary"
    },
    {
      "step": 3,
      "description": "Format summary as a weekly status report.",
      "output_format": "weekly_project_report"
    }
  ]
}
```

## Available Tools

The tool can generate plans using these knowledge graph functions:

- `get_user_identities(user_name)` - Find user identities across tools
- `list_open_issues(tool_id, user_identity)` - List open issues
- `list_unread_emails(user_identity)` - List unread emails
- `list_recent_chats(tool_id, user_identity, since_date)` - List recent chats
- `get_project_progress(project_name)` - Get project progress
- `get_code_coverage_goal_progress()` - Get code coverage progress

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Required: Your Google Gemini API key
GEMINI_API_KEY=your_gemini_api_key_here

# Optional: Model to use (default: gemini-1.5-flash)
GEMINI_MODEL=gemini-1.5-flash
# Other options: gemini-1.5-pro, gemini-pro
```

### API Keys

Get your Google Gemini API key from:
- [Google AI Studio](https://makersuite.google.com/app/apikey)

## Classes

### QueryRewriter

Main class for query rewriting functionality.

**Methods:**
- `extract_entities(query: str) -> Dict` - Extract entities from query
- `generate_plan(query: str, user_name: Optional[str] = None) -> Dict` - Generate execution plan
- `_replace_placeholders(steps, entities, user_name)` - Replace placeholders with actual values

### QueryRewriterCLI

Command-line interface wrapper.

**Methods:**
- `run()` - Run the interactive CLI

## Requirements

- Python 3.10 or higher
- `google-generativeai` >= 0.3.0 (or `google-genai` for new API)
- `python-dotenv` >= 1.0.0

## Notes

- The tool works with or without an LLM API key. Without a key, it uses pattern-based fallback.
- Project queries don't require user names and won't prompt for them.
- The tool automatically handles date extraction (e.g., "today" → actual date).
- Person names are automatically extracted from queries when possible.

## License

This project is provided as-is for use in enterprise task management systems.

## Author

Subu Sankara Subramanian

