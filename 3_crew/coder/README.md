# Coder Crew

A single-agent [CrewAI](https://crewai.com) crew that solves a Python coding
assignment. The **coder** agent (`openai/gpt-5.4-mini`) writes a Python file in
a sandbox folder, runs it inside an isolated Docker container to check the
output, and saves the code, the execution result, and a summary to
`output/code-task-output.md`.

## Requirements and project documents

This project is built from formal requirements. Start with
[`requirement.md`](requirement.md): it is the source of truth for what the crew
must do and how each requirement is accepted.

| Document | What it contains |
|----------|------------------|
| [`requirement.md`](requirement.md) | Functional requirements and acceptance criteria (see the list below). |
| [`plan.md`](plan.md) | Technical design: how each requirement is implemented. |
| [`tasks.md`](tasks.md) | Implementation checklist with verification evidence. |
| [`REQUIREMENTS_DRIVEN_DEVELOPMENT_WORKFLOW.md`](REQUIREMENTS_DRIVEN_DEVELOPMENT_WORKFLOW.md) | The workflow used to manage requirements, plans, and tasks. |

Functional requirements in `requirement.md`:

| ID | Requirement |
|----|-------------|
| FR-01 | Built with CrewAI from the `crewai create crew coder` scaffold. |
| FR-02 | One `coder` agent and one `coding_task`, defined in `agents.yaml` and `tasks.yaml`. |
| FR-05 | Sandbox tools: list, read, write, and run Python safely in Docker. |
| FR-07 | The assignment is read from `input/assignment.txt`. |
| FR-08 | Sequential crew with verbose output, memory, and tracing; FR-08.1 adds the trace link and the trace name "Coder". |

FR-03, FR-04, and FR-06 are retired IDs (superseded by FR-02.2 to FR-02.4).

## Prerequisites

- Python `>=3.10,<3.14` and [uv](https://docs.astral.sh/uv/).
- An OpenAI API key with access to `gpt-5.4-mini` and to embedding models
  (used by memory).
- Docker installed and running.
- A CrewAI account (free sign-up at [app.crewai.com](https://app.crewai.com))
  if you want to see run traces in the CrewAI web app.

## How this project was created (the scaffold)

You do not need to do this to run this repository; it is here so you can
reproduce the starting point.

1. Install the CrewAI command-line tool (this project is pinned to 1.14.1):

   ```bash
   uv tool install crewai==1.14.1
   ```

2. Create the crew project. CrewAI asks for an LLM provider, a model, and an
   API key, and writes them to the new project's `.env`:

   ```bash
   crewai create crew coder
   cd coder
   ```

3. The scaffold is a two-agent research example. This project replaced it as
   described in `requirement.md` and `plan.md`:
   - `src/coder/config/agents.yaml` and `tasks.yaml`: the `coder` agent and
     `coding_task` (FR-02).
   - `src/coder/tools/sandbox_tools.py`: the four sandbox tools (FR-05).
   - `src/coder/crew.py`: the crew, its tools, and its settings (FR-02, FR-05,
     FR-08).
   - `src/coder/main.py`: loading `.env` files and `input/assignment.txt`
     (FR-07).
   - `src/coder/trace_link.py`: the trace name and link (FR-08.1).

## Setup

All commands run from this folder (`3_crew/coder`).

1. Install the dependencies (creates `.venv`, including the `crewai` command):

   ```bash
   uv sync
   ```

   If `crewai` is not found later, either activate the environment
   (`source .venv/bin/activate`) or prefix commands with `uv run`, for example
   `uv run crewai run`.

2. Create the `.env` file in this folder. Never commit `.env` files; they are
   listed in `.gitignore`. Replace the placeholders with your own values:

   ```bash
   # Required: your OpenAI API key (can be here or in the repository root .env)
   OPENAI_API_KEY=<your-openai-api-key>

   # Default chat model for CrewAI (the agent's model is set in agents.yaml)
   MODEL=openai/gpt-5.4-mini

   # Required for memory: without it, CrewAI uses MODEL (a chat model) for
   # embeddings and every memory call fails
   EMBEDDINGS_OPENAI_MODEL_NAME=text-embedding-3-small

   # Turns on trace collection
   CREWAI_TRACING_ENABLED=true
   ```

   `main.py` loads this project's `.env` and then the repository root `.env`
   (`agents-dev/.env`). Variables already set in your shell win, then this
   project's `.env`, then the root `.env`. Use the root `.env.example` as a
   template for the keys the repository uses.

3. Pull the Docker image once, so the first run does not spend its 60-second
   time limit downloading it:

   ```bash
   docker pull python:3.13-slim
   ```

4. Sign in to CrewAI from the terminal so your runs' traces are saved to your
   account (see [Seeing logs and traces](#seeing-logs-and-traces)):

   ```bash
   crewai login
   ```

## Providing the assignment

Write the assignment as plain text in `input/assignment.txt`. The text is
inserted as-is into the agent's goal and the task's instructions, so do not use
Markdown formatting. The crew will not start if the file is missing or empty.

The included assignment asks for 4 × the sum of the first 1,000,000 terms of
1 - 1/3 + 1/5 - 1/7 + ..., which is about 3.14159165358979.

## Running

Run from this folder (the `coder` project root), because the output path is
resolved against the current folder:

```bash
crewai run
```

Other ways to start the crew:

| Command | Purpose |
|---------|---------|
| `crewai train -n <iterations> -f <file>.json` | Train the crew with your feedback; reads `input/assignment.txt`. |
| `crewai test -n <iterations> -m <eval_model>` | Run the crew several times and score each run with another model; reads `input/assignment.txt`. |
| `crewai replay -t <task_id>` | Replay a task from an earlier run. |
| `run_with_trigger` | Not supported yet: it does not supply an assignment. |

## Seeing logs and traces

There are three places to see what a run did.

### 1. The terminal

The crew runs with verbose output, so the terminal shows each step: the task,
every tool call (`write_sandbox_file`, `run_sandbox_python`, ...) with its
result, memory activity, and the final output. No account is needed. To keep a
copy of the log:

```bash
crewai run 2>&1 | tee run.log
```

### 2. Files on your computer

| Where | What |
|-------|------|
| `output/code-task-output.md` | The final result (Code, Execution result, Summary). |
| `sandbox/` | The Python files the agent wrote. |
| `crewai log-tasks-outputs` | Lists the latest task outputs (use the task ID with `crewai replay`). |
| `crewai memory` | Browse what the crew stored in memory. |

### 3. Traces in your CrewAI account

A trace is a timeline of the run in the CrewAI web app: every LLM call, tool
call, prompt, and output, with timings.

**You must sign in from the terminal to see your runs there:**

```bash
crewai login
```

- `crewai login` shows a code and opens a browser page; approve it there.
  Signing in on the website alone is not enough, because the terminal needs its
  own sign-in.
- Nothing in the project links runs to your account. CrewAI stores the sign-in
  on your computer (on macOS, in `~/Library/Application Support/crewai/`), so
  every CrewAI project you run on this computer reports to that account.
- The sign-in expires. If new runs stop appearing, run `crewai login` again.
- `crewai traces status` shows whether trace collection is on.
- If your account has several organizations, `crewai org list` and
  `crewai org switch` choose which one receives traces.

When a trace is sent, the run ends with a clickable link to it:

```
CrewAI trace for this run:
https://app.crewai.com/crewai_plus/trace_batches/<id>
```

You can also open [app.crewai.com](https://app.crewai.com) and go to
**Traces**. Each run is listed once, named **Coder**, with its `assignment`
parameter.

Without a valid sign-in, CrewAI may print a temporary trace link that expires
after 24 hours, or no link at all. Traces include your prompts and the
generated code.

## Where files go

| Path | Contents |
|------|----------|
| `input/assignment.txt` | The assignment (you write it). |
| `sandbox/` | Files the agent writes, such as `solution.py`. Created if missing; files are kept after each run. |
| `output/code-task-output.md` | The result, with **Code**, **Execution result**, and **Summary** sections. `output/` is created if missing. |

## The sandbox

The agent has exactly four tools:

| Tool | What it does |
|------|--------------|
| `list_sandbox_files` | Lists the files in `sandbox/`. |
| `read_sandbox_file` | Reads a file from `sandbox/`. |
| `write_sandbox_file` | Writes a file into `sandbox/`. |
| `run_sandbox_python` | Runs a `.py` file from `sandbox/` in a temporary Docker container. |

Safety rules:

- Every file name is checked to be inside `sandbox/`. Names that lead outside
  it (`..`, absolute paths, symlinks) are refused.
- Generated code never runs on your computer directly. Each run uses a new
  `python:3.13-slim` container that is removed afterwards. Only `sandbox/` is
  mounted (as the working folder `/workspace`).
- The container has no network access and is limited to 512 MB of memory,
  1 CPU, and 128 processes. It runs as your user, so files it creates belong
  to you.
- A run is stopped after 60 seconds.

What the agent gets back from `run_sandbox_python`:

| Situation | Result |
|-----------|--------|
| Success | What the program printed (plus any warnings under `stderr:`). |
| The program fails | `Execution failed (exit code N).` with the program's output and error messages. Exit code 137 means the memory limit was probably exceeded. |
| Longer than 60 seconds | `Execution timed out after 60 seconds; the container was stopped.` |
| Docker not running or image missing | `Execution failed (exit code 125).` labelled as a Docker error, with Docker's message. |
| Docker not installed | `Docker is not installed or not on PATH, ...` |
| Bad file name | `Refused: ...` with the reason. |

None of these stop the crew; the agent sees the message and can react. If the
code fails, the output file's **Execution result** section describes the
failure.

## Memory

Memory uses CrewAI's default memory with OpenAI embeddings and is kept between
runs. Clear it with:

```bash
crewai reset-memories -a
```

If you change the embedding model, clear memory first; stored memories depend
on the model.

## Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| `Memory Save Failed` with error 403 or 404 mentioning a chat model | `EMBEDDINGS_OPENAI_MODEL_NAME` is missing from `.env`, so CrewAI uses `MODEL` for embeddings. Add the line from [Setup](#setup). |
| No trace link at the end, and no new run on the Traces page | Not signed in, or the sign-in expired. Run `crewai login`, and check `crewai traces status`. |
| `Execution failed (exit code 125)` from the sandbox | Docker is not running or the image is missing. Start Docker and run `docker pull python:3.13-slim`. |
| `Assignment file not found` or `Assignment file is empty` | Create `input/assignment.txt` with the assignment text. |
| `crewai: command not found` | Run `uv sync`, then use `uv run crewai ...` or activate `.venv`. |

## Development

```bash
uv run pytest                  # all tests; Docker tests are skipped if Docker is unavailable
uv run pytest -m "not docker"  # skip the Docker integration tests
ruff check . && ruff format .
```
