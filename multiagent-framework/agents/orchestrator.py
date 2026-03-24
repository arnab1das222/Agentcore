"""Orchestration agent — routes tasks to specialist agents using the supervisor pattern."""
import os
import boto3
from strands import Agent, tool
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from agents.jira_agent import create_jira_agent
from agents.database_agent import create_database_agent
from agents.python_agent import create_python_agent

SYSTEM_PROMPT = """You are an intelligent orchestration agent. You coordinate a team of specialist agents to complete complex tasks.

Your specialist agents:
- jira_specialist: Manages Jira projects, issues, and workflows
- database_specialist: Queries and manages relational databases
- python_specialist: Writes, debugs, and executes Python code

How to work:
1. Analyse the user's request to understand what expertise is needed
2. Delegate to the appropriate specialist(s) — you can call multiple if the task spans domains
3. Combine and summarise the results for the user
4. If a task requires multiple steps across agents, coordinate them sequentially

You have persistent memory — use it to recall context from previous sessions when relevant.
Always be transparent about which agent you're delegating to and why."""


def _make_specialist_tools(session_id: str, actor_id: str):
    """
    Build specialist @tool functions that share the same session/actor context
    so all agents write to the same memory session.
    """
    from memory import build_session_manager

    def _sm(suffix: str):
        return build_session_manager(
            session_id=f"{session_id}_{suffix}",
            actor_id=actor_id,
        )

    @tool
    def jira_specialist(task: str) -> str:
        """Delegate a Jira-related task: managing issues, projects, sprints, or workflows."""
        sm = _sm("jira")
        if sm:
            with sm:
                return str(create_jira_agent(session_manager=sm)(task))
        return str(create_jira_agent()(task))

    @tool
    def database_specialist(task: str) -> str:
        """Delegate a database task: querying data, describing schemas, or running SQL operations."""
        sm = _sm("db")
        if sm:
            with sm:
                return str(create_database_agent(session_manager=sm)(task))
        return str(create_database_agent()(task))

    @tool
    def python_specialist(task: str) -> str:
        """Delegate a Python task: writing code, debugging, executing scripts, or running shell commands."""
        sm = _sm("python")
        if sm:
            with sm:
                return str(create_python_agent(session_manager=sm)(task))
        return str(create_python_agent()(task))

    return [jira_specialist, database_specialist, python_specialist]


def create_orchestrator(session_id: str | None = None, actor_id: str | None = None) -> Agent:
    from memory import build_session_manager

    profile = os.getenv("AWS_PROFILE", "default")
    region = os.getenv("AWS_REGION", "us-east-1")
    boto_session = boto3.Session(profile_name=profile, region_name=region)
    model = BedrockModel(
        model_id=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"),
        boto_session=boto_session,
    )

    resolved_actor = actor_id or os.getenv("ACTOR_ID", "default_user")
    orchestrator_sm = build_session_manager(session_id=session_id, actor_id=resolved_actor)
    resolved_session = (
        orchestrator_sm.agentcore_memory_config.session_id
        if orchestrator_sm
        else (session_id or f"session_{__import__('uuid').uuid4().hex[:8]}")
    )

    agent_kwargs = dict(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=_make_specialist_tools(session_id=resolved_session, actor_id=resolved_actor),
    )
    if orchestrator_sm:
        agent_kwargs["session_manager"] = orchestrator_sm

    return Agent(**agent_kwargs)


if __name__ == "__main__":
    orchestrator = create_orchestrator()
    response = orchestrator(
        "Query the users table to find all active users, then create a Jira task to review their permissions."
    )
    print(response)
