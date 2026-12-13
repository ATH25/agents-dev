"""Sandbox tools for the coder agent (FR-05).

The agent can list, read, and write files in the project's ``sandbox/``
directory and run a Python file from it inside an ephemeral Docker container.
Every path is confined to the sandbox, and every problem is returned to the
agent as text instead of being raised, so the crew does not crash.
"""

import os
import subprocess
import uuid
from pathlib import Path

from crewai.tools import tool

# src/coder/tools/sandbox_tools.py -> parents[3] is the coder project root.
SANDBOX_DIR = Path(__file__).resolve().parents[3] / "sandbox"

DOCKER_IMAGE = "python:3.13-slim"
TIMEOUT_SECONDS = 60
CONTAINER_PREFIX = "coder-sandbox-"
DOCKER_LIMITS = [
    "--network", "none",
    "--memory", "512m",
    "--cpus", "1",
    "--pids-limit", "128",
]  # fmt: skip
DOCKER_ERROR_CODES = {125, 126, 127}
OUT_OF_MEMORY_CODE = 137


class SandboxError(Exception):
    """A request the sandbox refuses; the message is shown to the agent."""


def _sandbox_root() -> Path:
    """Return the resolved sandbox directory, creating it if it is missing."""
    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)
    return SANDBOX_DIR.resolve()


def _resolve_in_sandbox(filename: str) -> tuple[Path, Path]:
    """Resolve ``filename`` inside the sandbox, or raise SandboxError.

    Resolving follows ``..`` and symlinks, so absolute paths, parent
    references, and symlinks that lead out of the sandbox are all refused.
    """
    root = _sandbox_root()
    if not filename or not filename.strip():
        raise SandboxError("Refused: no file name was given.")
    target = (root / filename).resolve()
    if target == root or not target.is_relative_to(root):
        raise SandboxError(
            f"Refused: '{filename}' is outside the sandbox. "
            "Use a file name relative to the sandbox, such as 'solution.py'."
        )
    return root, target


def _text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _with_output(message: str, stdout: str, stderr: str) -> str:
    parts = [message]
    if stdout.strip():
        parts.append(f"stdout:\n{stdout.rstrip()}")
    if stderr.strip():
        parts.append(f"stderr:\n{stderr.rstrip()}")
    return "\n\n".join(parts)


@tool("list_sandbox_files")
def list_sandbox_files() -> str:
    """List all files in the sandbox directory. Returns one path per line,
    relative to the sandbox, or says that the sandbox is empty."""
    root = _sandbox_root()
    files = sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.resolve().is_relative_to(root)
    )
    if not files:
        return "The sandbox is empty."
    return "\n".join(files)


@tool("read_sandbox_file")
def read_sandbox_file(filename: str) -> str:
    """Read a text file from the sandbox and return its contents. The
    filename is relative to the sandbox, for example 'solution.py'."""
    try:
        _root, target = _resolve_in_sandbox(filename)
    except SandboxError as error:
        return str(error)
    if not target.exists():
        return f"Refused: '{filename}' does not exist in the sandbox."
    if not target.is_file():
        return f"Refused: '{filename}' is not a file."
    try:
        return target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"Refused: '{filename}' is not a UTF-8 text file."


@tool("write_sandbox_file")
def write_sandbox_file(filename: str, content: str) -> str:
    """Write text content to a file in the sandbox, replacing it if it
    exists. The filename is relative to the sandbox, for example
    'solution.py'. Subfolders inside the sandbox are created as needed."""
    try:
        root, target = _resolve_in_sandbox(filename)
    except SandboxError as error:
        return str(error)
    if target.is_dir():
        return f"Refused: '{filename}' is a directory."
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    relative = target.relative_to(root).as_posix()
    return f"Wrote {len(content)} characters to {relative} in the sandbox."


def _docker_command(root: Path, relative: str, container_name: str) -> list[str]:
    return [
        "docker", "run", "--rm", "--name", container_name,
        *DOCKER_LIMITS,
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{root}:/workspace",
        "-w", "/workspace",
        DOCKER_IMAGE,
        "python", relative,
    ]  # fmt: skip


def _remove_container(container_name: str) -> None:
    try:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        pass


@tool("run_sandbox_python")
def run_sandbox_python(filename: str) -> str:
    """Run a Python file from the sandbox inside an isolated, temporary
    Docker container (no network, limited memory and CPU) and return what
    it printed. The filename is relative to the sandbox, for example
    'solution.py'. On failure, the exit code and error output are returned;
    a run longer than the time limit is stopped."""
    try:
        root, target = _resolve_in_sandbox(filename)
    except SandboxError as error:
        return str(error)
    if target.suffix != ".py":
        return f"Refused: '{filename}' is not a Python (.py) file."
    if not target.is_file():
        return f"Refused: '{filename}' does not exist in the sandbox."

    relative = target.relative_to(root).as_posix()
    container_name = f"{CONTAINER_PREFIX}{uuid.uuid4().hex[:12]}"
    try:
        result = subprocess.run(
            _docker_command(root, relative, container_name),
            check=False,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except FileNotFoundError:
        return "Docker is not installed or not on PATH, so the file could not be run."
    except subprocess.TimeoutExpired as error:
        _remove_container(container_name)
        return _with_output(
            f"Execution timed out after {TIMEOUT_SECONDS} seconds; "
            "the container was stopped.",
            _text(error.stdout),
            _text(error.stderr),
        )
    except OSError as error:
        return f"Docker could not be started: {error}"

    stdout, stderr, code = result.stdout, result.stderr, result.returncode
    if code == 0:
        output = stdout if stdout.strip() else "(The program printed nothing.)"
        if stderr.strip():
            output = f"{output.rstrip()}\n\nstderr:\n{stderr.rstrip()}"
        return output
    if code in DOCKER_ERROR_CODES:
        message = (
            f"Execution failed (exit code {code}). This is a Docker error, "
            "for example the Docker engine is not running or the image is "
            "not available."
        )
    elif code == OUT_OF_MEMORY_CODE:
        message = (
            f"Execution failed (exit code {code}). The program was probably "
            "stopped for using more than the memory limit."
        )
    else:
        message = f"Execution failed (exit code {code})."
    return _with_output(message, stdout, stderr)


sandbox_tools = [
    list_sandbox_files,
    read_sandbox_file,
    write_sandbox_file,
    run_sandbox_python,
]
