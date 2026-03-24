"""Pytest configuration — sets up path and default env vars for tests."""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Safe defaults so tools don't crash on missing env vars during unit tests
os.environ.setdefault("JIRA_BASE_URL", "https://mock.atlassian.net")
os.environ.setdefault("JIRA_EMAIL", "test@example.com")
os.environ.setdefault("JIRA_API_TOKEN", "mock-token")
os.environ.setdefault("DB_CONNECTION_STRING", "sqlite:///test.db")
os.environ.setdefault("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
