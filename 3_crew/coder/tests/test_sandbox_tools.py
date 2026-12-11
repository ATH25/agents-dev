"""Tests for the sandbox tools (FR-05.1 to FR-05.6, T-015)."""

import os
import subprocess

import pytest

from coder.tools import sandbox_tools as st


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Point the tools at a temporary sandbox that does not exist yet."""
    directory = tmp_path / "sandbox"
    monkeypatch.setattr(st, "SANDBOX_DIR", directory)
    return directory


@pytest.fixture
def no_subprocess(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("subprocess.run must not be called")

    monkeypatch.setattr(st.subprocess, "run", fail)


# --- FR-05.6: sandbox workspace -------------------------------------------


def test_missing_sandbox_is_created(sandbox):
    assert not sandbox.exists()
    assert st.list_sandbox_files.run() == "The sandbox is empty."
    assert sandbox.is_dir()


def test_existing_sandbox_contents_are_kept(sandbox):
    sandbox.mkdir()
    (sandbox / "keep.py").write_text("print('keep')\n")
    st.list_sandbox_files.run()
    st.write_sandbox_file.run(filename="other.py", content="x = 1\n")
    assert (sandbox / "keep.py").read_text() == "print('keep')\n"


def test_default_sandbox_is_in_project_root():
    project_root = st.Path(st.__file__).resolve().parents[3]
    assert st.SANDBOX_DIR == project_root / "sandbox"
    assert (project_root / "pyproject.toml").is_file()


# --- FR-05.1: list --------------------------------------------------------


def test_list_returns_relative_sorted_paths(sandbox):
    (sandbox / "sub").mkdir(parents=True)
    (sandbox / "b.py").write_text("")
    (sandbox / "sub" / "a.py").write_text("")
    assert st.list_sandbox_files.run() == "b.py\nsub/a.py"


def test_list_excludes_symlinks_leading_outside(sandbox, tmp_path):
    sandbox.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    (sandbox / "link.txt").symlink_to(outside)
    (sandbox / "inside.py").write_text("")
    assert st.list_sandbox_files.run() == "inside.py"


# --- FR-05.2: read --------------------------------------------------------


def test_read_returns_exact_contents(sandbox):
    sandbox.mkdir()
    content = "print('hi')\n# {braces} and ünïcode\n"
    (sandbox / "solution.py").write_text(content, encoding="utf-8")
    assert st.read_sandbox_file.run(filename="solution.py") == content


def test_read_missing_file_is_refused(sandbox):
    result = st.read_sandbox_file.run(filename="missing.py")
    assert result.startswith("Refused") and "does not exist" in result


@pytest.mark.parametrize("name", ["../secret.txt", "sub/../../secret.txt"])
def test_read_parent_path_is_refused(sandbox, tmp_path, name):
    (tmp_path / "secret.txt").write_text("TOP SECRET")
    result = st.read_sandbox_file.run(filename=name)
    assert result.startswith("Refused") and "TOP SECRET" not in result


def test_read_absolute_path_is_refused(sandbox, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP SECRET")
    result = st.read_sandbox_file.run(filename=str(secret))
    assert result.startswith("Refused") and "TOP SECRET" not in result


def test_read_symlink_escape_is_refused(sandbox, tmp_path):
    sandbox.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP SECRET")
    (sandbox / "link.txt").symlink_to(secret)
    result = st.read_sandbox_file.run(filename="link.txt")
    assert result.startswith("Refused") and "TOP SECRET" not in result


def test_read_directory_is_refused(sandbox):
    (sandbox / "sub").mkdir(parents=True)
    assert st.read_sandbox_file.run(filename="sub").startswith("Refused")


# --- FR-05.3: write -------------------------------------------------------


def test_write_creates_file_with_exact_contents(sandbox):
    content = "def f():\n    return {'a': 1}\n"
    result = st.write_sandbox_file.run(filename="pkg/solution.py", content=content)
    assert "pkg/solution.py" in result
    assert (sandbox / "pkg" / "solution.py").read_text() == content


@pytest.mark.parametrize("name", ["../escape.py", "a/../../escape.py"])
def test_write_outside_is_refused(sandbox, tmp_path, name):
    result = st.write_sandbox_file.run(filename=name, content="x")
    assert result.startswith("Refused")
    assert not (tmp_path / "escape.py").exists()


def test_write_absolute_path_is_refused(sandbox, tmp_path):
    target = tmp_path / "escape.py"
    result = st.write_sandbox_file.run(filename=str(target), content="x")
    assert result.startswith("Refused")
    assert not target.exists()


def test_write_empty_name_is_refused(sandbox):
    assert st.write_sandbox_file.run(filename="  ", content="x").startswith("Refused")


# --- FR-05.4 / FR-05.5: run (mocked Docker) -------------------------------


@pytest.fixture
def solution(sandbox):
    sandbox.mkdir()
    (sandbox / "solution.py").write_text("print(1)\n")
    return "solution.py"


def fake_run(returncode=0, stdout="", stderr="", calls=None):
    def run(cmd, **kwargs):
        if calls is not None:
            calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)

    return run


def test_run_success_returns_stdout_and_uses_isolated_container(
    monkeypatch, sandbox, solution
):
    calls = []
    monkeypatch.setattr(st.subprocess, "run", fake_run(0, "3.14159\n", "", calls))
    result = st.run_sandbox_python.run(filename=solution)
    assert result.strip() == "3.14159"

    cmd, kwargs = calls[0]
    assert cmd[:3] == ["docker", "run", "--rm"]
    assert cmd[cmd.index("--name") + 1].startswith(st.CONTAINER_PREFIX)
    for flag, value in [
        ("--network", "none"),
        ("--memory", "512m"),
        ("--cpus", "1"),
        ("--pids-limit", "128"),
        ("--user", f"{os.getuid()}:{os.getgid()}"),
        ("-v", f"{sandbox.resolve()}:/workspace"),
        ("-w", "/workspace"),
    ]:
        assert cmd[cmd.index(flag) + 1] == value
    assert cmd[-3:] == [st.DOCKER_IMAGE, "python", "solution.py"]
    assert cmd.count("-v") == 1
    assert kwargs["timeout"] == st.TIMEOUT_SECONDS
    assert "shell" not in kwargs


def test_run_success_appends_stderr(monkeypatch, solution):
    monkeypatch.setattr(st.subprocess, "run", fake_run(0, "ok\n", "a warning\n"))
    result = st.run_sandbox_python.run(filename=solution)
    assert result.startswith("ok") and "stderr:\na warning" in result


def test_run_nonzero_exit_reports_failure_with_output(monkeypatch, solution):
    monkeypatch.setattr(
        st.subprocess,
        "run",
        fake_run(1, "partial\n", "Traceback...\nZeroDivisionError: division by zero\n"),
    )
    result = st.run_sandbox_python.run(filename=solution)
    assert result.startswith("Execution failed (exit code 1).")
    assert "partial" in result and "ZeroDivisionError" in result


def test_run_docker_error_is_labelled(monkeypatch, solution):
    monkeypatch.setattr(
        st.subprocess, "run", fake_run(125, "", "Cannot connect to the Docker daemon")
    )
    result = st.run_sandbox_python.run(filename=solution)
    assert "exit code 125" in result and "Docker error" in result
    assert "Cannot connect" in result


def test_run_out_of_memory_is_labelled(monkeypatch, solution):
    monkeypatch.setattr(st.subprocess, "run", fake_run(137))
    result = st.run_sandbox_python.run(filename=solution)
    assert "exit code 137" in result and "memory limit" in result


def test_run_timeout_removes_container(monkeypatch, solution):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[1] == "run":
            raise subprocess.TimeoutExpired(cmd, kwargs["timeout"], output=b"partial")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(st.subprocess, "run", run)
    result = st.run_sandbox_python.run(filename=solution)

    assert result.startswith(f"Execution timed out after {st.TIMEOUT_SECONDS} seconds")
    assert "partial" in result
    name = calls[0][calls[0].index("--name") + 1]
    assert calls[1] == ["docker", "rm", "-f", name]


def test_run_without_docker_returns_message(monkeypatch, solution):
    def run(cmd, **kwargs):
        raise FileNotFoundError("docker")

    monkeypatch.setattr(st.subprocess, "run", run)
    result = st.run_sandbox_python.run(filename=solution)
    assert "Docker is not installed" in result


@pytest.mark.parametrize(
    "name, reason",
    [
        ("missing.py", "does not exist"),
        ("notes.txt", "not a Python"),
        ("../outside.py", "outside the sandbox"),
    ],
)
def test_run_refuses_before_calling_docker(sandbox, no_subprocess, name, reason):
    sandbox.mkdir()
    (sandbox / "notes.txt").write_text("hello")
    result = st.run_sandbox_python.run(filename=name)
    assert result.startswith("Refused") and reason in result


def test_sandbox_tools_list_matches_draft():
    assert [t.name for t in st.sandbox_tools] == [
        "list_sandbox_files",
        "read_sandbox_file",
        "write_sandbox_file",
        "run_sandbox_python",
    ]
