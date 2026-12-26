"""Laboratorio agent: free model route, strict JSON and safe saving."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import httpx
import pytest

from server import lab_agent
from server.db import Store
from server.lab import build_slices
from server.lab_agent import (
    DEFAULT_LLM_BASE_URL,
    DEFAULT_LLM_MODEL,
    RETRY_JSON_PROMPT,
    SYSTEM_PROMPT,
    LabAgentError,
    LabLLMUnavailable,
    LabRateLimited,
    LabTimeout,
    build_messages,
    chat_completion,
    chat_url,
    llm_config,
    llm_status,
    parse_ideas,
    parse_retry_after,
    run_agent,
)
from server.timeutil import timestamp_for


class _FakeResponse:
    def __init__(self, status_code: int, body: object = None, text: str = "") -> None:
        self.status_code = status_code
        self._body = body
        self.text = text

    def json(self) -> object:
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def _slices() -> dict:
    entry_ts = timestamp_for(date(2026, 1, 6), "10:00")
    trades = [
        {
            "id": f"t{i}",
            "mode": "paper",
            "direction": "long",
            "entry_ts": entry_ts,
            "exit_ts": entry_ts + 600,
            "entry_price": 20_000.0,
            "exit_price": 20_010.0,
            "pnl": 100.0 if i < 15 else -100.0,
            "fees": 1.24,
            "r_multiple": 1.0 if i < 15 else -1.0,
            "risk_amount": 100.0,
            "signal_type": "ORB+SMT+Retest",
            "exit_reason": "take_profit",
            "meta": {"atr": 10.0, "rsi": 60.0, "ema": 100.0, "vwap": 99.0},
        }
        for i in range(25)
    ]
    return build_slices(trades)


def _idea_payload(**overrides: object) -> dict:
    payload = {
        "name": "Retrace 0.33",
        "hypothesis": "If we lower retracement to 0.33 then more trades fill because trend up has n=25.",
        "change_proposed": "Set strategy.or_retracement_pct to 0.33",
        "change": {"strategy": {"or_retracement_pct": 0.33}},
        "motivating_stat": "dimension=trend group=up n=25 mean_r=0.20 pf=1.50 t=1.00",
        "stat_ref": {"dimension": "trend", "group": "up"},
    }
    payload.update(overrides)
    return payload


def test_llm_config_defaults_and_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LAB_LLM_BASE_URL", "LAB_LLM_API_KEY", "LAB_LLM_MODEL", "LAB_LLM_TIMEOUT"):
        monkeypatch.delenv(name, raising=False)
    cfg = llm_config()
    assert cfg["base_url"] == DEFAULT_LLM_BASE_URL
    assert cfg["model"] == DEFAULT_LLM_MODEL
    assert cfg["source"] == "default"
    assert cfg["configured"] is True
    status = llm_status()
    assert status["cost"] == "$0"
    assert status["api_key_set"] is False
    assert "Pollinations" in status["note"]

    monkeypatch.setenv("LAB_LLM_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LAB_LLM_API_KEY", "secret")
    monkeypatch.setenv("LAB_LLM_MODEL", "custom-model")
    monkeypatch.setenv("LAB_LLM_TIMEOUT", "12")
    cfg = llm_config()
    assert cfg["base_url"] == "https://example.test/v1"
    assert cfg["model"] == "custom-model"
    assert cfg["timeout"] == 12.0
    assert cfg["source"] == "env"
    status = llm_status()
    assert status["api_key_set"] is True
    assert status["base_url"] == "https://example.test/v1"

    monkeypatch.setenv("LAB_LLM_BASE_URL", "off")
    assert llm_config()["configured"] is False
    assert llm_status()["base_url"] == ""


def test_parse_retry_after_reads_seconds_and_defaults_to_45() -> None:
    assert parse_retry_after("Retry after 31s, or get unlimited replies") == 31
    assert parse_retry_after("Free limit reached: 1 reply every 45 seconds per network.") == 45
    assert parse_retry_after("Retry after 12 seconds") == 12
    assert parse_retry_after("Retry-After: 7") == 7
    assert parse_retry_after("Free model is busy.") == 45
    assert parse_retry_after("") == 45


def test_chat_url_variants() -> None:
    assert chat_url("https://text.pollinations.ai/openai") == "https://text.pollinations.ai/openai"
    assert chat_url("https://example.test/v1") == "https://example.test/v1/chat/completions"
    assert chat_url("https://example.test/v1/") == "https://example.test/v1/chat/completions"
    assert (
        chat_url("https://example.test/v1/chat/completions")
        == "https://example.test/v1/chat/completions"
    )
    assert chat_url("https://example.test") == "https://example.test/chat/completions"


def test_chat_completion_handles_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {
        "base_url": "https://example.test/openai",
        "api_key": "",
        "model": "m",
        "timeout": 5.0,
        "configured": True,
    }

    def fake_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(200, {"choices": [{"message": {"content": "hello"}}]})

    monkeypatch.setattr(lab_agent.httpx, "post", fake_post)
    assert chat_completion([{"role": "user", "content": "hi"}], cfg) == "hello"

    def timeout_post(*args: object, **kwargs: object) -> _FakeResponse:
        raise httpx.TimeoutException("slow")

    monkeypatch.setattr(lab_agent.httpx, "post", timeout_post)
    with pytest.raises(LabTimeout, match="did not answer in time") as timeout_exc:
        chat_completion([{"role": "user", "content": "hi"}], cfg)
    assert timeout_exc.value.code == "timeout"
    assert timeout_exc.value.retry_after is None

    def limit_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(402, {"error": {"message": "FREE_LIMIT"}})

    monkeypatch.setattr(lab_agent.httpx, "post", limit_post)
    with pytest.raises(LabRateLimited, match="Free model is busy") as exc:
        chat_completion([{"role": "user", "content": "hi"}], cfg)
    assert exc.value.code == "rate_limited"
    assert exc.value.retry_after == 45
    assert "FREE_LIMIT" not in str(exc.value)

    def busy_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(
            429,
            {
                "error": {
                    "message": (
                        "Free limit reached: 1 reply every 45 seconds per network. "
                        "Retry after 31s, or get unlimited replies with a Pollinations API key."
                    )
                }
            },
        )

    monkeypatch.setattr(lab_agent.httpx, "post", busy_post)
    with pytest.raises(LabRateLimited, match="Retry in 31 s") as busy_exc:
        chat_completion([{"role": "user", "content": "hi"}], cfg)
    assert busy_exc.value.retry_after == 31
    assert "Pollinations" not in str(busy_exc.value)

    def server_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(500, {"detail": "boom"})

    monkeypatch.setattr(lab_agent.httpx, "post", server_post)
    with pytest.raises(LabLLMUnavailable, match="HTTP 500"):
        chat_completion([{"role": "user", "content": "hi"}], cfg)

    def bad_json_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(200, ValueError("no json"), text="<html>")

    monkeypatch.setattr(lab_agent.httpx, "post", bad_json_post)
    with pytest.raises(LabLLMUnavailable, match="non-JSON"):
        chat_completion([{"role": "user", "content": "hi"}], cfg)

    def empty_post(*args: object, **kwargs: object) -> _FakeResponse:
        return _FakeResponse(200, {"choices": []})

    monkeypatch.setattr(lab_agent.httpx, "post", empty_post)
    with pytest.raises(LabLLMUnavailable, match="no message content"):
        chat_completion([{"role": "user", "content": "hi"}], cfg)

    disabled = dict(cfg, configured=False)
    with pytest.raises(LabLLMUnavailable, match="No free model route"):
        chat_completion([{"role": "user", "content": "hi"}], disabled)


def test_parse_ideas_strict_json_and_trusted_refs() -> None:
    slices = _slices()
    valid = _idea_payload()
    bad_ref = _idea_payload(name="Bad ref", stat_ref={"dimension": "trend", "group": "down"})
    content = json.dumps({"ideas": [valid, bad_ref]})
    ideas, dropped = parse_ideas(content, slices)
    assert len(ideas) == 1
    assert ideas[0]["name"] == "Retrace 0.33"
    assert ideas[0]["stat_ref"] == {"dimension": "trend", "group": "up"}
    assert dropped == 1

    with pytest.raises(LabAgentError, match="not valid JSON"):
        parse_ideas("not json", slices)
    with pytest.raises(LabAgentError, match="key 'ideas' or a list of ideas"):
        parse_ideas(json.dumps({"note": "no ideas"}), slices)
    with pytest.raises(LabAgentError, match="key 'ideas' or a list of ideas"):
        parse_ideas(json.dumps({"a": [], "b": []}), slices)
    with pytest.raises(LabAgentError, match="must be a list"):
        parse_ideas(json.dumps({"ideas": {}}), slices)
    too_many = json.dumps({"ideas": [_idea_payload(name=f"Idea {i}") for i in range(4)]})
    with pytest.raises(LabAgentError, match="more than 3"):
        parse_ideas(too_many, slices)
    missing_name = json.dumps({"ideas": [_idea_payload(name="")]})
    ideas, dropped = parse_ideas(missing_name, slices)
    assert ideas == []
    assert dropped == 1


def test_parse_ideas_accepts_extra_keys_and_ignores_them() -> None:
    slices = _slices()
    content = json.dumps({"ideas": [_idea_payload()], "extra": 1, "notes": "ignored"})

    ideas, dropped = parse_ideas(content, slices)

    assert len(ideas) == 1
    assert ideas[0]["name"] == "Retrace 0.33"
    assert dropped == 0


def test_parse_ideas_accepts_direct_list() -> None:
    slices = _slices()
    content = json.dumps([_idea_payload()])

    ideas, dropped = parse_ideas(content, slices)
    assert len(ideas) == 1
    assert dropped == 0

    prose = f"Here are the ideas:\n{content}\nDone."
    ideas, dropped = parse_ideas(prose, slices)
    assert len(ideas) == 1
    assert dropped == 0


def test_parse_ideas_accepts_dict_with_single_list() -> None:
    slices = _slices()
    content = json.dumps({"proposals": [_idea_payload()]})

    ideas, dropped = parse_ideas(content, slices)

    assert len(ideas) == 1
    assert dropped == 0


def test_parse_ideas_accepts_markdown_fences() -> None:
    slices = _slices()
    body = json.dumps({"ideas": [_idea_payload()]})
    content = f"```json\n{body}\n```"

    ideas, dropped = parse_ideas(content, slices)

    assert len(ideas) == 1
    assert ideas[0]["name"] == "Retrace 0.33"
    assert dropped == 0


def test_parse_ideas_accepts_text_around_json() -> None:
    slices = _slices()
    body = json.dumps({"ideas": [_idea_payload()]})
    content = f"Here are the ideas:\n{body}\nTell me if you need more."

    ideas, dropped = parse_ideas(content, slices)

    assert len(ideas) == 1
    assert ideas[0]["name"] == "Retrace 0.33"
    assert dropped == 0


def test_parse_ideas_rejects_invalid_json() -> None:
    slices = _slices()
    for content in ("not json", "```json\nnot json\n```", "Here {broken"):
        with pytest.raises(LabAgentError, match="not valid JSON"):
            parse_ideas(content, slices)


def test_build_messages_includes_trusted_slices_and_recent_ideas(tmp_path: Path) -> None:
    slices = _slices()
    recent = [
        {
            "name": "Old idea",
            "status": "rejected",
            "change_json": {"strategy": {"or_retracement_pct": 0.5}},
            "change_proposed": "Set 0.5",
            "motivating_stat": "dimension=trend group=up n=25",
            "result": "failed OOS",
            "hypothesis_id": "H-LAB-1",
        }
    ]
    messages = build_messages(slices, recent, root=tmp_path)
    assert messages[0] == {"role": "system", "content": SYSTEM_PROMPT}
    payload = json.loads(messages[1]["content"])
    assert payload["engine"]["trades"] == 25
    assert payload["engine"]["trusted_slices"]
    assert all(item["group"] != "unknown" for item in payload["engine"]["trusted_slices"])
    assert "or_retracement_pct" in payload["allowed_changes"]["parameters"]["strategy"]
    assert payload["tested_ideas"][0]["name"] == "Old idea"
    assert payload["tested_ideas"][0]["status"] == "rejected"
    assert "current_config" in payload


def test_run_agent_saves_valid_ideas_and_dedupes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        slices = _slices()
        duplicate_change = _idea_payload(
            name="Other name", change={"strategy": {"or_retracement_pct": 0.33}}
        )
        bad_ref = _idea_payload(name="Bad ref", stat_ref={"dimension": "trend", "group": "down"})
        content = json.dumps({"ideas": [_idea_payload(), duplicate_change, bad_ref]})
        result = run_agent(
            store,
            slices,
            chat=lambda messages, cfg: content,
            now=1_800_000_000,
            root=tmp_path,
        )
        assert result["ideas_added"] == 1
        assert result["dropped"] == 2
        assert result["model"] == DEFAULT_LLM_MODEL
        ideas = store.list_lab_ideas()
        assert len(ideas) == 1
        assert ideas[0]["name"] == "Retrace 0.33"
        assert ideas[0]["status"] == "pending"
        assert ideas[0]["source"] == "agent"
        assert ideas[0]["change_json"] == {"strategy": {"or_retracement_pct": 0.33}}
        assert ideas[0]["stat_ref"] == {"dimension": "trend", "group": "up"}
        last_run = store.get_kv("lab.last_run")
        assert last_run["status"] == "ok"
        assert last_run["ideas_added"] == 1
        assert store.get_kv("lab.last_attempt") == last_run

        again = run_agent(
            store,
            slices,
            chat=lambda messages, cfg: content,
            now=1_800_000_100,
            root=tmp_path,
        )
        assert again["ideas_added"] == 0
        assert "No new ideas" in again["message"]
        assert len(store.list_lab_ideas()) == 1
    finally:
        store.close()


def test_run_agent_model_failure_saves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        def fail(messages: object, cfg: object) -> str:
            raise LabLLMUnavailable("Free model is busy or rate limited.")

        with pytest.raises(LabLLMUnavailable, match="busy"):
            run_agent(store, _slices(), chat=fail, now=1_800_000_000, root=tmp_path)
        assert store.list_lab_ideas() == []
        attempt = store.get_kv("lab.last_attempt")
        assert attempt["status"] == "error"
        assert "busy" in attempt["message"]
        assert store.get_kv("lab.last_run") is None
    finally:
        store.close()


def test_run_agent_rate_limit_saves_short_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        def limited(messages: object, cfg: object) -> str:
            raise LabRateLimited(31)

        with pytest.raises(LabRateLimited) as exc:
            run_agent(store, _slices(), chat=limited, now=1_800_000_000, root=tmp_path)
        assert exc.value.retry_after == 31
        attempt = store.get_kv("lab.last_attempt")
        assert attempt["status"] == "error"
        assert attempt["message"] == "Free model is busy. Retry in 31 s."
        assert "Pollinations" not in attempt["message"]
        assert store.get_kv("lab.last_run") is None
    finally:
        store.close()


def test_run_agent_no_data_skips_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        called = False

        def chat(messages: object, cfg: object) -> str:
            nonlocal called
            called = True
            return "{}"

        result = run_agent(store, build_slices([]), chat=chat, now=1_800_000_000, root=tmp_path)
        assert called is False
        assert result["ideas_added"] == 0
        assert "Not enough data" in result["message"]
        assert store.get_kv("lab.last_run")["status"] == "no_data"
        assert store.list_lab_ideas() == []
    finally:
        store.close()


def test_run_agent_invalid_json_saves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        calls: list[list[dict[str, str]]] = []

        def chat(messages: object, cfg: object) -> str:
            calls.append(list(messages))
            return "not json"

        with pytest.raises(LabAgentError, match="not valid JSON"):
            run_agent(store, _slices(), chat=chat, now=1_800_000_000, root=tmp_path)
        assert len(calls) == 2
        assert calls[1][-1] == {"role": "user", "content": RETRY_JSON_PROMPT}
        assert store.list_lab_ideas() == []
        assert store.get_kv("lab.last_attempt")["status"] == "error"
        assert store.get_kv("lab.last_run") is None
    finally:
        store.close()


def test_run_agent_accepts_fenced_json_without_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        calls = 0
        content = f"```json\n{json.dumps({'ideas': [_idea_payload()]})}\n```"

        def chat(messages: object, cfg: object) -> str:
            nonlocal calls
            calls += 1
            return content

        result = run_agent(store, _slices(), chat=chat, now=1_800_000_000, root=tmp_path)
        assert calls == 1
        assert result["ideas_added"] == 1
        assert store.get_kv("lab.last_attempt")["status"] == "ok"
    finally:
        store.close()


def test_run_agent_retries_once_when_json_is_invalid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        calls: list[list[dict[str, str]]] = []
        valid = json.dumps({"ideas": [_idea_payload()]})

        def chat(messages: object, cfg: object) -> str:
            calls.append(list(messages))
            return "not json" if len(calls) == 1 else valid

        result = run_agent(store, _slices(), chat=chat, now=1_800_000_000, root=tmp_path)
        assert len(calls) == 2
        assert calls[1][-2] == {"role": "assistant", "content": "not json"}
        assert calls[1][-1] == {"role": "user", "content": RETRY_JSON_PROMPT}
        assert result["ideas_added"] == 1
        assert store.get_kv("lab.last_attempt")["status"] == "ok"
    finally:
        store.close()


def test_run_agent_retries_once_on_weird_shape(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        calls: list[list[dict[str, str]]] = []
        weird = json.dumps({"a": [], "b": []})
        valid = json.dumps({"ideas": [_idea_payload()]})

        def chat(messages: object, cfg: object) -> str:
            calls.append(list(messages))
            return weird if len(calls) == 1 else valid

        result = run_agent(store, _slices(), chat=chat, now=1_800_000_000, root=tmp_path)
        assert len(calls) == 2
        assert calls[1][-2] == {"role": "assistant", "content": weird}
        assert calls[1][-1] == {"role": "user", "content": RETRY_JSON_PROMPT}
        assert result["ideas_added"] == 1
        assert store.get_kv("lab.last_attempt")["status"] == "ok"
    finally:
        store.close()


def test_run_agent_weird_shape_retry_failure_saves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LAB_LLM_BASE_URL", raising=False)
    store = Store(tmp_path / "lab.db")
    try:
        calls = 0

        def chat(messages: object, cfg: object) -> str:
            nonlocal calls
            calls += 1
            return json.dumps({"note": "no ideas"})

        with pytest.raises(LabAgentError, match="key 'ideas' or a list of ideas"):
            run_agent(store, _slices(), chat=chat, now=1_800_000_000, root=tmp_path)
        assert calls == 2
        assert store.list_lab_ideas() == []
        attempt = store.get_kv("lab.last_attempt")
        assert attempt["status"] == "error"
        assert "key 'ideas' or a list of ideas" in attempt["message"]
        assert store.get_kv("lab.last_run") is None
    finally:
        store.close()


def test_chat_completion_sends_json_mode_on_default_route(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payloads: list[dict[str, object]] = []

    def fake_post(url: str, **kwargs: object) -> _FakeResponse:
        payload = kwargs.get("json")
        assert isinstance(payload, dict)
        payloads.append(payload)
        return _FakeResponse(200, {"choices": [{"message": {"content": "{}"}}]})

    monkeypatch.setattr(lab_agent.httpx, "post", fake_post)
    default_cfg = {
        "base_url": "https://text.pollinations.ai/openai",
        "api_key": "",
        "model": "openai-fast",
        "timeout": 5.0,
        "source": "default",
        "configured": True,
    }
    chat_completion([{"role": "user", "content": "hi"}], default_cfg)
    assert payloads[0]["response_format"] == {"type": "json_object"}

    env_cfg = dict(default_cfg, base_url="https://example.test/v1", source="env")
    chat_completion([{"role": "user", "content": "hi"}], env_cfg)
    assert "response_format" not in payloads[1]


def test_run_agent_disabled_route(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAB_LLM_BASE_URL", "off")
    store = Store(tmp_path / "lab.db")
    try:
        with pytest.raises(LabLLMUnavailable, match="No free model route"):
            run_agent(store, _slices(), chat=lambda messages, cfg: "{}", root=tmp_path)
        assert store.list_lab_ideas() == []
        assert store.get_kv("lab.last_attempt")["status"] == "error"
    finally:
        store.close()
