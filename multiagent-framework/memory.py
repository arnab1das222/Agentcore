"""
AgentCore Memory integration.

Provides a shared MemoryClient and a factory for per-session AgentCoreMemorySessionManager.
The memory store is created once and reused across sessions via MEMORY_ID in .env.

If AgentCore Memory is not available (e.g. missing IAM permissions), memory is silently
disabled and agents run without persistence — set MEMORY_ENABLED=false to skip entirely.
"""
import os
import uuid
import boto3
from datetime import datetime
from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

_memory_client: MemoryClient | None = None
_memory_id: str | None = None
_memory_disabled: bool = False  # set True if permissions are missing


def is_memory_enabled() -> bool:
    if os.getenv("MEMORY_ENABLED", "true").lower() == "false":
        return False
    return not _memory_disabled


def get_memory_client() -> MemoryClient:
    """Return a singleton MemoryClient using the configured AWS profile/region."""
    global _memory_client
    if _memory_client is None:
        profile = os.getenv("AWS_PROFILE", "default")
        region = os.getenv("AWS_REGION", "us-east-1")
        session = boto3.Session(profile_name=profile, region_name=region)
        _memory_client = MemoryClient(
            region_name=region,
            boto3_session=session,
        )
    return _memory_client


def get_or_create_memory_id() -> str | None:
    """
    Return the memory store ID from env, or create a new one.
    Returns None if memory is unavailable (permissions, disabled, etc.).
    """
    global _memory_id, _memory_disabled

    if not is_memory_enabled():
        return None
    if _memory_id:
        return _memory_id

    env_id = os.getenv("MEMORY_ID", "").strip()
    if env_id:
        _memory_id = env_id
        return _memory_id

    try:
        client = get_memory_client()
        print("[memory] No MEMORY_ID found — creating a new AgentCore memory store...")
        memory = client.create_memory_and_wait(
            name="MultiAgentFrameworkMemory",
            description="Persistent memory for the multi-agent framework (Jira, DB, Python agents)",
            strategies=[
                {
                    "summaryMemoryStrategy": {
                        "name": "SessionSummarizer",
                        "namespaceTemplates": ["/summaries/{actorId}/{sessionId}/"],
                    }
                },
                {
                    "userPreferenceMemoryStrategy": {
                        "name": "PreferenceLearner",
                        "namespaceTemplates": ["/preferences/{actorId}/"],
                    }
                },
                {
                    "semanticMemoryStrategy": {
                        "name": "FactExtractor",
                        "namespaceTemplates": ["/facts/{actorId}/"],
                    }
                },
            ],
        )
        _memory_id = memory.get("id")
        print(f"[memory] Created memory store. Add this to your .env to reuse it:\n  MEMORY_ID={_memory_id}\n")
        return _memory_id
    except Exception as e:
        _memory_disabled = True
        print(f"[memory] WARNING: AgentCore Memory unavailable ({type(e).__name__}: {e})")
        print("[memory] Agents will run without persistent memory. To fix, ensure your IAM role has bedrock-agentcore:CreateMemory permission.")
        return None


def build_session_manager(session_id: str | None = None, actor_id: str | None = None) -> AgentCoreMemorySessionManager | None:
    """
    Build an AgentCoreMemorySessionManager for a given session.
    Returns None if memory is unavailable.
    """
    memory_id = get_or_create_memory_id()
    if not memory_id:
        return None

    resolved_session = session_id or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}"
    resolved_actor = actor_id or os.getenv("ACTOR_ID", "default_user")
    region = os.getenv("AWS_REGION", "us-east-1")
    profile = os.getenv("AWS_PROFILE", "default")
    boto_session = boto3.Session(profile_name=profile, region_name=region)

    config = AgentCoreMemoryConfig(
        memory_id=memory_id,
        session_id=resolved_session,
        actor_id=resolved_actor,
    )

    return AgentCoreMemorySessionManager(
        agentcore_memory_config=config,
        region_name=region,
        boto_session=boto_session,
    )
