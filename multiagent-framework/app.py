"""
AgentCore entry point.
Deploy with: agentcore deploy --name multiagent-framework --region us-east-1

Local usage:
  python app.py "your query"
  python app.py "your query" --session my-session-123 --actor user42
"""
import os
import sys
import argparse
from dotenv import load_dotenv

# Load .env first, overriding stale shell env vars
load_dotenv(override=True)

# Force boto3 to use the named profile instead of any exported key/secret in the shell
if os.getenv("AWS_PROFILE"):
    for _key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        os.environ.pop(_key, None)

from bedrock_agentcore import BedrockAgentCoreApp
from agents.orchestrator import create_orchestrator


def _parse_args():
    parser = argparse.ArgumentParser(description="Multi-agent framework")
    parser.add_argument("query", nargs="*", help="Query to send to the orchestrator")
    parser.add_argument("--session", default=None, help="Session ID for memory continuity")
    parser.add_argument("--actor", default=None, help="Actor/user ID for memory personalisation")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    query = " ".join(args.query) if args.query else "What can you help me with?"

    orchestrator = create_orchestrator(
        session_id=args.session,
        actor_id=args.actor,
    )

    sm = getattr(orchestrator, "session_manager", None)
    if sm:
        with sm:
            print(orchestrator(query))
    else:
        print(orchestrator(query))
else:
    # AgentCore managed deployment — memory is handled per-request
    def _make_app():
        from bedrock_agentcore import BedrockAgentCoreApp

        app = BedrockAgentCoreApp()

        @app.entrypoint
        def handler(request):
            session_id = request.get("session_id")
            actor_id = request.get("actor_id")
            query = request.get("query", "")
            orch = create_orchestrator(session_id=session_id, actor_id=actor_id)
            with orch.session_manager:
                return str(orch(query))

        return app

    app = _make_app()
