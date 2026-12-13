# Coder Crew Technical Implementation Plan

## 1. Technical Overview

The technical objective is to turn the existing CrewAI scaffold into the single-agent Coder Crew defined in `requirement.md`.

The proposed solution:

- Keeps the scaffold's YAML plus `@CrewBase` structure.
- Replaces the generated research example with one `coder` agent and one `coding_task`.
- Reads a non-empty `assignment` from `input/assignment.txt` and supplies it at kickoff.
- Gives the agent four sandbox tools (list, read, write, run) so it can write a Python file and run it in an ephemeral Docker container.
- Writes the task result to `output/code-task-output.md`.
- Enables the required sequential process, verbose output, memory, and tracing.

The draft's FR 03 (folded into FR-05 on 2026-12-08) chose the sandbox mechanism (custom tools that run code in Docker) and the input source, which change request CR-01 set to the plain-text file `input/assignment.txt`. The remaining decision gates in Phase P-01 (file retention, container limits, entry points, memory, tracing, output format, and the CrewAI version) were all decided by the owner on 2026-12-10. Implementation progress and verification evidence are tracked in `tasks.md`.

### Requirements baseline

| Item | Value |
|------|-------|
| Approved requirements | FR-01, FR-02 (FR-02.1 to FR-02.5), FR-05 (FR-05.1 to FR-05.7; source: draft FR 03), FR-07, FR-08 (`requirement.md`). FR-03, FR-04, FR-06 superseded by FR-02.2 to FR-02.4. |
| Acceptance criteria | AC-01, AC-FR-02-01 to AC-FR-02-06, AC-05, AC-FR-05-01 to AC-FR-05-07, AC-07, AC-08 (AC-02, AC-03, AC-04, AC-06, AC-09 superseded) |
| Completed | FR-01 |
| Pending | FR-02 (YAML implemented, verification pending), FR-05, FR-07, FR-08 |
| Decided open questions | Q-01 (Docker-based sandbox tools), Q-03 (`input/assignment.txt`), Q-04 (agent chooses the filename), all on 2026-12-08 from draft FR 03. Q-02 (keep sandbox files), Q-05 (three-section output), Q-06 (no network; resource limits), Q-07 (default memory, kept), Q-08 (default CrewAI tracing), Q-09 (keep all entry points; trigger deferred), Q-10 (FR-07, FR-08 approved), and CrewAI 1.14.1 kept (T-003), all on 2026-12-10. |
| Blocking open questions | None. |

## 2. Current State Assessment

Updated 2026-12-11 after the P-02 to P-05 implementation. Task evidence is in `tasks.md`.

| Area | Evidence | Status | Requirements |
|------|----------|--------|--------------|
| Project scaffold | `pyproject.toml` (`[tool.crewai] type = "crew"`), `src/coder/crew.py` (`@CrewBase class Coder`), `main.py`, `config/agents.yaml`, `config/tasks.yaml`, `tools/custom_tool.py`, empty `tests/`. | Already implemented | FR-01 |
| Dependency declaration | `crewai[tools]==1.14.1`, Python `>=3.10,<3.14`. | Already implemented (declaration) | FR-01 |
| Runtime environment | Project-local `.venv` (Python 3.12.7) and `uv.lock` created by `uv sync` (uv 0.9.26); `crewai` 1.14.1 and `crewai-tools` 1.14.1 import from it (T-002, 2026-10-18). The project `.env` holds only `MODEL`; `OPENAI_API_KEY` is in the repository root `.env`. | Verified (T-002) | FR-01 |
| `agents.yaml` | Only `coder` with draft role/goal/backstory, `{assignment}`, and `llm: openai/gpt-5.4-mini`. | Verified (`tests/test_config.py`) | FR-02.1, FR-02.2, FR-02.5 |
| `tasks.yaml` | Only `coding_task` with the FR-02.3 wording, the three-section `expected_output`, `agent: coder`, and `output_file: output/code-task-output.md`. | Verified (`tests/test_config.py`) | FR-02.3, FR-02.4, FR-02.5 |
| `crew.py` agent/task factories | `coder` (with `tools=sandbox_tools`) and `coding_task`; no `llm` or `output_file`. | Verified (`tests/test_crew_wiring.py`) | FR-02, FR-05.7 |
| Sandbox / code execution | `src/coder/tools/sandbox_tools.py` with the four tools, path confinement, timeout cleanup, and the Q-06 limits. `custom_tool.py` removed. | Verified (unit and Docker tests) | FR-05.1 to FR-05.7 |
| Docker | Docker 29.8.2 running; `python:3.13-slim` pulled on 2026-12-11. | Verified (T-FR-05-01) | FR-05.4 |
| Assignment input | `input/assignment.txt` holds the owner's assignment; `run`, `train`, and `test` read it through `load_assignment()`; `replay` and `run_with_trigger` unchanged (Q-09). | Verified (tests; end-to-end run) | FR-07 |
| Crew settings | All six settings set. Run 3 (2026-12-11) completed with memory working (embedding model set in `.env`, §4.6). Tracing shows no link without a CrewAI login (T-028). | Memory verified; tracing pending | FR-08 |
| Output artifact | Run 3 (2026-12-11) wrote `output/code-task-output.md` in the project root with the three sections. | Verified (T-027) | FR-02.4 |
| Sandbox directory | Created by the tools on first use; the 2026-12-11 run left `sandbox/pi_series.py`. | Verified | FR-05.6 |
| Tests | 57 tests in `tests/` (`pytest` dev dependency); Docker tests are marked `docker`. | Passing | All |
| README | Rewritten for the Coder Crew (setup, input, sandbox, outputs, memory, tracing). | Implemented | — |
| `knowledge/user_preference.txt` | Scaffold sample file; not referenced by the crew. No requirement uses it. | Out of scope; leave unchanged | — |

### Reusable functionality

- `@CrewBase` class, `@agent` / `@task` / `@crew` decorators, and YAML loading.
- The existing crew constructor's `agents`, `tasks`, `process`, and `verbose` arguments.
- `main.py` entry-point functions and `pyproject.toml` script entries.
- `tools/` package location for a custom sandbox tool, if one is chosen.

### Version and documentation notes

- The pinned and installed CrewAI version is 1.14.1. T-002 (2026-10-18) recorded 1.15.28 as the latest PyPI release and the relevant changelog entries. An upgrade is not an approved requirement; T-003 (2026-12-10) keeps 1.14.1 and re-evaluates after validation. Per `AGENTS.md`, re-check PyPI and the changelog before writing code that depends on newer behavior.
- CrewAI 1.14.1 supports YAML agent/task configuration, `llm` in agent YAML, `output_file` in task YAML, and placeholder interpolation from `kickoff(inputs=...)`. T-002 found no changelog changes to YAML `llm` or `output_file`.
- CrewAI 1.14.0 removed `CodeInterpreterTool` and deprecated `allow_code_execution` / `code_execution_mode`; the docs recommend a dedicated sandbox. The project therefore uses its own Docker-based sandbox tools (Q-01 decided 2026-12-08; see Section 4.4). E2B and Daytona sandbox tools arrived in 1.14.3 and are not used.

## 3. Proposed Architecture

```mermaid
flowchart LR
    A["input/assignment.txt<br/>(coder root)"] --> B["main.py<br/>inputs = {assignment}"]
    B --> C["Coder crew<br/>crew.py @CrewBase"]
    D["agents.yaml<br/>coder + llm"] --> C
    E["tasks.yaml<br/>coding_task"] --> C
    C --> F["coder agent<br/>openai/gpt-5.4-mini"]
    F --> G["Sandbox tools<br/>list / read / write / run"]
    G --> H["coder/sandbox/<br/>(created if missing)"]
    G --> N["docker run --rm<br/>python:3.13-slim<br/>sandbox → /workspace"]
    N --> H
    N --> I["Execution result<br/>stdout / stderr / exit code"]
    I --> F
    F --> J["coding_task result<br/>code + summary"]
    J --> K["coder/output/code-task-output.md<br/>(created if missing)"]
    C -.-> L["CrewAI memory"]
    C -.-> M["CrewAI tracing"]
```

### Execution sequence

```mermaid
sequenceDiagram
    participant U as Operator
    participant M as main.py
    participant C as Coder crew
    participant A as coder agent
    participant S as Sandbox tools
    participant D as Docker container
    U->>M: crewai run
    M->>M: read input/assignment.txt, validate non-empty
    M->>C: kickoff(inputs={"assignment": ...})
    C->>A: run coding_task (sequential)
    A->>S: list / write .py file (create sandbox/ if missing)
    A->>S: run_sandbox_python(filename)
    S->>D: docker run --rm (sandbox mounted, timeout)
    D-->>S: stdout / stderr / exit code
    S-->>A: output or error information
    A-->>C: code + summary
    C->>C: write output/code-task-output.md (create output/ if missing)
```

### Component responsibilities

| Component | Responsibility | Requirements |
|-----------|----------------|--------------|
| `src/coder/config/agents.yaml` | Define only `coder` with role, goal, backstory, and `llm: openai/gpt-5.4-mini`. | FR-02.1, FR-02.2, FR-02.5 |
| `src/coder/config/tasks.yaml` | Define only `coding_task` with `{assignment}`, `agent: coder`, code-plus-summary expected output, and `output_file`. | FR-02.3, FR-02.4, FR-02.5 |
| `src/coder/crew.py` | `coder` and `coding_task` factories matching YAML keys; attach the four sandbox tools to `coder`; build the crew with the required flags. | FR-02, FR-05.7, FR-08 |
| `src/coder/tools/sandbox_tools.py` | The four sandbox tools; create `sandbox/` if it is missing; confine every path to it; run Python in an ephemeral Docker container; return output or error information. | FR-05.1 to FR-05.6 |
| `input/assignment.txt` (coder root) | Holds the owner's assignment text; read by `main.py`. | FR-07 |
| `src/coder/main.py` | Read and validate `assignment` from `input/assignment.txt` and pass it to every retained kickoff path. | FR-07 |
| CrewAI runtime | Model access, memory storage/embeddings, tracing. | FR-02.2, FR-08 |
| `tests/` | Configuration, wiring, input, and sandbox tests. | FR-01, FR-02, FR-05, FR-07, FR-08 |

## 4. Technical Approach

### 4.1 Keep the classic scaffold — FR-01, FR-02

Keep the classic YAML plus `@CrewBase` scaffold (`agents_config`, `tasks_config`), because FR-02 requires `agents.yaml` and `tasks.yaml`. (Moved here from `requirement.md` A-01 on 2026-12-10.) Factory method names must match YAML keys exactly (`coder`, `coding_task`). Config dictionary access keeps `# type: ignore[index]`, following `AGENTS.md`.

### 4.2 FR-02: Technical Implementation Plan

#### Objective

Define the Coder Crew's single agent and single task in YAML (`requirement.md` §3.1, FR-02.1 to FR-02.5).

#### Technical Requirements

- **TR-FR-02-01: YAML keys match factory names.** The agent key `coder` and task key `coding_task` must match the `@agent` / `@task` method names in `crew.py` exactly. CrewAI 1.14.1 resolves `agent: coder` by calling the `coder` factory when the crew class is created (`crewai/project/crew_base.py`, `_map_task_variables`).
- **TR-FR-02-02: Model set in configuration only.** The model is declared in `agents.yaml` only. `crew.py` must not pass an `llm` argument.

#### Agent configuration (`src/coder/config/agents.yaml`) — FR-02.1, FR-02.2, FR-02.5

| Key | Value |
|-----|-------|
| Agent key | `coder` (only key; `researcher` and `reporting_analyst` removed) |
| `role` | Draft wording: "The role of this agent is to code. Use Python as the coding language." |
| `goal` | Draft wording, including `{assignment}`, sandbox tools, and write-then-run instructions. |
| `backstory` | Draft wording: thorough expert Python coder, well-structured and easy-to-understand code. |
| `llm` | `openai/gpt-5.4-mini` (resolved by CrewAI's `provider/model` format; needs `OPENAI_API_KEY`) |

#### Task configuration (`src/coder/config/tasks.yaml`) — FR-02.3, FR-02.4, FR-02.5

| Key | Value |
|-----|-------|
| Task key | `coding_task` (only key; `research_task` and `reporting_task` removed) |
| `description` | Draft wording, including `{assignment}` and "sandbox tools". |
| `expected_output` | Draft wording plus the three-section structure approved under Q-05 (2026-12-10): a Markdown document with `## Code` (the full Python source), `## Execution result` (what the program printed, or the failure or timeout message from the run tool), and `## Summary` (what was done). Not yet applied to `tasks.yaml` (T-FR-02-02.5). |
| `agent` | `coder` |
| `output_file` | `output/code-task-output.md`, set in YAML only. `crew.py` must not set its own `output_file` (this removes the scaffold's `report.md`). |

#### Assignment placeholder — FR-02.5

`{assignment}` is the only placeholder in either YAML file, so `kickoff(inputs=...)` needs only the `assignment` key. `topic` and `current_year` are no longer referenced. Supplying the value is FR-07 (T-018, T-019).

#### Dependencies

- `crew.py` still has the scaffold factories, so `Coder()` raises `KeyError: 'coder'` until T-016 adds `@agent def coder` and `@task def coding_task` (TR-FR-02-01). `crewai run` cannot work in the meantime.
- Live model access (T-025) and the sandbox tools named in the wording (FR-05, P-03) are outside FR-02.

#### Technical Validation Strategy

Deferred by the owner until a module is complete. When run:

1. Parse both files with `yaml.safe_load`; confirm one key each (`coder`, `coding_task`) and no scaffold keys.
2. Confirm non-empty `role`, `goal`, `backstory`, `description`, `expected_output`; `llm == "openai/gpt-5.4-mini"`; `agent == "coder"`; `output_file == "output/code-task-output.md"`.
3. Confirm the only placeholder in both files is `{assignment}`.
4. After T-016: `Coder()` instantiates, `crew.py` sets no `llm` or `output_file`, and interpolating a sample assignment leaves no literal `{assignment}`.
5. After the end-to-end run (T-026): `output/code-task-output.md` exists in the `coder` project root with the Code, Execution result, and Summary sections. CrewAI 1.14.1 creates a missing `output/` itself (`create_directory=True` by default), so no extra creation code is needed. Because the path resolves against the current working directory, the crew must be started from the `coder` project root (as `crewai run` does); T-030 makes this explicit.

#### Decisions Requiring Approval

- None. Q-05 (output format) and Q-10 (FR-07 and FR-08 approved as owner FRs) were decided on 2026-12-10.

### 4.3 Task and output

Merged into 4.2 on 2026-10-19.

### 4.4 FR-05: Technical Implementation Plan — sandbox tools

#### Objective

Give the `coder` agent four sandbox tools that let it list, read, and write files in `sandbox/` and run a Python file in an ephemeral Docker container (`requirement.md` §3.3, FR-05.1 to FR-05.7; draft FR 03).

#### Decision record

The options considered before draft FR 03 were O-1 (CrewAI built-in code execution: deprecated since 1.14.0, little control over paths), O-2 (custom restricted tool), and O-3 (external sandbox service: new dependency; E2B/Daytona tools need CrewAI 1.14.3 or later). Draft FR 03 chose **O-2 with Docker execution**: custom tools that run each file in an ephemeral Docker container. The draft example sets the image (`python:3.13-slim`) and the timeout (60 seconds).

#### Technical Requirements

- **TR-FR-05-01: Path confinement.** Every tool resolves the requested name as `(SANDBOX_DIR / name).resolve()` and refuses it unless the result is inside `SANDBOX_DIR.resolve()`. This also blocks escapes through `..`, absolute paths, and symlinks. Refusals are returned to the agent as text, not raised.
- **TR-FR-05-02: Sandbox location independent of the working directory.** `SANDBOX_DIR = Path(__file__).resolve().parents[3] / "sandbox"` (from `src/coder/tools/sandbox_tools.py`, `parents[3]` is the `coder` project root). Each tool calls `SANDBOX_DIR.mkdir(parents=True, exist_ok=True)` first and never deletes or empties the directory. Tests override `SANDBOX_DIR` with a temporary directory.
- **TR-FR-05-03: Ephemeral, isolated execution.** Run with `docker run --rm`, mounting only the sandbox (`-v {SANDBOX_DIR}:/workspace`, `-w /workspace`). Nothing else from the host is mounted.
- **TR-FR-05-04: No shell strings.** `subprocess.run` gets a list of arguments, never `shell=True`.
- **TR-FR-05-05: Time limit and cleanup.** `timeout=60`. Killing the `docker` client on timeout does not stop the container, so each run gets a unique `--name coder-sandbox-<uuid>`. On `TimeoutExpired`, the tool runs `docker rm -f <name>`.
- **TR-FR-05-06: Result and error capture.** Capture stdout, stderr, and `returncode`, and format them as in the table below.
- **TR-FR-05-07: Network and resource limits (Q-06, approved 2026-12-10).** Every run adds `--network none`, `--memory 512m`, `--cpus 1`, `--pids-limit 128`, and `--user {os.getuid()}:{os.getgid()}`. Generated files are never deleted by the tools (Q-02).

#### Tool design (`src/coder/tools/sandbox_tools.py`)

Implemented with CrewAI 1.14.1's `@tool` decorator from `crewai.tools` (verified exported in the project `.venv`). The module exports `sandbox_tools = [list_sandbox_files, read_sandbox_file, write_sandbox_file, run_sandbox_python]`, matching the draft. It replaces the `custom_tool.py` placeholder. Each docstring becomes the tool description the agent sees, so it must say what the tool does and that paths are relative to the sandbox.

| Tool | Arguments | Returns | Requirement |
|------|-----------|---------|-------------|
| `list_sandbox_files` | none | Sorted relative paths of files in `sandbox/` (recursive), or "The sandbox is empty." | FR-05.1 |
| `read_sandbox_file` | `filename: str` | File text (UTF-8), or a refusal for a missing file, a directory, or a path outside the sandbox. | FR-05.2 |
| `write_sandbox_file` | `filename: str`, `content: str` | Confirmation with the relative path and the number of characters written. Creates subfolders inside the sandbox if needed; refuses paths outside it. | FR-05.3 |
| `run_sandbox_python` | `filename: str` (for example, `solution.py`) | See the result format below. Refuses non-`.py`, missing, or out-of-sandbox files before calling Docker. | FR-05.4, FR-05.5 |

Docker command used by `run_sandbox_python` (from the draft example, plus the container name for cleanup and the approved limits, TR-FR-05-07):

```python
subprocess.run(
    [
        "docker", "run", "--rm", "--name", container_name,
        "--network", "none",
        "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{SANDBOX_DIR}:/workspace",
        "-w", "/workspace",
        "python:3.13-slim",
        "python", relative_path,
    ],
    capture_output=True,
    text=True,
    timeout=60,
)

```

#### Result format (FR-05.5)

| Case | Text returned to the agent |
|------|----------------------------|
| Exit code 0 | The stdout text (the draft's "Returns"). Any stderr (for example, warnings) is appended under a `stderr:` label. |
| Non-zero exit code | `Execution failed (exit code N).` followed by stdout and stderr. Exit codes 125 to 127 come from Docker itself (for example, the engine is not running or the image cannot be pulled) and are labelled as a Docker error. Exit code 137 usually means the program was stopped for exceeding the memory limit, and this is stated. |
| Timeout | `Execution timed out after 60 seconds; the container was stopped.` plus any partial output. |
| `docker` not found | `Docker is not installed or not on PATH.` |
| Refused request | Why it was refused (outside the sandbox, missing file, not a `.py` file). |

#### Hardening (approved 2026-12-10: Q-06)

The `docker run` arguments include `--network none`, `--memory 512m`, `--cpus 1`, `--pids-limit 128`, and `--user <host uid>:<host gid>` (so generated files are owned by the operator, not root). The owner's assignment needs no network and little memory. Files in `sandbox/` are kept after each run (Q-02).

#### Agent wiring (FR-05.7)

`crew.py`'s `coder` factory passes `tools=sandbox_tools` and nothing else. No `allow_code_execution` or `code_execution_mode` is used.

#### Dependencies

- Docker CLI and a running engine (Docker 29.8.2 found on 2026-12-08). On macOS, Docker Desktop must share the project path (`/Users` is shared by default).
- Pull `python:3.13-slim` before the first run. Otherwise the first `docker run` downloads the image inside the 60-second limit and may time out.

#### Technical Validation Strategy

1. Unit tests with `SANDBOX_DIR` pointed at a temporary directory: list (empty and non-empty), read, write, path traversal (`../x`, absolute paths, symlinks), creating a missing sandbox, and keeping an existing one's contents.
2. Unit tests for `run_sandbox_python` with `subprocess.run` mocked: success, non-zero exit, Docker exit 125, `TimeoutExpired` (checks that `docker rm -f` is called), and `FileNotFoundError` for `docker`.
3. Docker integration tests, marked and skipped when Docker is unavailable: a script printing a known value, a script that raises, a script that sleeps past a short test timeout, a script that tries to open a host path outside the sandbox, a script that tries to open a network connection, and a script that writes a file (checked to be owned by the current user). Afterwards, `docker ps -a` shows no leftover `coder-sandbox-*` containers.

The executable `.py` file is separate from the Markdown output file (A-04).

### 4.5 Assignment input — FR-07

- Create `input/assignment.txt` (plain text, change request CR-01) in the `coder` project root with the owner's assignment text from draft FR 03 (the Leibniz series for π: the first 1,000,000 terms of 1 - 1/3 + 1/5 - 1/7 + ..., multiplied by 4).
- In `main.py`, locate the file independently of the working directory: `ASSIGNMENT_FILE = Path(__file__).resolve().parents[2] / "input" / "assignment.txt"` (from `src/coder/main.py`, `parents[2]` is the `coder` project root).
- Read it as UTF-8 and strip surrounding whitespace. If the file (or the `input/` folder) is missing, or the file is empty, stop before kickoff with a clear message (`SystemExit` with the path). `main.py` does not create `input/`; the operator owns it.
- Pass the text unchanged. It lands mid-sentence in `agents.yaml` `goal` ("…achieve this assignment: {assignment}") and `tasks.yaml` `description`. CrewAI 1.14.1 `interpolate_only` (`crewai/utilities/string_utils.py`) substitutes the value verbatim and only parses `{placeholders}` in the template, so braces inside the assignment (for example, Python dict or f-string examples) are safe.
- Pass `inputs={"assignment": assignment}` for `run`, `train`, and `test`, using one shared loader function (Q-09, decided 2026-12-10). `run` is the priority; `train` and `test` get only the input change.
- Leave `run_with_trigger` and its `pyproject.toml` script entry unchanged for now (Q-09). It still passes `topic` and `current_year`, so it fails with a missing-input error if called; supporting it needs a later decision on how a trigger payload maps to `assignment`.
- Remove the `topic` and `current_year` inputs and the now-unused `datetime` import.
- Load environment variables in `main.py` with `python-dotenv` (declared in `pyproject.toml`): first `PROJECT_ROOT / ".env"`, then `REPO_ROOT / ".env"` (`parents[4]`, the `agents-dev` root that holds `OPENAI_API_KEY`). `load_dotenv` does not override variables that are already set, so the shell wins, then the project file, then the root file. Added 2026-12-11 at the owner's request.
- `replay` takes a task ID, not inputs, so it needs no input change.

### 4.6 Crew configuration — FR-08

The draft's *Crew* section gives the exact construction (moved here from `requirement.md` §3.5 on 2026-12-10). Build the crew with:

```python
Crew(
    agents=self.agents,
    tasks=self.tasks,
    process=Process.sequential,
    verbose=True,
    memory=True,
    tracing=True,
)
```

- `memory=True` uses CrewAI's default memory (Q-07, decided 2026-12-10). It uses OpenAI embeddings through `OPENAI_API_KEY`, stores data in CrewAI's default local storage (`~/Library/Application Support/coder/memory` on macOS), and is kept between runs. The README documents `crewai reset-memories -a` for clearing it.
- CrewAI 1.14.1's OpenAI embedder reads its model name from `EMBEDDINGS_OPENAI_MODEL_NAME`, then `OPENAI_MODEL_NAME`, then `MODEL`. The `.env` files set `MODEL` to a chat model, which made every memory call fail (OpenAI 403/404) in the first 2026-12-11 runs. The project `.env` therefore sets `EMBEDDINGS_OPENAI_MODEL_NAME=text-embedding-3-small` (owner, 2026-12-11). Because `.env` is not committed, every environment needs this line; setting `embedder` in `crew.py` would make it independent of `.env` (not done).
- `tracing=True` sends traces to CrewAI's default tracing service in the operator's CrewAI account (Q-08, decided 2026-12-10). The account is chosen by the login token that `crewai login` stores per computer user (`~/Library/Application Support/crewai/credentials/` on macOS); nothing in the project configures it. Without a valid token, CrewAI falls back to a 24-hour ephemeral trace or sends nothing.
- CrewAI 1.14.1 decides whether to collect traces when it is first imported. `main.py` therefore loads the `.env` files (which hold `CREWAI_TRACING_ENABLED=true`) **before** importing `coder.crew`; otherwise no trace is sent (found 2026-12-11).
- **FR-08.1 trace name.** `crew.py` sets `name="Coder"`. With memory on, CrewAI 1.14.1 starts the trace from an early memory event whose source has no name ("Unknown Crew"), and ignores the crew's name when the crew-start event arrives. After the trace is finalized, background memory saves start a second batch that is never finalized (a stray "Running" trace). `TraceLinkRecorder.install(crew_name=...)` also wraps `batch_manager.initialize_batch` to replace an unnamed `crew_name` with the crew's name and to skip any new batch after this run's trace is finalized. Verified 2026-12-11 with an instrumented run.
- **FR-08.1 trace link (`src/coder/trace_link.py`).** CrewAI clears the trace ID after finalizing and prints the link in a wrapping panel. `TraceLinkRecorder.install()` wraps the shared `TraceCollectionListener().batch_manager._finalize_backend_batch` to record the ID (or the ephemeral URL) just before finalization; `main.run` prints `https://app.crewai.com/crewai_plus/trace_batches/<id>` (base URL from CrewAI settings) on its own line after kickoff. It depends on CrewAI 1.14.1 internals, so every step fails quietly and the run is never affected. Recheck after any CrewAI upgrade.
- Remove commented-out code and scaffold comments from the edited sections, following `AGENTS.md` ("Never leave commented-out code in crew classes").

### 4.7 Clean up scaffold leftovers

- Remove researcher/reporting factories and `report.md` wiring.
- Replace `custom_tool.py` with `sandbox_tools.py` (§4.4). `tools/__init__.py` is empty and needs no change.
- Update the README so it describes the Coder Crew (P-05).
- Leave `knowledge/user_preference.txt` unchanged (no requirement uses it).
- Avoid unrelated refactoring or formatting-only changes.

## 5. Implementation Phases

| Phase | Objective | Requirements | Technical activities | Dependencies | Deliverables |
|-------|-----------|--------------|----------------------|--------------|--------------|
| P-01 — Baseline and decision gates | Confirm the runtime and get the owner decisions the draft leaves open. | FR-01, FR-02, FR-05, FR-07, FR-08 | Check installed CrewAI and `crewai-tools` versions, PyPI, and changelog (done in T-002); record decisions for the open questions (Q-01, Q-03, Q-04 decided 2026-12-08; Q-02, Q-05 to Q-10 and the CrewAI version decided 2026-12-10). | Owner availability. Project `uv` environment exists (T-002). | Recorded runtime baseline and decisions. |
| P-02 — YAML configuration | Define the coder agent and coding task. | FR-02 | Rewrite `agents.yaml` and `tasks.yaml` (T-FR-02-01, T-FR-02-02); add configuration tests (T-FR-02-03). | T-001 (scaffold). Does not depend on the sandbox choice. | Coder-only YAML files; YAML tests. |
| P-03 — Sandbox capability | Let the agent write and run a Python file safely. | FR-05 | Prepare Docker; implement the four sandbox tools (§4.4); enforce limits; attach them to the `coder` agent; add tests. | Docker engine and `python:3.13-slim` (Q-02 and Q-06 decided 2026-12-10). | `sandbox_tools.py`; tests. |
| P-04 — Crew and entry-point wiring | Connect agent, task, sandbox, input, and crew flags. | FR-02, FR-07, FR-08 | Replace factories; set crew flags; create `input/assignment.txt` and read it in `main.py`; remove scaffold leftovers; add wiring tests. | P-02, P-03 (Q-09 decided 2026-12-10). | Runnable Coder Crew. |
| P-05 — Documentation alignment | Make operator documentation match the Coder Crew. | FR-01, FR-02, FR-05, FR-07, FR-08 | Update README: setup, credentials, assignment input, sandbox prerequisites and safety, output locations. | P-02 to P-04. | Accurate README. |
| P-06 — Validation | Show every acceptance criterion is met. | FR-01, FR-02, FR-05, FR-07, FR-08 | Lint, configuration and unit tests, model access check, one controlled end-to-end run; record evidence. | All previous phases; credentials; sandbox runtime; CrewAI account for tracing (Q-08). | Evidence for AC-01, AC-FR-02-01 to AC-FR-02-06, AC-05, AC-FR-05-01 to AC-FR-05-07, AC-07, AC-08. |

## 6. Technical Dependencies

| Dependency | Purpose | Current state / action |
|------------|---------|------------------------|
| Python `>=3.10,<3.14` | Project runtime and generated code | Declared. Project `.venv` uses Python 3.12.7 (T-002). |
| `uv` | Dependency management and running commands (per `CLAUDE.md`) | Project `.venv` and `uv.lock` created with uv 0.9.26 (T-002). |
| `crewai[tools]==1.14.1` | Agents, tasks, crew, memory, tracing, tools | Pinned. `crewai` 1.14.1 and `crewai-tools` 1.14.1 installed in the project `.venv` (T-002). |
| OpenAI API (`OPENAI_API_KEY`) | `openai/gpt-5.4-mini`; memory embeddings | Set in the repository root `.env`; `main.py` loads it with `python-dotenv` (§4.5), so `--env-file` is no longer needed. Model access verified (T-025). The key is not allowed to create embeddings (403), which blocks memory (T-026). |
| Docker | FR-05.4 execution | Docker 29.8.2 engine running (2026-12-08). Pull `python:3.13-slim` before the first run (T-FR-05-01). |
| Memory storage / embedder | `memory=True` | CrewAI defaults with OpenAI embeddings, kept between runs (Q-07, decided 2026-12-10). |
| CrewAI tracing | `tracing=True` | CrewAI's default tracing service in the operator's CrewAI account (Q-08, decided 2026-12-10). May need `crewai login`. |
| Test framework | Automated tests | `pytest` approved by the owner on 2026-12-10 as a dev dependency (`uv add --dev pytest`). Not installed yet; added with the first test task. |
| `ruff` | Lint and format (per `CLAUDE.md`) | Used in validation. |

## 7. Risks and Considerations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Running model-generated code | Host compromise, data exposure, runaway processes | Run only in an ephemeral Docker container with only `sandbox/` mounted; 60-second timeout; no network and resource limits (TR-FR-05-07). Never run generated code on the host. |
| Container left running after a timeout | Runaway CPU use; containers pile up | Named containers and `docker rm -f` on timeout (TR-FR-05-05); integration test checks no leftovers. |
| Docker not running or image not pulled | Every run fails, or the first run times out while pulling | Pre-pull the image (T-FR-05-01); return a clear Docker error to the agent (FR-05.5); document the prerequisite in the README. |
| Files in `sandbox/` owned by root | Operator cannot edit or delete generated files on Linux hosts | `--user` flag (TR-FR-05-07). |
| Runtime not verified / `crewai-tools` missing | Imports or tools may fail | Resolved by T-002 (2026-10-18): project `.venv` has `crewai` and `crewai-tools` 1.14.1. |
| API key not in project `.env` | `crewai run` fails to authenticate | Resolved 2026-12-11: `main.py` also loads the repository root `.env` (§4.5). |
| YAML and `crew.py` out of sync | `Coder()` raises `KeyError: 'coder'`; crew cannot start until T-016 | Expected interim state after FR-02 YAML work; complete T-016 before any run (TR-FR-02-01). |
| Version drift (1.14.1 vs newer releases) | Current docs may not match the pinned version | Implement against 1.14.1; treat upgrades as a separate decision. |
| Model access | `openai/gpt-5.4-mini` may be unavailable to the account | Validate access in P-06 (T-025). |
| Memory side effects | Needs embeddings; may store assignments and code across runs | Accepted under Q-07 (memory kept between runs); README documents `crewai reset-memories -a`. |
| Tracing data exposure | Prompts and code may be sent to an external service | Accepted under Q-08 (default CrewAI tracing); README states that prompts and code are sent there. |
| Output format ambiguity | Results may not meet unstated expectations | Resolved by Q-05: three fixed sections (T-FR-02-02.5). |
| Agent may skip running the code | FR-05 not met even though configuration is correct | Explicit goal/description wording; AC-05 checks the run log for execution. |

### Recommendations (pending approval; not requirements)

- Re-evaluate the CrewAI version pin after the pinned implementation passes validation.
- Keep credentials in `.env` (not in source control) and validate model access before an end-to-end run (moved here from `requirement.md` R-03 on 2026-12-10).

## 8. Validation Strategy

Validation happens after implementation, in layers: static checks, then unit tests, then Docker integration tests, then one controlled end-to-end run with the owner's assignment from `input/assignment.txt`. That assignment is deterministic: 4 × the sum of the first 1,000,000 terms is about 3.14159165358979 (π − 1×10⁻⁶; the last digits depend on summation order).

| AC | Method | Evidence |
|----|--------|----------|
| AC-01 | Inspect the scaffold: `pyproject.toml` with a CrewAI dependency and `[tool.crewai] type = "crew"`, `src/coder/crew.py` with a `@CrewBase` class, `src/coder/main.py`, `src/coder/config/agents.yaml`, and `src/coder/config/tasks.yaml`; import `coder.crew` in the project environment. | Path checklist; successful import. |
| AC-FR-02-01 | Parse `agents.yaml`; check one key `coder` and the role/goal/backstory content. | Configuration test. |
| AC-FR-02-02 | Check `llm` value is `openai/gpt-5.4-mini`; check `crew.py` sets no other model (TR-FR-02-02); make one controlled model call (T-025). | Configuration test; model call result. |
| AC-FR-02-03 | Parse `tasks.yaml`; check one key `coding_task`, `agent == "coder"`, and that the description contains `{assignment}` and mentions sandbox tools. | Configuration test. |
| AC-FR-02-04 | Check `expected_output` (three sections) and `output_file` in YAML; start a run from the `coder` project root with no `output/` directory and check that `output/` is created there and `output/code-task-output.md` has the Code, Execution result, and Summary sections. | Configuration test; output file. |
| AC-FR-02-05 | Confirm no scaffold keys remain; after T-016, instantiate `Coder()` without errors (TR-FR-02-01). | Configuration test; wiring test. |
| AC-FR-02-06 | Interpolate a sample assignment and check the resolved goal and description contain it with no literal `{assignment}`. | Configuration test; run log. |
| AC-05 | End-to-end run log showing a `.py` file written and run in `sandbox/` in the `coder` project root, with the result returned to the agent. | Run log. |
| AC-FR-05-01 | Unit tests for `list_sandbox_files` (empty and non-empty sandbox; nothing outside listed). | Test results. |
| AC-FR-05-02 | Unit tests for `read_sandbox_file` (existing file, missing file, `../pyproject.toml`, absolute path, symlink escape). | Test results. |
| AC-FR-05-03 | Unit tests for `write_sandbox_file` (content written exactly; outside paths refused and nothing written). | Test results. |
| AC-FR-05-04 | Docker integration tests: known output returned; host file outside the sandbox not visible; network connection fails; created file owned by the current user; no leftover container. | Test results; `docker ps -a`. |
| AC-FR-05-05 | Mocked and integration tests: non-zero exit, timeout (container removed), missing file, Docker unavailable. | Test results. |
| AC-FR-05-06 | Unit tests: missing sandbox created; existing contents kept; no tool deletes files. | Test results. |
| AC-FR-05-07 | Wiring test: `coder` agent tools are exactly the four sandbox tools. | Test results. |
| AC-07 | Check `input/assignment.txt` exists with the owner's text; start with `crewai run` and check interpolation completes without a missing-input error and the resolved goal and description contain the file's text instead of the literal `{assignment}`; check a missing or empty file is rejected before kickoff. | Input tests; run log. |
| AC-FR-08-01 | Unit tests for `TraceLinkRecorder` (account link, ephemeral link, no link, broken internals, naming, no batch after finalize) and `crew.name == "Coder"`; an end-to-end run prints the link as one line, and the trace list shows one "Coder" entry. | `tests/test_trace_link.py`; run log. |
| AC-08 | Check `crew.py` builds the crew with `agents=self.agents`, `tasks=self.tasks`, `process=Process.sequential`, `verbose=True`, `memory=True`, and `tracing=True`; confirm memory and tracing start without errors during the run. | Wiring test; run log; trace evidence. |

Live validation must use non-production credentials and must not relax the approved sandbox limits.
