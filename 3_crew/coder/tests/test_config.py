"""YAML configuration tests for FR-02 (T-FR-02-03). No model calls."""

import re
from pathlib import Path

import pytest
import yaml

CONFIG_DIR = Path(__file__).resolve().parents[1] / "src" / "coder" / "config"


@pytest.fixture(scope="module")
def agents():
    return yaml.safe_load((CONFIG_DIR / "agents.yaml").read_text())


@pytest.fixture(scope="module")
def tasks():
    return yaml.safe_load((CONFIG_DIR / "tasks.yaml").read_text())


def placeholders(text: str) -> set[str]:
    return set(re.findall(r"\{([A-Za-z_][A-Za-z0-9_\-]*)\}", text))


def test_only_the_coder_agent(agents):
    assert list(agents) == ["coder"]


def test_coder_agent_fields(agents):
    coder = agents["coder"]
    assert coder["role"].strip() == (
        "The role of this agent is to code. Use Python as the coding language."
    )
    goal = " ".join(coder["goal"].split())
    assert goal.startswith(
        "To code a given task. You use your sandbox tools to achieve this "
        "assignment: {assignment}"
    )
    assert "Write a Python file in the sandbox directory" in goal
    assert "Then run it to check the output." in goal
    backstory = " ".join(coder["backstory"].split())
    assert backstory.startswith("You are an expert Python coder")
    assert "well-structured and easy to understand" in backstory


def test_coder_model(agents):
    assert agents["coder"]["llm"] == "openai/gpt-5.4-mini"


def test_only_the_coding_task(tasks):
    assert list(tasks) == ["coding_task"]


def test_coding_task_fields(tasks):
    task = tasks["coding_task"]
    assert " ".join(task["description"].split()) == (
        "To code a given task. You use your sandbox tools to achieve this "
        "assignment: {assignment}"
    )
    assert task["agent"] == "coder"
    assert task["output_file"] == "output/code-task-output.md"


def test_expected_output_has_three_sections(tasks):
    expected = tasks["coding_task"]["expected_output"]
    assert "The code for the given task with a summary of what you did" in " ".join(
        expected.split()
    )
    for heading in ("## Code", "## Execution result", "## Summary"):
        assert heading in expected


def test_assignment_is_the_only_placeholder(agents, tasks):
    found = set()
    for config in (agents["coder"], tasks["coding_task"]):
        for value in config.values():
            found |= placeholders(str(value))
    assert found == {"assignment"}
    assert "{assignment}" in agents["coder"]["goal"]
    assert "{assignment}" in tasks["coding_task"]["description"]
