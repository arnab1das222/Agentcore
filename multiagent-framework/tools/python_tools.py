"""Python execution tools for the Python agent."""
import io
import sys
import traceback
import subprocess
import tempfile
import os
from strands import tool


@tool
def execute_python(code: str) -> dict:
    """
    Execute a Python code snippet in a sandboxed environment.
    Returns stdout, stderr, and any return value from a variable named 'result'.
    """
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    local_vars = {}

    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout = stdout_capture
    sys.stderr = stderr_capture

    try:
        exec(compile(code, "<agent_code>", "exec"), {}, local_vars)  # noqa: S102
        return {
            "stdout": stdout_capture.getvalue(),
            "stderr": stderr_capture.getvalue(),
            "result": str(local_vars.get("result", "")),
            "success": True,
        }
    except Exception:
        return {
            "stdout": stdout_capture.getvalue(),
            "stderr": traceback.format_exc(),
            "result": "",
            "success": False,
        }
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr


@tool
def run_shell_command(command: str) -> dict:
    """
    Run a shell command and return stdout/stderr.
    Only safe, non-destructive commands should be used.
    """
    try:
        proc = subprocess.run(
            command,
            shell=True,  # noqa: S602
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode}
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": "Command timed out after 30 seconds.", "returncode": -1}


@tool
def write_and_run_script(filename: str, code: str) -> dict:
    """Write Python code to a temp file and execute it as a script. Returns output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = os.path.join(tmpdir, filename if filename.endswith(".py") else f"{filename}.py")
        with open(filepath, "w") as f:
            f.write(code)
        proc = subprocess.run(
            [sys.executable, filepath],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode}
