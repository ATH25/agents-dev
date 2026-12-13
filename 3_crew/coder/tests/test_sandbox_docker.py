"""Docker integration tests for run_sandbox_python (FR-05.4, FR-05.5, T-015).

Skipped when Docker is not running or the image is not pulled.
"""

import os
import subprocess

import pytest

from coder.tools import sandbox_tools as st


def _docker_ready() -> bool:
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", st.DOCKER_IMAGE],
            check=False,
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(not _docker_ready(), reason="Docker or image not available"),
]


def _leftover_containers() -> list[str]:
    result = subprocess.run(
        ["docker", "ps", "-a", "--filter", f"name={st.CONTAINER_PREFIX}", "-q"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.stdout.split()


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    directory = tmp_path / "sandbox"
    monkeypatch.setattr(st, "SANDBOX_DIR", directory)
    yield directory
    assert _leftover_containers() == []


def run_script(code: str) -> str:
    st.write_sandbox_file.run(filename="script.py", content=code)
    return st.run_sandbox_python.run(filename="script.py")


def test_known_output_is_returned(sandbox):
    result = run_script("print(sum(range(10)))\n")
    assert result.strip() == "45"


def test_working_folder_is_the_sandbox(sandbox):
    st.write_sandbox_file.run(filename="data.txt", content="from the sandbox")
    result = run_script(
        "import os\nprint(os.getcwd())\nprint(open('data.txt').read())\n"
    )
    assert result.splitlines() == ["/workspace", "from the sandbox"]


def test_raised_error_reports_exit_code_and_message(sandbox):
    result = run_script("print('before')\n1 / 0\n")
    assert result.startswith("Execution failed (exit code 1).")
    assert "before" in result and "ZeroDivisionError" in result


def test_timeout_stops_the_container(sandbox, monkeypatch):
    monkeypatch.setattr(st, "TIMEOUT_SECONDS", 5)
    result = run_script("import time\ntime.sleep(60)\n")
    assert result.startswith("Execution timed out after 5 seconds")


def test_host_file_outside_sandbox_is_not_visible(sandbox, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP SECRET")
    result = run_script(f"print(open({str(secret)!r}).read())\n")
    assert result.startswith("Execution failed")
    assert "FileNotFoundError" in result and "TOP SECRET" not in result


def test_network_is_unavailable(sandbox):
    result = run_script(
        "import socket\nsocket.create_connection(('1.1.1.1', 53), timeout=3)\n"
    )
    assert result.startswith("Execution failed")
    assert "OSError" in result or "Error" in result


def test_created_files_belong_to_the_operator(sandbox):
    result = run_script("open('created.txt', 'w').write('hi')\nprint('done')\n")
    assert result.strip() == "done"
    created = sandbox / "created.txt"
    assert created.read_text() == "hi"
    assert created.stat().st_uid == os.getuid()
    assert (sandbox / "script.py").exists()
