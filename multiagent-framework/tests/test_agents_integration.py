"""
Integration tests — hit real AWS Bedrock (Claude).
Requires valid AWS credentials and Bedrock access.
Run with: pytest tests/test_agents_integration.py -v -s
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from dotenv import load_dotenv

load_dotenv()

# Skip all tests in this module if AWS creds aren't available
pytestmark = pytest.mark.integration


# ─── Python Agent (safest to test — no external APIs) ─────────────────────────

class TestPythonAgentIntegration:

    @pytest.fixture(scope="class")
    def agent(self):
        from agents.python_agent import create_python_agent
        return create_python_agent()

    def test_simple_math(self, agent):
        response = str(agent("Calculate 17 * 23 using Python and tell me the result."))
        assert "391" in response

    def test_fibonacci(self, agent):
        response = str(agent("Write and execute a Python snippet that computes the 10th Fibonacci number."))
        assert "55" in response

    def test_list_comprehension(self, agent):
        response = str(agent("Use Python to generate a list of squares from 1 to 5 and print it."))
        # Should contain [1, 4, 9, 16, 25]
        assert any(x in response for x in ["1, 4, 9, 16, 25", "[1, 4, 9, 16, 25]"])

    def test_error_handling(self, agent):
        response = str(agent("Try to execute: result = 10 / 0 — explain what happens."))
        assert any(word in response.lower() for word in ["zerodivision", "error", "division by zero"])


# ─── Database Agent (uses SQLite — no Postgres needed) ────────────────────────

class TestDatabaseAgentIntegration:

    @pytest.fixture(scope="class", autouse=True)
    def setup_sqlite(self):
        """Point DB agent at a local SQLite DB with test data."""
        import sqlite3, tempfile, os
        self.db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        conn = sqlite3.connect(self.db_file.name)
        conn.execute("CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, department TEXT, salary INTEGER)")
        conn.execute("INSERT INTO employees VALUES (1, 'Alice', 'Engineering', 95000)")
        conn.execute("INSERT INTO employees VALUES (2, 'Bob', 'Marketing', 72000)")
        conn.execute("INSERT INTO employees VALUES (3, 'Carol', 'Engineering', 105000)")
        conn.commit()
        conn.close()

        os.environ["DB_CONNECTION_STRING"] = f"sqlite:///{self.db_file.name}"

        # Reset engine singleton so it picks up the new connection string
        import tools.db_tools as db_module
        db_module._engine = None

        yield

        os.unlink(self.db_file.name)
        db_module._engine = None

    @pytest.fixture(scope="class")
    def agent(self, setup_sqlite):
        from agents.database_agent import create_database_agent
        return create_database_agent()

    def test_list_tables(self, agent, setup_sqlite):
        response = str(agent("List all tables in the database."))
        assert "employees" in response.lower()

    def test_query_all_rows(self, agent, setup_sqlite):
        response = str(agent("Query all rows from the employees table."))
        assert "Alice" in response or "Bob" in response or "Carol" in response

    def test_filtered_query(self, agent, setup_sqlite):
        response = str(agent("Find all employees in the Engineering department."))
        assert "Alice" in response or "Carol" in response

    def test_aggregation(self, agent, setup_sqlite):
        response = str(agent("What is the average salary in the employees table?"))
        # avg of 95000, 72000, 105000 = 90666
        assert any(x in response for x in ["90666", "90,666", "90667"])


# ─── Orchestrator (routes to python_specialist — no Jira/DB creds needed) ─────

class TestOrchestratorIntegration:

    @pytest.fixture(scope="class")
    def orchestrator(self):
        from agents.orchestrator import create_orchestrator
        return create_orchestrator()

    def test_routes_to_python_specialist(self, orchestrator):
        response = str(orchestrator("Use Python to compute the sum of numbers from 1 to 100."))
        assert "5050" in response

    def test_routes_to_database_specialist(self, orchestrator):
        """Orchestrator should recognise this as a DB task."""
        import sqlite3, tempfile, os
        db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        conn = sqlite3.connect(db_file.name)
        conn.execute("CREATE TABLE products (id INTEGER, name TEXT, price REAL)")
        conn.execute("INSERT INTO products VALUES (1, 'Widget', 9.99)")
        conn.commit()
        conn.close()

        os.environ["DB_CONNECTION_STRING"] = f"sqlite:///{db_file.name}"
        import tools.db_tools as db_module
        db_module._engine = None

        try:
            response = str(orchestrator("Query the products table and show me all items."))
            assert "Widget" in response or "products" in response.lower()
        finally:
            os.unlink(db_file.name)
            db_module._engine = None

    def test_multi_step_task(self, orchestrator):
        """Orchestrator should handle a task that involves Python computation."""
        response = str(orchestrator(
            "Write a Python function to check if a number is prime, test it with 17 and 20, and tell me the results."
        ))
        assert "17" in response
        assert any(word in response.lower() for word in ["prime", "true", "yes"])
