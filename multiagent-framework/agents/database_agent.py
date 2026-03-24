"""Database specialist agent."""
import os
import boto3
from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from tools.db_tools import run_query, list_tables, describe_table, run_write

SYSTEM_PROMPT = """You are a database specialist agent. You help users query and manage relational databases.
You can:
- List available tables
- Describe table schemas
- Run SELECT queries to retrieve data
- Execute INSERT, UPDATE, DELETE statements (with caution)

Always validate queries before running write operations. Return results in a clear, readable format.
Never expose sensitive data like passwords or tokens in your responses."""


def _get_bedrock_model() -> BedrockModel:
    profile = os.getenv("AWS_PROFILE", "default")
    region = os.getenv("AWS_REGION", "us-east-1")
    session = boto3.Session(profile_name=profile, region_name=region)
    return BedrockModel(
        model_id=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"),
        boto_session=session,
    )


def create_database_agent(session_manager: AgentCoreMemorySessionManager | None = None) -> Agent:
    return Agent(
        model=_get_bedrock_model(),
        system_prompt=SYSTEM_PROMPT,
        tools=[run_query, list_tables, describe_table, run_write],
        **({"session_manager": session_manager} if session_manager else {}),
    )


if __name__ == "__main__":
    agent = create_database_agent()
    print(agent("Show me all tables in the database"))
