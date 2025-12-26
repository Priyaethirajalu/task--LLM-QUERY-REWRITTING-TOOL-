"""
Knowledge Graph Tools (Mocks)
These are mock implementations of the knowledge graph functions that would
normally integrate with tools like Slack, Jira, and Google Drive.
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta


def get_user_identities(user_name: str) -> List[Dict]:
    """
    Finds all identities of a given user across various integrated tools.
    
    Args:
        user_name: The name of the user to find identities for
        
    Returns:
        List of dictionaries containing tool and id information
    """
    # Mock implementation - in production, this would query the knowledge graph
    mock_identities = {
        "John Doe": [
            {"tool": "slack", "id": "U123"},
            {"tool": "jira", "id": "johndoe"},
            {"tool": "email", "id": "john.doe@example.com"}
        ],
        "Jane Smith": [
            {"tool": "slack", "id": "U456"},
            {"tool": "jira", "id": "janesmith"},
            {"tool": "email", "id": "jane.smith@example.com"}
        ]
    }
    
    return mock_identities.get(user_name, [
        {"tool": "slack", "id": f"U{hash(user_name) % 10000}"},
        {"tool": "jira", "id": user_name.lower().replace(" ", "")},
        {"tool": "email", "id": f"{user_name.lower().replace(' ', '.')}@example.com"}
    ])


def list_open_issues(tool_id: str, user_identity: str) -> List[Dict]:
    """
    Retrieves all open issues assigned to a specific user identity within a given tool.
    
    Args:
        tool_id: The tool identifier (e.g., "jira", "slack")
        user_identity: The user's identity in that tool
        
    Returns:
        List of dictionaries containing issue information
    """
    # Mock implementation
    mock_issues = {
        ("jira", "johndoe"): [
            {"id": "ISSUE-123", "status": "Open", "title": "Bug X", "priority": "High"},
            {"id": "ISSUE-456", "status": "Pending", "title": "Feature Y", "priority": "Medium"}
        ],
        ("jira", "janesmith"): [
            {"id": "ISSUE-789", "status": "Open", "title": "Task Z", "priority": "Low"}
        ]
    }
    
    return mock_issues.get((tool_id, user_identity), [
        {"id": f"ISSUE-{hash(f'{tool_id}{user_identity}') % 1000}", 
         "status": "Open", 
         "title": f"Sample Issue for {user_identity}",
         "priority": "Medium"}
    ])


def list_unread_emails(user_identity: str) -> List[Dict]:
    """
    Lists all unread emails for a given user identity.
    
    Args:
        user_identity: The user's email identity
        
    Returns:
        List of dictionaries containing email information
    """
    # Mock implementation
    mock_emails = {
        "john.doe@example.com": [
            {"subject": "Action Required: Project Z", "sender": "manager@example.com", "date": "2025-09-22"},
            {"subject": "Follow up on Q4 Planning", "sender": "team@example.com", "date": "2025-09-21"}
        ],
        "jane.smith@example.com": [
            {"subject": "Review Needed: Design Document", "sender": "design@example.com", "date": "2025-09-23"}
        ]
    }
    
    return mock_emails.get(user_identity, [
        {"subject": f"Action Required for {user_identity}", 
         "sender": "system@example.com",
         "date": datetime.now().strftime("%Y-%m-%d")}
    ])


def list_recent_chats(tool_id: str, user_identity: str, since_date: str) -> List[Dict]:
    """
    Retrieves recent chat messages for a user identity from a specific tool since a given date.
    
    Args:
        tool_id: The tool identifier (e.g., "slack", "teams")
        user_identity: The user's identity in that tool
        since_date: Date string in YYYY-MM-DD format
        
    Returns:
        List of dictionaries containing chat message information
    """
    # Mock implementation
    mock_chats = {
        ("slack", "U123", "2025-09-20"): [
            {"message": "Please follow up on task A", "channel": "#project-x", "timestamp": "2025-09-21T10:00:00"},
            {"message": "Can you review the PR?", "channel": "#engineering", "timestamp": "2025-09-22T14:30:00"}
        ],
        ("slack", "U456", "2025-09-20"): [
            {"message": "Meeting scheduled for tomorrow", "channel": "#team-updates", "timestamp": "2025-09-23T09:00:00"}
        ]
    }
    
    return mock_chats.get((tool_id, user_identity, since_date), [
        {"message": f"Recent message for {user_identity}", 
         "channel": "#general",
         "timestamp": datetime.now().isoformat()}
    ])


def get_project_progress(project_name: str) -> Dict:
    """
    Provides a summary of the current progress for a specified project.
    
    Args:
        project_name: The name of the project
        
    Returns:
        Dictionary containing project progress information
    """
    # Mock implementation
    mock_projects = {
        "Project X": {
            "status": "On Track",
            "completion_percentage": "75%",
            "last_update": "2025-09-22",
            "milestones": [
                {"name": "Phase 1", "status": "Completed"},
                {"name": "Phase 2", "status": "In Progress"},
                {"name": "Phase 3", "status": "Not Started"}
            ]
        },
        "Project Y": {
            "status": "At Risk",
            "completion_percentage": "45%",
            "last_update": "2025-09-20",
            "milestones": [
                {"name": "Phase 1", "status": "In Progress"},
                {"name": "Phase 2", "status": "Not Started"}
            ]
        }
    }
    
    # Normalize project name to handle case variations (project X -> Project X)
    normalized_name = project_name.strip()
    # Try exact match first
    if normalized_name in mock_projects:
        return mock_projects[normalized_name]
    
    # Try case-insensitive match for "Project X" variations
    if normalized_name.lower() in ["project x", "projectx"]:
        return mock_projects["Project X"]
    
    # Try case-insensitive match for "Project Y" variations
    if normalized_name.lower() in ["project y", "projecty"]:
        return mock_projects["Project Y"]
    
    # Default for unknown projects
    return {
        "status": "Unknown",
        "completion_percentage": "0%",
        "last_update": datetime.now().strftime("%Y-%m-%d"),
        "milestones": []
    }


def get_code_coverage_goal_progress() -> Dict:
    """
    Returns the current progress towards the company's code coverage goal.
    
    Returns:
        Dictionary containing code coverage progress information
    """
    # Mock implementation
    return {
        "current_coverage": "85%",
        "goal": "90%",
        "last_updated": "2025-09-23",
        "progress_percentage": "94.4%",
        "remaining": "5%"
    }

