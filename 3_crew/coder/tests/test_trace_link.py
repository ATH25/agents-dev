"""Tests for the trace link printed at the end of a run. No network calls."""

from types import SimpleNamespace

import pytest

from coder import trace_link


class FakeManager:
    def __init__(self, batch_id, ephemeral=False, ephemeral_url=None):
        self.trace_batch_id = batch_id
        self.is_current_batch_ephemeral = ephemeral
        self.ephemeral_trace_url = None
        self._ephemeral_url = ephemeral_url
        self.finalized = False
        self.initialized_with = []

    def initialize_batch(self, user_context, execution_metadata, use_ephemeral=False):
        self.initialized_with.append(execution_metadata)
        return "batch"

    def _finalize_backend_batch(self, events_count=0):
        # CrewAI sets the ephemeral URL while finalizing, then clears the ID.
        self.finalized = True
        self.ephemeral_trace_url = self._ephemeral_url


@pytest.fixture
def install(monkeypatch):
    def _install(manager):
        import crewai.events.listeners.tracing.trace_listener as tl

        monkeypatch.setattr(
            tl,
            "TraceCollectionListener",
            lambda: SimpleNamespace(batch_manager=manager),
        )
        monkeypatch.setattr(trace_link, "_base_url", lambda: "https://app.crewai.com")
        recorder = trace_link.TraceLinkRecorder()
        recorder.install(crew_name="Coder")
        return recorder

    return _install


def test_account_trace_link(install, capsys):
    manager = FakeManager("abc-123")
    recorder = install(manager)
    manager._finalize_backend_batch(5)
    manager.trace_batch_id = None

    assert manager.finalized
    assert recorder.url == "https://app.crewai.com/crewai_plus/trace_batches/abc-123"
    recorder.print_link()
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-1] == recorder.url


def test_ephemeral_trace_link(install):
    url = "https://app.crewai.com/crewai_plus/ephemeral_trace_batches/x?access_code=C"
    manager = FakeManager("x", ephemeral=True, ephemeral_url=url)
    recorder = install(manager)
    manager._finalize_backend_batch()
    assert recorder.url == url


def test_no_trace_prints_nothing(capsys):
    recorder = trace_link.TraceLinkRecorder()
    recorder.print_link()
    assert capsys.readouterr().out == ""


def test_install_fails_quietly(monkeypatch):
    import crewai.events.listeners.tracing.trace_listener as tl

    def broken():
        raise RuntimeError("internals changed")

    monkeypatch.setattr(tl, "TraceCollectionListener", broken)
    recorder = trace_link.TraceLinkRecorder()
    recorder.install()
    assert recorder.url is None


def test_unnamed_trace_gets_the_crew_name(install):
    manager = FakeManager("abc")
    install(manager)
    manager.initialize_batch({}, {"crew_name": "Unknown Crew", "crewai_version": "1"})
    assert manager.initialized_with[-1] == {"crew_name": "Coder", "crewai_version": "1"}


def test_named_trace_keeps_its_name(install):
    manager = FakeManager("abc")
    install(manager)
    manager.initialize_batch({}, {"crew_name": "Other"})
    assert manager.initialized_with[-1] == {"crew_name": "Other"}


def test_no_new_trace_after_finalize(install):
    manager = FakeManager("abc")
    recorder = install(manager)
    manager.initialize_batch({}, {"crew_name": "Unknown Crew"})
    manager._finalize_backend_batch()
    assert recorder.finished
    assert manager.initialize_batch({}, {"crew_name": "Unknown Crew"}) is None
    assert len(manager.initialized_with) == 1
