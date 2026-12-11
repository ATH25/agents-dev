"""Trace naming and a clickable trace link for a run (FR-08.1).

Works around three CrewAI 1.14.1 tracing behaviours:

1. With memory on, a memory event can start the trace before the crew does,
   so the trace is named "Unknown Crew". We give it the crew's name instead.
2. Memory keeps saving after the trace is finalized, which opens a second,
   empty trace that is never closed (a stray "Running" row). We skip it.
3. CrewAI prints the trace link in a panel that wraps long URLs, then clears
   the trace ID. We record the link so ``main.run`` can print it on one line.

This relies on CrewAI internals (pinned version), so every step fails quietly:
if anything changes, the run is unaffected and only these extras are lost.
"""

from typing import Any

TRACE_PATH = "/crewai_plus/trace_batches/"
UNNAMED = (None, "", "Unknown Crew")


class TraceLinkRecorder:
    """Names the current run's trace and remembers its link."""

    def __init__(self) -> None:
        self.url: str | None = None
        self.finished = False

    def install(self, crew_name: str | None = None) -> None:
        try:
            from crewai.events.listeners.tracing.trace_listener import (
                TraceCollectionListener,
            )

            manager = TraceCollectionListener().batch_manager
            original_initialize = manager.initialize_batch
            original_finalize = manager._finalize_backend_batch
        except Exception:  # noqa: BLE001 - CrewAI internals may change; skip extras
            return

        def initialize_named(
            user_context: Any, execution_metadata: Any, *args: Any, **kwargs: Any
        ) -> Any:
            if self.finished:
                return None
            if (
                crew_name
                and isinstance(execution_metadata, dict)
                and execution_metadata.get("crew_name") in UNNAMED
            ):
                execution_metadata = {**execution_metadata, "crew_name": crew_name}
            return original_initialize(
                user_context, execution_metadata, *args, **kwargs
            )

        def finalize_and_record(*args: Any, **kwargs: Any) -> Any:
            batch_id = manager.trace_batch_id
            ephemeral = manager.is_current_batch_ephemeral
            result = original_finalize(*args, **kwargs)
            if ephemeral:
                self.url = manager.ephemeral_trace_url
            elif batch_id:
                self.url = f"{_base_url()}{TRACE_PATH}{batch_id}"
            self.finished = True
            return result

        manager.initialize_batch = initialize_named
        manager._finalize_backend_batch = finalize_and_record

    def print_link(self) -> None:
        if self.url:
            print(f"\nCrewAI trace for this run:\n{self.url}\n", flush=True)


def _base_url() -> str:
    try:
        from crewai.cli.config import Settings
        from crewai.cli.constants import DEFAULT_CREWAI_ENTERPRISE_URL

        base = Settings().enterprise_base_url or DEFAULT_CREWAI_ENTERPRISE_URL
    except Exception:  # noqa: BLE001 - fall back to the public default
        base = "https://app.crewai.com"
    return str(base).rstrip("/")
