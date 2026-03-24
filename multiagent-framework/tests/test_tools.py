"""Unit tests for all tools — fully mocked, no external dependencies needed."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import patch, MagicMock


# ─── Jira Tools ───────────────────────────────────────────────────────────────

class TestJiraTools:

    @patch("tools.jira_tools.requests.get")
    def test_get_issue(self, mock_get):
        mock_get.return_value.json.return_value = {
            "key": "DEMO-1",
            "fields": {
                "summary": "Fix login bug",
                "status": {"name": "In Progress"},
                "assignee": {"displayName": "Jane Dev"},
                "description": {"text": "Login fails on mobile"},
            },
        }
        mock_get.return_value.raise_for_status = MagicMock()

        from tools.jira_tools import get_issue
        result = get_issue.__wrapped__("DEMO-1")

        assert result["key"] == "DEMO-1"
        assert result["summary"] == "Fix login bug"
        assert result["status"] == "In Progress"
        assert result["assignee"] == "Jane Dev"

    @patch("tools.jira_tools.requests.post")
    def test_search_issues(self, mock_post):
        mock_post.return_value.json.return_value = {
            "issues": [
                {
                    "key": "DEMO-2",
                    "fields": {
                        "summary": "Add dark mode",
                        "status": {"name": "Open"},
                        "assignee": None,
                        "priority": {"name": "Medium"},
                    },
                }
            ]
        }
        mock_post.return_value.raise_for_status = MagicMock()

        from tools.jira_tools import search_issues
        results = search_issues.__wrapped__("project = DEMO AND status = Open")

        assert len(results) == 1
        assert results[0]["key"] == "DEMO-2"
        assert results[0]["assignee"] == "Unassigned"

    @patch("tools.jira_tools.requests.post")
    def test_create_issue(self, mock_post):
        mock_post.return_value.json.return_value = {"id": "10001", "key": "DEMO-3"}
        mock_post.return_value.raise_for_status = MagicMock()

        from tools.jira_tools import create_issue
        result = create_issue.__wrapped__("DEMO", "New feature", "Implement OAuth", "Story")

        assert result["key"] == "DEMO-3"

    @patch("tools.jira_tools.requests.post")
    @patch("tools.jira_tools.requests.get")
    def test_update_issue_status(self, mock_get, mock_post):
        mock_get.return_value.json.return_value = {
            "transitions": [{"id": "31", "name": "In Progress"}, {"id": "41", "name": "Done"}]
        }
        mock_get.return_value.raise_for_status = MagicMock()
        mock_post.return_value.raise_for_status = MagicMock()

        from tools.jira_tools import update_issue_status
        result = update_issue_status.__wrapped__("DEMO-1", "Done")

        assert "Done" in result

    @patch("tools.jira_tools.requests.get")
    def test_update_issue_status_invalid_transition(self, mock_get):
        mock_get.return_value.json.return_value = {
            "transitions": [{"id": "31", "name": "In Progress"}]
        }
        mock_get.return_value.raise_for_status = MagicMock()

        from tools.jira_tools import update_issue_status
        result = update_issue_status.__wrapped__("DEMO-1", "Nonexistent")

        assert "not found" in result.lower()


# ─── Database Tools ───────────────────────────────────────────────────────────

class TestDatabaseTools:

    def setup_method(self):
        """Reset the engine singleton before each test."""
        import tools.db_tools as db_module
        db_module._engine = None

    @patch("tools.db_tools._get_engine")
    def test_run_query_select(self, mock_engine_fn):
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_result.mappings.return_value.all.return_value = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ]
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__ = MagicMock(return_value=False)
        mock_conn.execute.return_value = mock_result
        mock_engine_fn.return_value.connect.return_value = mock_conn

        from tools.db_tools import run_query
        results = run_query.__wrapped__("SELECT * FROM users")

        assert len(results) == 2
        assert results[0]["name"] == "Alice"

    @patch("tools.db_tools._get_engine")
    def test_run_query_blocks_non_select(self, mock_engine_fn):
        from tools.db_tools import run_query
        results = run_query.__wrapped__("DROP TABLE users")

        assert results[0]["error"] is not None
        assert "SELECT" in results[0]["error"]

    @patch("tools.db_tools._get_engine")
    def test_list_tables(self, mock_engine_fn):
        mock_conn = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__ = MagicMock(return_value=False)
        mock_conn.execute.return_value = [("users",), ("orders",)]
        mock_engine_fn.return_value.connect.return_value = mock_conn

        from tools.db_tools import list_tables
        tables = list_tables.__wrapped__()

        assert "users" in tables
        assert "orders" in tables

    @patch("tools.db_tools._get_engine")
    def test_run_write(self, mock_engine_fn):
        mock_conn = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__ = MagicMock(return_value=False)
        mock_result = MagicMock()
        mock_result.rowcount = 3
        mock_conn.execute.return_value = mock_result
        mock_engine_fn.return_value.begin.return_value = mock_conn

        from tools.db_tools import run_write
        result = run_write.__wrapped__("UPDATE users SET active = true WHERE role = 'admin'")

        assert "3" in result

    @patch("tools.db_tools._get_engine")
    def test_run_write_blocks_select(self, mock_engine_fn):
        from tools.db_tools import run_write
        result = run_write.__wrapped__("SELECT * FROM users")

        assert "run_query" in result


# ─── Python Tools ─────────────────────────────────────────────────────────────

class TestPythonTools:

    def test_execute_python_success(self):
        from tools.python_tools import execute_python
        result = execute_python.__wrapped__("result = 2 + 2")

        assert result["success"] is True
        assert result["result"] == "4"

    def test_execute_python_with_print(self):
        from tools.python_tools import execute_python
        result = execute_python.__wrapped__("print('hello world')")

        assert result["success"] is True
        assert "hello world" in result["stdout"]

    def test_execute_python_syntax_error(self):
        from tools.python_tools import execute_python
        result = execute_python.__wrapped__("def broken(:\n    pass")

        assert result["success"] is False
        assert result["stderr"] != ""

    def test_execute_python_runtime_error(self):
        from tools.python_tools import execute_python
        result = execute_python.__wrapped__("result = 1 / 0")

        assert result["success"] is False
        assert "ZeroDivisionError" in result["stderr"]

    def test_execute_python_fibonacci(self):
        code = """
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

result = fib(10)
"""
        from tools.python_tools import execute_python
        output = execute_python.__wrapped__(code)

        assert output["success"] is True
        assert output["result"] == "55"

    def test_run_shell_command(self):
        from tools.python_tools import run_shell_command
        result = run_shell_command.__wrapped__("python --version")

        assert result["returncode"] == 0
        assert "Python" in result["stdout"] or "Python" in result["stderr"]

    def test_write_and_run_script(self):
        from tools.python_tools import write_and_run_script
        code = "print('script ran successfully')"
        result = write_and_run_script.__wrapped__("test_script", code)

        assert result["returncode"] == 0
        assert "script ran successfully" in result["stdout"]
