"""Jira tools for the Jira agent."""
import os
import requests
from requests.auth import HTTPBasicAuth
from strands import tool

JIRA_BASE_URL = os.getenv("JIRA_BASE_URL", "")
JIRA_EMAIL = os.getenv("JIRA_EMAIL", "")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN", "")


def _auth() -> HTTPBasicAuth:
    return HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)


def _headers() -> dict:
    return {"Accept": "application/json", "Content-Type": "application/json"}


@tool
def get_issue(issue_key: str) -> dict:
    """Fetch a Jira issue by its key (e.g. PROJ-123)."""
    url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}"
    resp = requests.get(url, auth=_auth(), headers=_headers(), timeout=10)
    resp.raise_for_status()
    data = resp.json()
    return {
        "key": data["key"],
        "summary": data["fields"]["summary"],
        "status": data["fields"]["status"]["name"],
        "assignee": (data["fields"].get("assignee") or {}).get("displayName", "Unassigned"),
        "description": (data["fields"].get("description") or {}).get("text", ""),
    }


@tool
def search_issues(jql: str, max_results: int = 10) -> list[dict]:
    """Search Jira issues using JQL query string."""
    url = f"{JIRA_BASE_URL}/rest/api/3/search"
    payload = {"jql": jql, "maxResults": max_results, "fields": ["summary", "status", "assignee", "priority"]}
    resp = requests.post(url, json=payload, auth=_auth(), headers=_headers(), timeout=10)
    resp.raise_for_status()
    issues = resp.json().get("issues", [])
    return [
        {
            "key": i["key"],
            "summary": i["fields"]["summary"],
            "status": i["fields"]["status"]["name"],
            "assignee": (i["fields"].get("assignee") or {}).get("displayName", "Unassigned"),
        }
        for i in issues
    ]


@tool
def create_issue(project_key: str, summary: str, description: str, issue_type: str = "Task") -> dict:
    """Create a new Jira issue in the specified project."""
    url = f"{JIRA_BASE_URL}/rest/api/3/issue"
    payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": summary,
            "description": {"type": "doc", "version": 1, "content": [{"type": "paragraph", "content": [{"type": "text", "text": description}]}]},
            "issuetype": {"name": issue_type},
        }
    }
    resp = requests.post(url, json=payload, auth=_auth(), headers=_headers(), timeout=10)
    resp.raise_for_status()
    return resp.json()


@tool
def update_issue_status(issue_key: str, transition_name: str) -> str:
    """Transition a Jira issue to a new status (e.g. 'In Progress', 'Done')."""
    # Get available transitions
    url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}/transitions"
    resp = requests.get(url, auth=_auth(), headers=_headers(), timeout=10)
    resp.raise_for_status()
    transitions = resp.json().get("transitions", [])

    match = next((t for t in transitions if t["name"].lower() == transition_name.lower()), None)
    if not match:
        available = [t["name"] for t in transitions]
        return f"Transition '{transition_name}' not found. Available: {available}"

    resp = requests.post(url, json={"transition": {"id": match["id"]}}, auth=_auth(), headers=_headers(), timeout=10)
    resp.raise_for_status()
    return f"Issue {issue_key} transitioned to '{transition_name}'"
