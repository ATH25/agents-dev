#!/usr/bin/env python
import sys
import warnings
from pathlib import Path

from dotenv import load_dotenv

# src/coder/main.py -> parents[2] is the coder project root and parents[4] is
# the agents-dev repository root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(__file__).resolve().parents[4]
ASSIGNMENT_FILE = PROJECT_ROOT / "input" / "assignment.txt"

# Load .env files before importing CrewAI: CrewAI decides at import time
# whether to collect traces (CREWAI_TRACING_ENABLED). Values already in the
# environment win; then the project .env; then the repository root .env.
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(REPO_ROOT / ".env")

from coder.crew import Coder  # must stay below load_dotenv
from coder.trace_link import TraceLinkRecorder

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def load_assignment() -> str:
    """Read the assignment from input/assignment.txt (FR-07).

    Stops with a clear message if the file is missing, unreadable, or empty.
    """
    try:
        assignment = ASSIGNMENT_FILE.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise SystemExit(
            f"Assignment file not found: {ASSIGNMENT_FILE}\n"
            "Create it and write the coding assignment in it as plain text."
        )
    except (OSError, UnicodeDecodeError) as error:
        raise SystemExit(f"Could not read assignment file {ASSIGNMENT_FILE}: {error}")
    if not assignment:
        raise SystemExit(
            f"Assignment file is empty: {ASSIGNMENT_FILE}\n"
            "Write the coding assignment in it as plain text."
        )
    return assignment


def run():
    """
    Run the crew.
    """
    inputs = {"assignment": load_assignment()}
    trace_link = TraceLinkRecorder()

    try:
        crew = Coder().crew()
        trace_link.install(crew_name=crew.name)
        crew.kickoff(inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")
    finally:
        trace_link.print_link()


def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = {"assignment": load_assignment()}
    try:
        Coder().crew().train(
            n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs
        )

    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        Coder().crew().replay(task_id=sys.argv[1])

    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = {"assignment": load_assignment()}

    try:
        Coder().crew().test(
            n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs
        )

    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")


def run_with_trigger():
    """
    Run the crew with trigger payload.
    """
    import json

    if len(sys.argv) < 2:
        raise Exception(
            "No trigger payload provided. Please provide JSON payload as argument."
        )

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError:
        raise Exception("Invalid JSON payload provided as argument")

    inputs = {
        "crewai_trigger_payload": trigger_payload,
        "topic": "",
        "current_year": "",
    }

    try:
        result = Coder().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}")
