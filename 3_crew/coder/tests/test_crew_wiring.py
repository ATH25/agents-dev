"""Crew wiring and assignment input tests (T-021, T-030). No model calls."""

import inspect
from pathlib import Path

import pytest
from crewai import Process

from coder import crew as crew_module
from coder import main
from coder.crew import Coder
from coder.tools.sandbox_tools import sandbox_tools

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OWNER_ASSIGNMENT = (
    "Write a python program to calculate the first 1,000,000 terms of this "
    "series, multiplying the total by 4: 1 - 1/3 + 1/5 - 1/7 + ..."
)


@pytest.fixture
def built_crew(monkeypatch):
    # Building the LLM needs a key value; no request is made.
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-used")
    return Coder().crew()


# --- FR-02 / FR-05.7 / FR-08: crew wiring ---------------------------------


def test_one_agent_with_exactly_the_sandbox_tools(built_crew):
    assert len(built_crew.agents) == 1
    agent = built_crew.agents[0]
    assert agent.role.strip().startswith("The role of this agent is to code.")
    assert [t.name for t in agent.tools] == [t.name for t in sandbox_tools]


def test_one_task_done_by_the_coder(built_crew):
    assert len(built_crew.tasks) == 1
    task = built_crew.tasks[0]
    assert task.agent is built_crew.agents[0]
    assert task.output_file == "output/code-task-output.md"


def test_crew_settings(built_crew):
    assert built_crew.name == "Coder"
    assert built_crew.process == Process.sequential
    assert built_crew.verbose is True
    assert built_crew.memory is True
    assert built_crew.tracing is True


def test_crew_py_sets_no_model_or_output_file():
    source = inspect.getsource(crew_module)
    assert "llm=" not in source
    assert "output_file" not in source
    assert "code_execution" not in source


def test_assignment_is_interpolated(built_crew):
    text = "Print {braces} safely"
    built_crew._interpolate_inputs({"assignment": text})
    goal = built_crew.agents[0].goal
    description = built_crew.tasks[0].description
    for resolved in (goal, description):
        assert text in resolved
        assert "{assignment}" not in resolved


# --- FR-07: assignment input ----------------------------------------------


def test_assignment_file_is_in_project_root_with_owner_text():
    assert main.ASSIGNMENT_FILE == PROJECT_ROOT / "input" / "assignment.txt"
    assert main.ASSIGNMENT_FILE.read_text(encoding="utf-8").strip() == OWNER_ASSIGNMENT


def test_load_assignment_strips_whitespace(tmp_path, monkeypatch):
    path = tmp_path / "assignment.txt"
    path.write_text("\n  Do the thing.  \n", encoding="utf-8")
    monkeypatch.setattr(main, "ASSIGNMENT_FILE", path)
    assert main.load_assignment() == "Do the thing."


def test_missing_assignment_file_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "ASSIGNMENT_FILE", tmp_path / "input" / "assignment.txt")
    with pytest.raises(SystemExit, match="Assignment file not found"):
        main.load_assignment()


@pytest.mark.parametrize("content", ["", "   \n\t\n"])
def test_empty_assignment_file_stops(tmp_path, monkeypatch, content):
    path = tmp_path / "assignment.txt"
    path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(main, "ASSIGNMENT_FILE", path)
    with pytest.raises(SystemExit, match="Assignment file is empty"):
        main.load_assignment()


class FakeCrew:
    def __init__(self, calls):
        self.calls = calls
        self.name = "Coder"

    def kickoff(self, inputs):
        self.calls.append(("kickoff", inputs))

    def train(self, n_iterations, filename, inputs):
        self.calls.append(("train", inputs))

    def test(self, n_iterations, eval_llm, inputs):
        self.calls.append(("test", inputs))


@pytest.fixture
def fake_coder(monkeypatch):
    calls = []

    class FakeCoder:
        def crew(self):
            return FakeCrew(calls)

    monkeypatch.setattr(main, "Coder", FakeCoder)
    return calls


@pytest.mark.parametrize(
    "entry_point, argv, call",
    [
        ("run", ["run_crew"], "kickoff"),
        ("train", ["train", "1", "out.json"], "train"),
        ("test", ["test", "1", "gpt-4o-mini"], "test"),
    ],
)
def test_entry_points_pass_the_assignment(
    fake_coder, monkeypatch, entry_point, argv, call
):
    monkeypatch.setattr(main.sys, "argv", argv)
    getattr(main, entry_point)()
    assert fake_coder == [(call, {"assignment": OWNER_ASSIGNMENT})]


def test_run_does_not_start_without_assignment(fake_coder, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "ASSIGNMENT_FILE", tmp_path / "missing.txt")
    with pytest.raises(SystemExit):
        main.run()
    assert fake_coder == []


# --- FR-02.4 / T-030: output location -------------------------------------


def test_output_file_resolves_under_project_root(built_crew, monkeypatch):
    # `crewai run` starts from the project root; CrewAI resolves the
    # relative output path against the working directory.
    monkeypatch.chdir(PROJECT_ROOT)
    resolved = Path(built_crew.tasks[0].output_file).resolve()
    assert resolved == PROJECT_ROOT / "output" / "code-task-output.md"
