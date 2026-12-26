"""Background lab runs: one job at a time per process.

POST /api/lab/run starts the agent in a worker thread and returns at once.
GET /api/lab/run/status returns the current or last job. The payload keeps
the LabRunResponse fields and adds status, job_id, code and retry_after.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable, Mapping
from typing import Any

from . import lab_agent


class LabJobRunner:
    """Run one lab agent job at a time in a background thread."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._job: dict[str, Any] | None = None
        self._thread: threading.Thread | None = None

    def snapshot(self) -> dict[str, Any] | None:
        with self._lock:
            return dict(self._job) if self._job is not None else None

    def start(self, store: Any, work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            if self._job is not None and self._job.get("status") == "running":
                return dict(self._job)
            job_id = f"lab-{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
            self._job = _running_payload(job_id, store)
            thread = threading.Thread(
                target=self._work,
                args=(job_id, store, work),
                name="yedbot-lab-run",
                daemon=True,
            )
            self._thread = thread
            thread.start()
            return dict(self._job)

    def wait(self, timeout: float | None = None) -> dict[str, Any] | None:
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        return self.snapshot()

    def reset(self) -> None:
        with self._lock:
            self._job = None
            self._thread = None

    def _work(self, job_id: str, store: Any, work: Callable[[], dict[str, Any]]) -> None:
        try:
            payload = _done_payload(job_id, store, work())
        except lab_agent.LabAgentError as exc:
            payload = _error_payload(job_id, store, exc)
        except Exception as exc:
            payload = _error_payload(job_id, store, lab_agent.LabAgentError(f"Lab run failed: {exc}"))
        with self._lock:
            if self._job is not None and self._job.get("job_id") == job_id:
                self._job = payload


def _running_payload(job_id: str, store: Any) -> dict[str, Any]:
    llm = lab_agent.llm_status()
    return {
        "ok": True,
        "status": "running",
        "job_id": job_id,
        "message": "Lab run started.",
        "ideas_added": 0,
        "ideas": [],
        "dropped": 0,
        "model": str(llm["model"]),
        "last_run": store.get_kv("lab.last_run"),
        "last_attempt": store.get_kv("lab.last_attempt"),
        "llm": llm,
        "code": None,
        "retry_after": None,
    }


def _done_payload(job_id: str, store: Any, result: Mapping[str, Any]) -> dict[str, Any]:
    llm = lab_agent.llm_status()
    return {
        "ok": True,
        "status": "done",
        "job_id": job_id,
        "message": str(result.get("message") or ""),
        "ideas_added": int(result.get("ideas_added") or 0),
        "ideas": list(result.get("ideas") or []),
        "dropped": int(result.get("dropped") or 0),
        "model": str(result.get("model") or llm["model"]),
        "last_run": store.get_kv("lab.last_run"),
        "last_attempt": store.get_kv("lab.last_attempt"),
        "llm": llm,
        "code": None,
        "retry_after": None,
    }


def _error_payload(job_id: str, store: Any, exc: lab_agent.LabAgentError) -> dict[str, Any]:
    llm = lab_agent.llm_status()
    code = str(getattr(exc, "code", "") or "unavailable")
    retry_after = getattr(exc, "retry_after", None)
    return {
        "ok": False,
        "status": "error",
        "job_id": job_id,
        "message": str(exc),
        "ideas_added": 0,
        "ideas": [],
        "dropped": 0,
        "model": str(llm["model"]),
        "last_run": store.get_kv("lab.last_run"),
        "last_attempt": store.get_kv("lab.last_attempt"),
        "llm": llm,
        "code": code,
        "retry_after": int(retry_after) if code == "rate_limited" and retry_after is not None else None,
    }


_RUNNER = LabJobRunner()


def get_runner() -> LabJobRunner:
    return _RUNNER


def reset_runner() -> LabJobRunner:
    global _RUNNER
    _RUNNER = LabJobRunner()
    return _RUNNER
