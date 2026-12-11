# Coder Crew Implementation Tasks

Source documents: `requirement.md` (FR-01, FR-02 with FR-02.1 to FR-02.5, FR-05 with FR-05.1 to FR-05.7, FR-07, FR-08) and `plan.md` (phases P-01 to P-06).

- `[x]` = completed and verified. `[ ]` = not completed. Items marked *Implemented — verification pending* have code in place but stay unchecked until verified.
- Task IDs are stable. Do not renumber them.
- New tasks follow `REQUIREMENTS_DRIVEN_DEVELOPMENT_WORKFLOW.md` (`T-FR-XX-NN`, `T-FR-XX-NN.N`). Flat `T-0NN` IDs created before RDDW are kept; where migrated, the old ID stays as a superseded entry pointing to its new ID. Active tasks reference the new IDs directly. Migrating the remaining flat IDs (FR-01, FR-05, FR-07, FR-08 tasks) needs owner approval.

## Phase P-01 — Baseline and Decision Gates

- [x] **T-001: Confirm the generated CrewAI project scaffold is present.**
  - Requirement: FR-01 · AC: AC-01
  - Verified: Repository inspection found `pyproject.toml` (`[tool.crewai] type = "crew"`, `crewai[tools]==1.14.1`), `src/coder/crew.py` (`@CrewBase class Coder`), `src/coder/main.py`, `src/coder/config/agents.yaml`, `src/coder/config/tasks.yaml`, and `src/coder/tools/`.

- [x] **T-002: Verify the project runtime and CrewAI version.**
  - Requirement: FR-01 · AC: AC-01
  - Depends on: T-001
  - Done when: In the project's `uv` environment, `uv run python -c "import crewai; print(crewai.__version__)"` prints the version, `crewai_tools` imports successfully, and the latest PyPI version and relevant changelog entries are recorded (per `AGENTS.md`).
  - Verified (2026-10-18):
    - Ran `uv sync` (uv 0.9.26), which created the project-local `.venv` (Python 3.12.7) and `uv.lock`, matching the sibling `stock_picker` and `financial_researcher` projects.
    - `crewai` 1.14.1 and `crewai-tools` 1.14.1 both import from `.venv`.
    - `Coder().crew()` builds the scaffold agents and tasks without an LLM call, using `OPENAI_API_KEY`.
    - Latest PyPI release: `crewai` 1.15.28.
    - Changelog entries relevant to this project:
      - 1.14.0: `CodeInterpreterTool` removed; code-execution parameters (`allow_code_execution`) deprecated. This affects O-1 in `plan.md` §4.4.
      - 1.14.3: E2B and Daytona sandbox tools added (candidates for O-3, but they need an upgrade).
      - 1.14.5: `CrewAgentExecutor` deprecated; crew agents default to `AgentExecutor`.
      - 1.14.7: pluggable default memory backends.
      - 1.15.0: JSON crew definitions.
      - No YAML `llm` or `output_file` changes are documented.
  - Finding: the project `.env` contains only `MODEL` and no `OPENAI_API_KEY`. The key is set in the repository root `.env`. Before `crewai run` can work, add the key to the project `.env` or pass `--env-file ../../.env`.

- [x] **T-003: Record the approved CrewAI target version.**
  - Requirement: FR-01 · AC: AC-01
  - Depends on: T-002
  - Done when: The owner confirms keeping `crewai[tools]==1.14.1` or approves an upgrade. This task does not change dependency files.
  - Decided 2026-12-10 (owner): keep `crewai[tools]==1.14.1`. Re-evaluate an upgrade after validation passes.

- [x] **T-004: Get approval for the sandbox design.**
  - Requirement: FR-05 · AC: AC-05, AC-FR-05-04, AC-FR-05-05 · Open questions: none (Q-01, Q-02, Q-04, Q-06 decided)
  - Done when: File retention (Q-02), container network and resource limits (the hardening flags in `plan.md` §4.4), and what `output/code-task-output.md` says on failure (Q-06) are recorded and approved.
  - Decided 2026-12-08:
    - Sandbox directory: `sandbox/` in the `coder` project root, created if it does not exist (FR-05.6).
    - Mechanism (Q-01): four custom sandbox tools that run Python in an ephemeral Docker container (draft FR 03; `plan.md` §4.4).
    - Filename (Q-04): chosen by the agent and passed to the tools.
    - Timeout: 60 seconds and image `python:3.13-slim`, from the draft example.
    - Failure reporting to the agent: FR-05.5.
  - Decided 2026-12-10 (owner):
    - Retention (Q-02): files in `sandbox/` are kept after a run.
    - Limits (Q-06): `--network none`, `--memory 512m`, `--cpus 1`, `--pids-limit 128`, `--user <uid>:<gid>` (TR-FR-05-07).
    - Output on failure (Q-06): the output file's Execution result section describes the failure or timeout (FR-02.4).

- [x] **T-005: Get approval for the assignment input interface and retained entry points.**
  - Requirement: FR-07 · AC: AC-07 · Open questions: none (Q-03 and Q-09 decided)
  - Done when: The owner decides whether `train`, `test`, and `run_with_trigger` stay supported (and how a trigger payload maps to `assignment`).
  - Decided 2026-12-08 (Q-03, draft FR 03, changed by CR-01): `run` reads `assignment` from the plain-text file `input/assignment.txt` in the `coder` project root.
  - Decided 2026-12-10 (Q-09, owner): keep all entry points. `run` is the priority; `train` and `test` get a minimal change to read `input/assignment.txt`; `replay` is unchanged; `run_with_trigger` is left as it is and not supported for now (no payload mapping).

- [x] **T-006: Get approval for memory scope and tracing destination.**
  - Requirement: FR-08 · AC: AC-08 · Open questions: none (Q-07, Q-08 decided)
  - Done when: Memory defaults/persistence and the tracing destination and authentication are recorded.
  - Decided 2026-12-10 (owner): CrewAI's default memory, kept between runs, cleared with `crewai reset-memories -a` (Q-07); CrewAI's default tracing service in the operator's CrewAI account, which may need `crewai login` (Q-08).

- [x] **T-029: Get a decision on the output file format.**
  - Requirement: FR-02 (FR-02.4; was FR-06) · AC: AC-FR-02-04 · Open question: none (Q-05 decided)
  - Done when: The owner either accepts "code plus summary" with no fixed structure, or approves a structure (for example, R-02). If a structure is approved, update `requirement.md` and T-FR-02-02.2.
  - Decided 2026-12-10 (owner): three sections (Code, Execution result, Summary); `requirement.md` FR-02.4 updated. The `tasks.yaml` change is T-FR-02-02.5.

## Phase P-02 — YAML Configuration

### FR-02: Define the Coder Crew

#### T-FR-02-01: Configure `agents.yaml`

- [x] T-FR-02-01.1: Replace the scaffold agents with the single `coder` agent and define its role (draft wording). *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-01.2: Define the `coder` goal with `{assignment}`, sandbox tools, and write-then-run instructions (draft wording). *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-01.3: Define the `coder` backstory (draft wording). *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-01.4: Configure `llm: openai/gpt-5.4-mini`. *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-01.5: Validate the agent configuration (`plan.md` §4.2, steps 1–3). *Verified 2026-12-11 (`tests/test_config.py`).*

Functional Requirement:
- FR-02 (FR-02.1, FR-02.2, FR-02.5)

Technical Requirements:
- TR-FR-02-01, TR-FR-02-02

Acceptance Criteria:
- AC-FR-02-01, AC-FR-02-02, AC-FR-02-05, AC-FR-02-06

Dependencies:
- T-001

Completion Conditions:
- `agents.yaml` has exactly one key, `coder`, with non-empty `role`, `goal`, and `backstory` matching `requirement.md` §3.1, and `llm: openai/gpt-5.4-mini`.
- `researcher` and `reporting_analyst` are gone; `{assignment}` is the only placeholder.

Verification Evidence:
- 2026-12-11: `uv run pytest` passes `tests/test_config.py` (YAML keys, wording, `llm`, placeholder, `agent`, `expected_output`, `output_file`) and `tests/test_crew_wiring.py` (`Coder()` builds; placeholder resolves).

#### T-FR-02-02: Configure `tasks.yaml`

- [x] T-FR-02-02.1: Replace the scaffold tasks with the single `coding_task`, with the draft description (including `{assignment}` and sandbox tools) and `agent: coder`. *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-02.2: Define `expected_output` as the code plus a summary of what was done (draft wording; no stricter format until T-029). *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-02.3: Configure `output_file: output/code-task-output.md`. *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-02.4: Validate the task configuration (`plan.md` §4.2, steps 1–3). *Verified 2026-12-11 (`tests/test_config.py`).*
- [x] T-FR-02-02.5: Update `expected_output` to the three-section structure approved under Q-05 (Code, Execution result, Summary; `plan.md` §4.2). Added 2026-12-10. *Verified 2026-12-11 (`tests/test_config.py`).*

Functional Requirement:
- FR-02 (FR-02.3, FR-02.4, FR-02.5)

Technical Requirements:
- TR-FR-02-01

Acceptance Criteria:
- AC-FR-02-03, AC-FR-02-04, AC-FR-02-05, AC-FR-02-06

Dependencies:
- T-001, T-FR-02-01 (the task references the `coder` agent); T-029 for the final output format.

Completion Conditions:
- `tasks.yaml` has exactly one key, `coding_task`, with `description` containing `{assignment}` and sandbox tools, `expected_output` asking for the Code, Execution result, and Summary sections, `agent: coder`, and `output_file: output/code-task-output.md`.
- `research_task` and `reporting_task` are gone; `{assignment}` is the only placeholder.

Verification Evidence:
- 2026-12-11: `uv run pytest` passes `tests/test_config.py` (YAML keys, wording, `llm`, placeholder, `agent`, `expected_output`, `output_file`) and `tests/test_crew_wiring.py` (`Coder()` builds; placeholder resolves).

#### T-FR-02-03: Add YAML configuration tests

- [x] T-FR-02-03.1: Add tests under `tests/` that parse both YAML files and check keys, field content, `llm`, `{assignment}`, `agent: coder`, `expected_output`, and `output_file`. *Verified 2026-12-11.*
- [x] T-FR-02-03.2: Confirm the tests pass against the new YAML without calling the model. *Verified 2026-12-11.*

Functional Requirement:
- FR-02

Technical Requirements:
- TR-FR-02-01, TR-FR-02-02

Acceptance Criteria:
- AC-FR-02-01 to AC-FR-02-06 (configuration parts)

Dependencies:
- T-FR-02-01, T-FR-02-02

Completion Conditions:
- Tests exist and pass in the project environment with no live model calls.

Verification Evidence:
- 2026-12-11: `tests/test_config.py` passes with no model calls.

#### Superseded P-02 tasks (kept for traceability)

- **T-007** → T-FR-02-01.1 to T-FR-02-01.3 (superseded 2026-10-19).
- **T-008** → T-FR-02-01.4 (superseded 2026-10-19).
- **T-009** → T-FR-02-02.1 (superseded 2026-10-19).
- **T-010** → T-FR-02-02.2, T-FR-02-02.3 (superseded 2026-10-19).
- **T-011** → T-FR-02-03 (superseded 2026-10-19).

Later tasks were updated on 2026-10-19 to reference the T-FR-02 IDs directly. These entries remain for historical lookup only.

## Phase P-03 — Sandbox Capability

- [x] **T-FR-05-01: Prepare the Docker runtime.**
  - Requirement: FR-05 (FR-05.4) · AC: AC-FR-05-04
  - Depends on: none. The Docker mechanism (Q-01) was decided on 2026-12-08; the rest of T-004 is not needed.
  - Done when: `docker info` succeeds in the project environment and `docker pull python:3.13-slim` has completed, so the first sandbox run does not spend its 60-second limit downloading the image. (Docker 29.8.2 engine found running on 2026-12-08; image not pulled yet.)
  - Verified (2026-12-11): `docker info` reports 29.8.2; `docker pull python:3.13-slim` completed (Python 3.13.18), and a `--network none` test container ran.

- [x] **T-012: Implement the four sandbox tools.**
  - Requirement: FR-05 (FR-05.1 to FR-05.6) · AC: AC-FR-05-01 to AC-FR-05-06 · TR: TR-FR-05-01 to TR-FR-05-06
  - Depends on: T-FR-05-01. Uses only the decisions already recorded in T-004 (mechanism, file names, sandbox location, timeout, image). Built against the pinned CrewAI 1.14.1; if T-003 approves an upgrade, recheck the `@tool` usage.
  - Done when: `src/coder/tools/sandbox_tools.py` replaces `custom_tool.py` and exports `sandbox_tools = [list_sandbox_files, read_sandbox_file, write_sandbox_file, run_sandbox_python]`, built with `@tool` from `crewai.tools` as designed in `plan.md` §4.4:
    - `SANDBOX_DIR` is `sandbox/` in the `coder` project root, resolved from the module's location, and every tool creates it if it is missing without emptying an existing one (FR-05.6).
    - `list_sandbox_files`, `read_sandbox_file`, and `write_sandbox_file` work only inside the sandbox and return a clear refusal otherwise (FR-05.1 to FR-05.3).
    - `run_sandbox_python(filename)` runs the file with `docker run --rm --name coder-sandbox-<uuid> -v {SANDBOX_DIR}:/workspace -w /workspace python:3.13-slim python <file>`, using list arguments and `timeout=60` (FR-05.4).
    - Results and errors follow the result-format table in `plan.md` §4.4: stdout on success; exit code, stdout, and stderr on failure; a timeout message; and clear messages for a missing file or missing Docker (FR-05.5).
  - Verified (2026-12-11): `src/coder/tools/sandbox_tools.py` exports `sandbox_tools` (four `@tool` functions); `tests/test_sandbox_tools.py` and `tests/test_sandbox_docker.py` pass.

- [x] **T-013: Enforce the sandbox limits.**
  - Requirement: FR-05 (FR-05.4 to FR-05.6) · AC: AC-FR-05-02 to AC-FR-05-05 · TR: TR-FR-05-01, TR-FR-05-05
  - TR: also TR-FR-05-07
  - Depends on: T-012 (T-004 decided 2026-12-10).
  - Done when: Path confinement rejects `..`, absolute paths, and symlink escapes; on timeout the named container is removed with `docker rm -f`; and the approved limits (`--network none`, `--memory 512m`, `--cpus 1`, `--pids-limit 128`, `--user <uid>:<gid>`; TR-FR-05-07) are in the `docker run` arguments. Exit code 137 is reported as a likely memory-limit stop. Every rejection is returned to the agent as a clear message.
  - Verified (2026-12-11): `..`, absolute-path, and symlink escapes are refused (unit tests); a timeout runs `docker rm -f` (mocked test) and leaves no `coder-sandbox-*` container (Docker test, 5-second limit); the limit flags are in the command (unit test), the network is blocked, and created files belong to the current user (Docker tests).

- [x] **T-014: Attach the sandbox tools to the `coder` agent.**
  - Requirements: FR-02, FR-05 (FR-05.7) · AC: AC-FR-05-07
  - Depends on: T-016 (creates the `coder` factory), T-012, T-013 (path confinement and timeout cleanup). Done in the same change as T-016.
  - Done when: The `coder` agent factory passes `tools=sandbox_tools` and nothing else. `allow_code_execution` and `code_execution_mode` are not used.
  - Verified (2026-12-11): the `coder` factory passes `tools=sandbox_tools` only; `test_one_agent_with_exactly_the_sandbox_tools` passes; the end-to-end run used the tools.

- [x] **T-015: Add sandbox tests.**
  - Requirement: FR-05 (FR-05.1 to FR-05.6) · AC: AC-FR-05-01 to AC-FR-05-06
  - Depends on: T-012, T-013. Needs `pytest` (approved 2026-12-10; `uv add --dev pytest`).
  - Done when: Tests follow `plan.md` §4.4 *Technical Validation Strategy*, using only harmless code and with `SANDBOX_DIR` pointed at a temporary directory:
    - Unit tests for list, read, and write, including path traversal, a missing sandbox being created, and an existing one keeping its contents.
    - Mocked `subprocess.run` tests for success, non-zero exit, Docker exit 125, timeout (checking `docker rm -f` is called), and `docker` not found.
    - Docker integration tests, marked and skipped when Docker is unavailable: known output, a raised error, a timeout, no access to a host file outside the sandbox, no network connection, a created file owned by the current user, and no leftover `coder-sandbox-*` containers.
  - Verified (2026-12-11): all unit, mocked, and Docker integration tests pass; the Docker tests ran (not skipped).

## Phase P-04 — Crew and Entry-Point Wiring

- [x] **T-016: Replace the scaffold factories in `crew.py` with `coder` and `coding_task`.**
  - Requirement: FR-02 (FR-02.1, FR-02.3) · AC: AC-FR-02-01, AC-FR-02-03, AC-FR-02-05 · TR: TR-FR-02-01, TR-FR-02-02
  - Depends on: T-FR-02-01, T-FR-02-02
  - Done when: `crew.py` has `@agent def coder` reading `self.agents_config["coder"]` and `@task def coding_task` reading `self.tasks_config["coding_task"]`, both with `# type: ignore[index]`. The `researcher`, `reporting_analyst`, `research_task`, and `reporting_task` factories and the `output_file='report.md'` argument are removed. `crew.py` sets no `llm` override.
  - Verified (2026-12-11): `crew.py` defines only `coder` and `coding_task` and sets no `llm` or `output_file`; `Coder().crew()` builds (wiring tests).

- [x] **T-017: Configure the crew flags.**
  - Requirement: FR-08 · AC: AC-08
  - Depends on: T-016. FR-08 fixes the settings; the T-006 decisions (memory scope, tracing destination) are needed before the end-to-end run (T-026) and its evidence (T-028), not to set the flags.
  - Done when: The `@crew` method returns `Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential, verbose=True, memory=True, tracing=True)` with no commented-out code left in the edited section.
  - Verified (2026-12-11): the crew is built with all six settings (`test_crew_settings`). Memory and tracing at run time are checked in T-028.

- [x] **T-FR-07-01: Create `input/assignment.txt`.**
  - Requirement: FR-07 · AC: AC-07
  - Depends on: none
  - Note: changed from `assignment.md` by change request CR-01 (2026-12-08); the task ID is unchanged.
  - Done when: `input/assignment.txt` exists in the `coder` project root as plain text (no Markdown formatting) and contains the owner's assignment from draft FR 03: "Write a python program to calculate the first 1,000,000 terms of this series, multiplying the total by 4: 1 - 1/3 + 1/5 - 1/7 + ..."
  - Verified (2026-12-08): `input/` created in the `coder` project root; `input/assignment.txt` is plain ASCII text containing exactly the owner's assignment sentence (checked with `cat` and `file`). Not ignored by git.

- [x] **T-018: Implement assignment input and validation in `main.py` for `run`.**
  - Requirement: FR-07 · AC: AC-07
  - Depends on: T-FR-07-01
  - Done when: `run` reads `assignment` from `input/assignment.txt` in the `coder` project root (located from `main.py`'s own path, `plan.md` §4.5), stops with a clear message if the file is missing, empty, or whitespace-only, and calls `kickoff(inputs={"assignment": assignment})` with the text unchanged. `topic`, `current_year`, and the unused `datetime` import are removed.
  - Verified (2026-12-11): `load_assignment()` reads `input/assignment.txt` and stops with a clear message when it is missing, empty, or whitespace-only; `run` passes it unchanged (tests). In the end-to-end run the assignment text was resolved and no literal `{assignment}` appeared.

- [x] **T-019: Update the other retained entry points for `assignment`.**
  - Requirement: FR-07 · AC: AC-07
  - Depends on: T-005, T-018
  - Done when: `train` and `test` pass `assignment` from `input/assignment.txt` (same loader and validation as `run`) instead of `topic`/`current_year`. `replay` and `run_with_trigger` stay unchanged (Q-09, 2026-12-10), and no entry point is removed from `main.py` or `[project.scripts]`.
  - Verified (2026-12-11): `train` and `test` pass the assignment (tests); `replay` and `run_with_trigger` are unchanged; no entry point was removed.

- [x] **T-020: Remove remaining scaffold leftovers.**
  - Requirements: FR-02 (FR-02.4), FR-08 · AC: AC-FR-02-04, AC-FR-02-05, AC-08
  - Depends on: T-014, T-016, T-017
  - Done when: Unused imports and the unused placeholder tool are removed (if not replaced in T-012), and there is no unrelated refactoring or formatting-only churn. `knowledge/user_preference.txt` is left unchanged.
  - Verified (2026-12-11): `custom_tool.py` removed (nothing imported it); scaffold comments in `crew.py` and the `datetime` import in `main.py` removed; `knowledge/user_preference.txt` unchanged.

- [x] **T-021: Add wiring and input tests.**
  - Requirements: FR-02, FR-05 (FR-05.7), FR-07, FR-08 · AC: AC-FR-02-01, AC-FR-02-03, AC-FR-02-05, AC-FR-02-06, AC-FR-05-07, AC-07, AC-08 · TR: TR-FR-02-01, TR-FR-02-02
  - Depends on: T-014, T-016, T-017, T-018, T-019
  - Done when: Tests (with no live model calls) confirm the crew has one agent with role from `coder` and one task, the `coder` agent has exactly the four sandbox tools (AC-FR-05-07), the exact crew flags, `assignment` from `input/assignment.txt` reaching kickoff with placeholders resolved, and a missing or empty `input/assignment.txt` being rejected.
  - Verified (2026-12-11): `tests/test_crew_wiring.py` passes with no model calls (a dummy key is set for building the LLM object).

- [x] **T-030: Make sure `output/` is created in the `coder` project root.**
  - Requirement: FR-02 (FR-02.4) · AC: AC-FR-02-04
  - Depends on: T-016, T-018
  - Done when: CrewAI 1.14.1 creates the missing `output/` directory (`create_directory=True` default, confirmed in `crewai/task.py`), but resolves `output/code-task-output.md` against the current working directory. The README (T-022) states that the crew is started from the `coder` project root, or `main.py` makes the path independent of the working directory if the owner prefers. A test confirms a missing `output/` ends up in the `coder` project root.
  - Verified (2026-12-11): the README says to start from the project root; `test_output_file_resolves_under_project_root` passes; the end-to-end run created `output/` in the project root.

### FR-08: Crew execution configuration

- [x] **T-FR-08-01: Print a clickable trace link at the end of a run, and name the trace "Coder".**
  - Requirement: FR-08 (FR-08.1) · AC: AC-FR-08-01
  - Depends on: T-017, T-028
  - Done when: `src/coder/trace_link.py` records the trace ID before CrewAI finalizes it, `main.run` prints the link on its own line after kickoff, nothing is printed when no trace is sent, and failures never affect the run (`plan.md` §4.6).
  - Verified (2026-12-11, naming): `crew.py` sets `name="Coder"`; `TraceLinkRecorder` renames an "Unknown Crew" batch and skips the empty batch that memory opened after finalization; 7 tests in `tests/test_trace_link.py` pass. An instrumented run (`…/trace_batches/1ba248c9-…`) started its trace as "Coder" and opened no batch after finalization.
  - Verified (2026-12-11): `tests/test_trace_link.py` passes (4 tests); run 7 ended with `CrewAI trace for this run:` followed by `https://app.crewai.com/crewai_plus/trace_batches/6bed7d68-9186-4bb1-8cf7-0f11ff059596` on one line.

## Phase P-05 — Documentation Alignment

- [x] **T-022: Rewrite the README for the Coder Crew.**
  - Requirements: FR-01, FR-02, FR-05, FR-07, FR-08 · AC: AC-01, AC-FR-02-01 to AC-FR-02-06, AC-05, AC-07, AC-08
  - Depends on: T-017, T-019, T-020
  - Done when: The README explains setup with `uv`, `OPENAI_API_KEY`, how to provide the assignment (edit `input/assignment.txt`), sandbox prerequisites (Docker running and `python:3.13-slim` pulled), the four sandbox tools, memory/tracing prerequisites, where the `.py` file and `output/code-task-output.md` are written, and how to reset memory. The research-crew and `report.md` text is gone.
  - Verified (2026-12-11): README rewritten for the Coder Crew; the research-crew and `report.md` text is gone.

- [x] **T-023: Document sandbox safety and failure behavior.**
  - Requirement: FR-05 · AC: AC-05
  - Depends on: T-004, T-013
  - Done when: The README (or a linked section) describes the sandbox isolation (ephemeral Docker container, only `sandbox/` mounted), the 60-second limit and the Q-06 limits (no network; memory, CPU, and process limits), and what the agent and operator see on success, failure, timeout, and when Docker is unavailable.
  - Verified (2026-12-11): the README's *The sandbox* section covers isolation, limits, the 60-second timeout, and every result case.

## Phase P-06 — Validation

- [ ] **T-024: Run lint and automated tests.**
  - Requirements: FR-01, FR-02, FR-05, FR-07, FR-08 · AC: AC-01, AC-FR-02-01 to AC-FR-02-06, AC-05, AC-FR-05-01 to AC-FR-05-07, AC-07, AC-08
  - Depends on: T-FR-02-03, T-015, T-021, T-022, T-023
  - Done when: `ruff check .` passes, all tests pass in the project environment, `coder.crew` imports, and the installed CrewAI version matches T-003.
  - Partial (2026-12-11): all 57 tests pass, `coder.crew` imports, and CrewAI is 1.14.1 (T-003). `ruff check .` (with the stricter global ruff rules) reports 13 findings, all in the scaffold's original error handling in `main.py` (BLE001, TRY002, EXE001; the unmodified scaffold had 14). New code is clean. Open: owner decision on whether to change the scaffold pattern.

- [x] **T-025: Validate access to `openai/gpt-5.4-mini`.**
  - Requirement: FR-02 (FR-02.2) · AC: AC-FR-02-02
  - Depends on: T-003, T-FR-02-01
  - Done when: One controlled call through CrewAI confirms the model works with the configured key. No secret is printed or committed.
  - Verified (2026-12-11): one CrewAI `LLM.call` to `openai/gpt-5.4-mini` returned `ok`, using the key from the repository root `.env`. No secret was printed.

- [x] **T-026: Run one harmless end-to-end assignment.**
  - Requirements: FR-02 (FR-02.3, FR-02.4, FR-02.5), FR-05, FR-07, FR-08 · AC: AC-FR-02-03, AC-FR-02-04, AC-FR-02-06, AC-05, AC-07, AC-08
  - Depends on: T-024, T-025, T-FR-07-01, T-006 (the run turns on memory and tracing, so their scope and destination must be approved first)
  - Done when: With the owner's assignment from `input/assignment.txt`, the run log shows `{assignment}` resolved, the agent using the sandbox tools to write a `.py` file in `sandbox/` in the `coder` project root (created if it was missing), the file run in a Docker container, and the printed result (about 3.14159165358979) returned to the agent.
  - Attempted (2026-12-11), `uv run --env-file ../../.env crewai run` with no `sandbox/` or `output/`: the assignment was resolved; the agent listed the sandbox, wrote `sandbox/pi_series.py`, ran it in Docker, and got `3.1415916535897743`; `sandbox/` and `output/` were created in the project root; no container was left. **Blocked:** CrewAI memory failed with OpenAI error 403 ("You are not allowed to generate embeddings from this model"), and the crew exited with status 1 after writing the output. No trace link was shown: there is no CrewAI login, and the first-run tracing prompt received no input and saved "declined" in `~/Library/Application Support/coder/.crewai_user.json`.
  - Verified (2026-12-11, run 3, plain `crewai run` after `main.py` loads both `.env` files): the run completed with no errors. The assignment was resolved; the agent wrote `sandbox/solution.py`, ran it in Docker, and got `3.1415916535897743`; no container was left. The earlier memory failure was caused by `MODEL` in `.env` being used as the embedding model; fixed by `EMBEDDINGS_OPENAI_MODEL_NAME=text-embedding-3-small` in the project `.env` (`plan.md` §4.6).

- [x] **T-027: Verify the output file.**
  - Requirement: FR-02 (FR-02.4) · AC: AC-FR-02-04
  - Depends on: T-026
  - Done when: `output/code-task-output.md` exists in the `coder` project root (with `output/` created by the run if it was missing) and has the Code, Execution result, and Summary sections: the Python code, its printed result (about 3.14159165358979) or failure description, and a non-empty summary that match the assignment.
  - Evidence from the 2026-12-11 run: `output/code-task-output.md` has the Code, Execution result (`3.1415916535897743`), and Summary sections. Recheck after a clean T-026 run.
  - Verified (2026-12-11, run 3): `output/code-task-output.md` in the project root has the Code, Execution result (`3.1415916535897743`), and Summary sections, matching the assignment.

- [x] **T-028: Verify memory and tracing, and record acceptance evidence.**
  - Requirement: FR-08 · AC: AC-08
  - Depends on: T-006, T-026
  - Done when: The run shows memory and tracing enabled with no configuration errors, trace evidence is available at the approved destination, and results for AC-01, AC-FR-02-01 to AC-FR-02-06, AC-05, AC-FR-05-01 to AC-FR-05-07, AC-07, and AC-08 are recorded.
  - Blocked (2026-12-11): memory needs embedding access on the OpenAI key; tracing needs `crewai login` and the saved "declined" preference reset (see T-026).
  - Partial (2026-12-11, run 3): memory works: no memory errors, and 3 records were saved to CrewAI's memory store. Tracing is enabled (`tracing=True`, `CREWAI_TRACING_ENABLED=true`) but no trace link was shown, and there is no CrewAI login. Open: owner runs `crewai login`, then a run is checked for a trace in the CrewAI account (Q-08).
  - Verified (2026-12-11, runs 6 and 7): after `crewai login` and loading `.env` before importing CrewAI, plain `crewai run` completed with no errors, memory saved ("Memory Save Completed"), and CrewAI reported "Trace batch finalized" with account trace links (`…/crewai_plus/trace_batches/9e597ac1-…` and `…/6bed7d68-…`). Earlier runs sent no trace because `main.py` loaded `.env` after importing CrewAI (fixed).

## Traceability Matrix

| FR | Acceptance criteria | Technical requirements | Phases | Tasks |
|----|---------------------|------------------------|--------|-------|
| FR-01 | AC-01 | — | P-01, P-05, P-06 | T-001 ✅, T-002 ✅, T-003 ✅, T-022, T-024 |
| FR-02 | AC-FR-02-01 to AC-FR-02-06 | TR-FR-02-01, TR-FR-02-02 | P-01, P-02, P-03, P-04, P-05, P-06 | T-029, T-FR-02-01, T-FR-02-02, T-FR-02-03, T-014, T-016, T-020, T-021, T-022, T-024, T-025, T-026, T-027, T-028, T-030 |
| FR-03 | AC-03 (superseded) | — | — | Superseded by FR-02.2 |
| FR-04 | AC-04 (superseded) | — | — | Superseded by FR-02.3 |
| FR-05 | AC-05, AC-FR-05-01 to AC-FR-05-07 | TR-FR-05-01 to TR-FR-05-06 | P-01, P-03, P-05, P-06 | T-004, T-FR-05-01, T-012, T-013, T-014, T-015, T-021, T-023, T-024, T-026 |
| FR-06 | AC-06 (superseded) | — | — | Superseded by FR-02.4 |
| FR-07 | AC-07 | — | P-01, P-04, P-05, P-06 | T-005, T-FR-07-01, T-018, T-019, T-021, T-022, T-024, T-026 |
| FR-08 | AC-08, AC-FR-08-01 | — | P-01, P-04, P-05, P-06 | T-006, T-017, T-020, T-021, T-022, T-024, T-026, T-028, T-FR-08-01 |

### Dependency changes (2026-12-10)

Owner-approved changes to task order. No task IDs or scopes changed.

| Task | Before | After | Reason |
|------|--------|-------|--------|
| T-014 | T-FR-02-01, T-012, T-013 | T-016, T-012, T-013 | T-014 adds tools to the `coder` factory that T-016 creates; the old order was circular. |
| T-016 | T-FR-02-01, T-FR-02-02, T-014 | T-FR-02-01, T-FR-02-02 | Same cycle; T-014 and T-016 are done in one change. |
| T-FR-05-01 | T-004 | none | Only the mechanism (Q-01) was needed, and it is decided. |
| T-012 | T-003, T-004, T-FR-05-01 | T-FR-05-01 | The tools need only decided parts of T-004; the CrewAI pin (1.14.1) stays unless T-003 changes it. |
| T-013, T-015 | T-012 (and T-013) | Unchanged, but only the Q-06 limits wait for T-004 | Confinement and cleanup do not depend on Q-06. |
| T-017 | T-006, T-016 | T-016 | FR-08 fixes the flags; Q-07 and Q-08 matter for validation. |
| T-026 | T-024, T-025, T-FR-07-01 | adds T-006 | Memory and tracing are on during the run, so Q-07 and Q-08 must be decided first. |

### Identifier migration (2026-10-19)

| Old ID | New ID |
|--------|--------|
| T-007 | T-FR-02-01.1 to T-FR-02-01.3 |
| T-008 | T-FR-02-01.4 |
| T-009 | T-FR-02-02.1 |
| T-010 | T-FR-02-02.2, T-FR-02-02.3 |
| T-011 | T-FR-02-03 |
| FR-03 / AC-03 | FR-02.2 / AC-FR-02-02 |
| FR-04 / AC-04 | FR-02.3 / AC-FR-02-03 |
| FR-06 / AC-06 | FR-02.4 / AC-FR-02-04 |
| AC-02 | AC-FR-02-01 |
| AC-09 | AC-FR-02-03, AC-FR-02-05 |
