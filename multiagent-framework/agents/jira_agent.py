"""Jira specialist agent."""
import os
import boto3
from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from tools.jira_tools import get_issue, search_issues, create_issue, update_issue_status

SYSTEM_PROMPT = """You are a Jira specialist agent. You help users manage Jira projects and issues.
You can:
- Fetch issue details by key
- Search issues using JQL
- Create new issues
- Transition issues to different statuses

Always confirm actions before making changes. Be concise and structured in your responses."""


def _get_bedrock_model() -> BedrockModel:
    profile = os.getenv("AWS_PROFILE", "default")
    region = os.getenv("AWS_REGION", "us-east-1")
    session = boto3.Session(profile_name=profile, region_name=region)
    return BedrockModel(
        model_id=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"),
        boto_session=session,
    )


def create_jira_agent(session_manager: AgentCoreMemorySessionManager | None = None) -> Agent:
    return Agent(
        model=_get_bedrock_model(),
        system_prompt=SYSTEM_PROMPT,
        tools=[get_issue, search_issues, create_issue, update_issue_status],
        **({"session_manager": session_manager} if session_manager else {}),
    )


if __name__ == "__main__":
    agent = create_jira_agent()
    print(agent("List all open issues in project DEMO"))
