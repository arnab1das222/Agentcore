"""Python execution specialist agent."""
import os
import boto3
from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from tools.python_tools import execute_python, run_shell_command, write_and_run_script

SYSTEM_PROMPT = """You are a Python specialist agent. You help users write, debug, and execute Python code.
You can:
- Execute Python code snippets directly
- Write and run Python scripts as files
- Run shell commands for environment inspection or package management

Best practices you follow:
- Always explain what the code does before running it
- Catch and explain errors clearly
- Suggest improvements to code quality and performance
- Never run destructive shell commands (rm -rf, format, etc.)"""


def _get_bedrock_model() -> BedrockModel:
    profile = os.getenv("AWS_PROFILE", "default")
    region = os.getenv("AWS_REGION", "us-east-1")
    session = boto3.Session(profile_name=profile, region_name=region)
    return BedrockModel(
        model_id=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"),
        boto_session=session,
    )


def create_python_agent(session_manager: AgentCoreMemorySessionManager | None = None) -> Agent:
    return Agent(
        model=_get_bedrock_model(),
        system_prompt=SYSTEM_PROMPT,
        tools=[execute_python, run_shell_command, write_and_run_script],
        **({"session_manager": session_manager} if session_manager else {}),
    )


if __name__ == "__main__":
    agent = create_python_agent()
    print(agent("Write a Python function to calculate fibonacci numbers and test it"))
