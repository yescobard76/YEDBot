"""Laboratorio agent: fixed prompt, strict JSON output and free model route.

The agent reads only the slices summary and the last 30 ideas. It never
calculates numbers, never touches code, config, risk or execution, and never
opens the holdout. If the model fails, no idea is saved.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import httpx

from .lab import (
    ALLOWED_PARAMETER_PATCHES,
    MIN_SLICE_N,
    TREND_FILTERS,
    change_key,
    current_config,
    insufficient_groups,
    trusted_slices,
)
from .timeutil import et_date_str

DEFAULT_LLM_BASE_URL = "https://text.pollinations.ai/openai"
DEFAULT_LLM_MODEL = "openai-fast"
DEFAULT_LLM_TIMEOUT = 45.0
DEFAULT_RETRY_AFTER = 45
MAX_IDEAS = 3
MAX_TESTED_IDEAS = 30
INVALID_JSON_MESSAGE = "Model output is not valid JSON."
SHAPE_ERROR_MESSAGE = "Model output must be a JSON object with the key 'ideas' or a list of ideas."
RETRY_JSON_PROMPT = 'Return ONLY a JSON object like {"ideas": [...]} with no other keys and no prose.'
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_RETRY_AFTER_RE = re.compile(r"retry[- ]after[:\s]+(\d+)", re.IGNORECASE)
_SECONDS_RE = re.compile(r"(\d+)\s*(?:seconds?|secs?|s)\b", re.IGNORECASE)

SYSTEM_PROMPT = """You are the YEDBot research assistant. You read only the stats summary and the list of ideas already tested. You do not calculate numbers, do not write code, do not change config, risk or execution, and you never open the holdout or the forward gate.

Rules:
- Return one JSON object with only the key "ideas" and nothing else. No markdown, no prose, no extra keys.
- Return at most 3 ideas. If the data does not support an idea, return {"ideas": []}.
- Each idea must cite one trusted slice group from the summary with n >= 20. Put its dimension and key in stat_ref and quote its numbers in motivating_stat.
- Do not repeat an idea or a change that already appears in the tested ideas list, especially rejected ones.
- Propose one small change per idea from the allowed changes list. Do not combine many changes.
- Do not promise profit. Write a falsifiable hypothesis: if we change X, then Y metric should improve because of the cited stat.
- Use simple English.

Output schema:
{"ideas":[{"name":"short name","hypothesis":"if we ... then ... because ...","change_proposed":"human readable change","change":{"strategy":{"or_retracement_pct":0.33}},"motivating_stat":"dimension=weekday group=tue n=24 mean_r=-0.12 pf=0.71 t=-1.8","stat_ref":{"dimension":"weekday","group":"tue"}}]}"""


class LabAgentError(RuntimeError):
    """The agent could not produce valid ideas; nothing is saved."""

    code = "unavailable"
    retry_after: int | None = None


class LabInvalidJSON(LabAgentError):
    """The model reply has no parseable JSON object."""


class LabLLMUnavailable(LabAgentError):
    """No free model route answered."""


class LabRateLimited(LabLLMUnavailable):
    """The free model route is rate limited or out of quota."""

    code = "rate_limited"

    def __init__(self, retry_after: int = DEFAULT_RETRY_AFTER) -> None:
        self.retry_after = max(1, int(retry_after))
        super().__init__(f"Free model is busy. Retry in {self.retry_after} s.")


class LabTimeout(LabLLMUnavailable):
    """The free model route did not answer in time."""

    code = "timeout"

    def __init__(self) -> None:
        super().__init__("The free model did not answer in time.")


def parse_retry_after(text: str) -> int:
    """Read the wait in seconds from a rate-limit message; default 45."""
    for pattern in (_RETRY_AFTER_RE, _SECONDS_RE):
        match = pattern.search(text or "")
        if match:
            return max(1, int(match.group(1)))
    return DEFAULT_RETRY_AFTER


def llm_config() -> dict[str, Any]:
    raw_base = os.environ.get("LAB_LLM_BASE_URL", "").strip()
    base = raw_base or DEFAULT_LLM_BASE_URL
    key = os.environ.get("LAB_LLM_API_KEY", "").strip()
    model = os.environ.get("LAB_LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL
    raw_timeout = os.environ.get("LAB_LLM_TIMEOUT", "").strip()
    try:
        timeout = float(raw_timeout) if raw_timeout else DEFAULT_LLM_TIMEOUT
    except ValueError:
        timeout = DEFAULT_LLM_TIMEOUT
    if timeout <= 0:
        timeout = DEFAULT_LLM_TIMEOUT
    disabled = base.lower() in {"off", "none", "disabled"}
    return {
        "base_url": base,
        "api_key": key,
        "model": model,
        "timeout": timeout,
        "source": "env" if raw_base else "default",
        "configured": not disabled,
    }


def chat_url(base: str) -> str:
    clean = base.strip().rstrip("/")
    if clean.endswith("/chat/completions"):
        return clean
    if clean.endswith("/v1"):
        return clean + "/chat/completions"
    if clean.endswith("/openai"):
        return clean
    return clean + "/chat/completions"


def llm_status() -> dict[str, Any]:
    cfg = llm_config()
    note = (
        "Free route: Pollinations anonymous, 1 reply per 45 s per network. "
        "Override with LAB_LLM_BASE_URL, LAB_LLM_API_KEY and LAB_LLM_MODEL."
        if cfg["source"] == "default"
        else "Configured by environment. YEDBot never uses paid keys by default."
    )
    return {
        "configured": bool(cfg["configured"]),
        "source": str(cfg["source"]),
        "base_url": str(cfg["base_url"]) if cfg["configured"] else "",
        "model": str(cfg["model"]),
        "api_key_set": bool(cfg["api_key"]),
        "cost": "$0",
        "note": note,
    }


def _error_detail(response: Any) -> str:
    try:
        body = response.json()
    except ValueError:
        text = str(getattr(response, "text", "") or "").strip()
        return text[:200]
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message.strip():
                return message.strip()[:240]
        detail = body.get("detail")
        if isinstance(detail, str) and detail.strip():
            return detail.strip()[:240]
    return ""


def _retry_after(response: Any) -> int:
    headers = getattr(response, "headers", None)
    if headers is not None:
        raw = str(headers.get("retry-after", "") or "").strip()
        if raw.isdigit():
            return max(1, int(raw))
    return parse_retry_after(_error_detail(response))


def chat_completion(
    messages: Sequence[Mapping[str, str]],
    config: Mapping[str, Any] | None = None,
) -> str:
    cfg = dict(config or llm_config())
    if not cfg.get("configured"):
        raise LabLLMUnavailable(
            "No free model route is configured. Set LAB_LLM_BASE_URL or leave the default free route."
        )
    url = chat_url(str(cfg["base_url"]))
    headers = {"Content-Type": "application/json"}
    key = str(cfg.get("api_key") or "")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload: dict[str, Any] = {
        "model": str(cfg["model"]),
        "messages": [dict(message) for message in messages],
        "temperature": 0.2,
    }
    if cfg.get("source") == "default":
        payload["response_format"] = {"type": "json_object"}
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=float(cfg["timeout"]))
    except httpx.TimeoutException as exc:
        raise LabTimeout() from exc
    except httpx.HTTPError as exc:
        raise LabLLMUnavailable(f"Could not reach the model endpoint: {exc}") from exc
    if response.status_code in (402, 429):
        raise LabRateLimited(_retry_after(response))
    if response.status_code >= 400:
        raise LabLLMUnavailable(
            f"Model endpoint returned HTTP {response.status_code}: {_error_detail(response)}"
        )
    try:
        body = response.json()
    except ValueError as exc:
        raise LabLLMUnavailable("Model endpoint returned a non-JSON response.") from exc
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LabLLMUnavailable("Model response has no message content.") from exc
    if not isinstance(content, str) or not content.strip():
        raise LabLLMUnavailable("Model returned an empty message.")
    return content


def _clean_text(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().split())[:limit]


def _load_json_payload(content: str) -> Any:
    """Load JSON from model text, tolerating code fences and surrounding prose."""
    text = content.strip()
    candidates: list[str] = [match.group(1).strip() for match in _FENCE_RE.finditer(text)]
    candidates.append(text)
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    decoder = json.JSONDecoder()
    for candidate in candidates:
        index = 0
        while index < len(candidate):
            if candidate[index] not in "{[":
                index += 1
                continue
            try:
                payload, _ = decoder.raw_decode(candidate, index)
            except json.JSONDecodeError:
                index += 1
                continue
            if isinstance(payload, (dict, list)):
                return payload
            index += 1
    raise LabInvalidJSON(INVALID_JSON_MESSAGE)


def _raw_ideas(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if "ideas" in payload:
            raw = payload["ideas"]
            if not isinstance(raw, list):
                raise LabAgentError("'ideas' must be a list.")
            return raw
        lists = [value for value in payload.values() if isinstance(value, list)]
        if len(lists) == 1:
            return lists[0]
    raise LabAgentError(SHAPE_ERROR_MESSAGE)


def parse_ideas(
    content: str,
    slices: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], int]:
    """Parse JSON (tolerating fences and prose) and keep only ideas that cite a trusted slice."""
    payload = _load_json_payload(content)
    raw = _raw_ideas(payload)
    if len(raw) > MAX_IDEAS:
        raise LabAgentError(f"Model returned more than {MAX_IDEAS} ideas.")
    trusted = {(item["dimension"], item["group"]) for item in trusted_slices(slices)}
    ideas: list[dict[str, Any]] = []
    dropped = 0
    for item in raw:
        if not isinstance(item, dict):
            dropped += 1
            continue
        name = _clean_text(item.get("name"), 120)
        hypothesis = _clean_text(item.get("hypothesis"), 1200)
        change_proposed = _clean_text(item.get("change_proposed"), 600)
        motivating_stat = _clean_text(item.get("motivating_stat"), 600)
        change = item.get("change")
        stat_ref = item.get("stat_ref")
        if not (name and hypothesis and change_proposed and motivating_stat):
            dropped += 1
            continue
        if not isinstance(change, dict) or not isinstance(stat_ref, dict):
            dropped += 1
            continue
        dimension = str(stat_ref.get("dimension") or "").strip()
        group = str(stat_ref.get("group") or "").strip()
        if (dimension, group) not in trusted:
            dropped += 1
            continue
        ideas.append(
            {
                "name": name,
                "hypothesis": hypothesis,
                "change_proposed": change_proposed,
                "change": change,
                "motivating_stat": motivating_stat,
                "stat_ref": {"dimension": dimension, "group": group},
            }
        )
    return ideas, dropped


def build_messages(
    slices: Mapping[str, Any],
    recent_ideas: Sequence[Mapping[str, Any]],
    *,
    root: Path | None = None,
) -> list[dict[str, str]]:
    tested: list[dict[str, Any]] = [
        {
            "name": item.get("name"),
            "status": item.get("status"),
            "change": item.get("change_json"),
            "change_proposed": item.get("change_proposed"),
            "motivating_stat": item.get("motivating_stat"),
            "result": str(item.get("result") or "")[:400],
            "hypothesis_id": item.get("hypothesis_id") or None,
        }
        for item in list(recent_ideas)[:MAX_TESTED_IDEAS]
    ]
    allowed = {
        section: {key: dict(spec) for key, spec in params.items()}
        for section, params in ALLOWED_PARAMETER_PATCHES.items()
    }
    user_payload = {
        "engine": {
            "trades": int(slices.get("trades") or 0),
            "min_n": int(slices.get("min_n") or MIN_SLICE_N),
            "trusted_slices": trusted_slices(slices),
            "insufficient_groups": insufficient_groups(slices),
        },
        "current_config": current_config(root),
        "allowed_changes": {"parameters": allowed, "trend_filters": list(TREND_FILTERS)},
        "tested_ideas": tested,
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": json.dumps(user_payload, ensure_ascii=False, separators=(",", ":")),
        },
    ]


def _run_record(
    now: int,
    status: str,
    message: str,
    ideas_added: int,
    model: str,
    source: str,
) -> dict[str, Any]:
    return {
        "at": int(now),
        "date": et_date_str(int(now)),
        "status": status,
        "message": message[:500],
        "ideas_added": int(ideas_added),
        "model": model,
        "source": source,
    }


def run_agent(
    store: Any,
    slices: Mapping[str, Any],
    *,
    chat: Callable[[Sequence[Mapping[str, str]], Mapping[str, Any]], str] | None = None,
    now: int | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    """Ask the free model for up to 3 ideas and save only valid new ones."""
    now_ts = int(now if now is not None else time.time())
    cfg = llm_config()
    model = str(cfg["model"])
    source = str(cfg["source"])
    if not cfg["configured"]:
        message = "No free model route is configured. Set LAB_LLM_BASE_URL or leave the default free route."
        store.set_kv("lab.last_attempt", _run_record(now_ts, "error", message, 0, model, source))
        raise LabLLMUnavailable(message)
    if not trusted_slices(slices):
        message = f"Not enough data: no slice has {MIN_SLICE_N} trades yet."
        record = _run_record(now_ts, "no_data", message, 0, model, source)
        store.set_kv("lab.last_attempt", record)
        store.set_kv("lab.last_run", record)
        return {"ideas_added": 0, "ideas": [], "dropped": 0, "message": message, "model": model}
    recent = store.list_lab_ideas(limit=MAX_TESTED_IDEAS)
    messages = build_messages(slices, recent, root=root)
    chat_fn = chat or chat_completion

    def call_model(conversation: Sequence[Mapping[str, str]]) -> str:
        try:
            return chat_fn(conversation, cfg)
        except LabAgentError as exc:
            store.set_kv("lab.last_attempt", _run_record(now_ts, "error", str(exc), 0, model, source))
            raise
        except Exception as exc:
            message = f"Model call failed: {exc}"
            store.set_kv("lab.last_attempt", _run_record(now_ts, "error", message, 0, model, source))
            raise LabAgentError(message) from exc

    content = call_model(messages)
    try:
        raw_ideas, dropped_invalid = parse_ideas(content, slices)
    except LabAgentError:
        retry_messages = [
            *messages,
            {"role": "assistant", "content": content},
            {"role": "user", "content": RETRY_JSON_PROMPT},
        ]
        retry_content = call_model(retry_messages)
        try:
            raw_ideas, dropped_invalid = parse_ideas(retry_content, slices)
        except LabAgentError as exc:
            store.set_kv("lab.last_attempt", _run_record(now_ts, "error", str(exc), 0, model, source))
            raise
    if not raw_ideas and dropped_invalid == 0:
        message = "The model returned no ideas."
        record = _run_record(now_ts, "ok", message, 0, model, source)
        store.set_kv("lab.last_attempt", record)
        store.set_kv("lab.last_run", record)
        return {"ideas_added": 0, "ideas": [], "dropped": 0, "message": message, "model": model}
    if not raw_ideas:
        message = "The model returned ideas without a valid stat."
        store.set_kv("lab.last_attempt", _run_record(now_ts, "error", message, 0, model, source))
        raise LabAgentError(message)
    existing = store.list_lab_ideas(limit=1000)
    seen_changes = {change_key(item.get("change_json")) for item in existing}
    seen_names = {str(item.get("name") or "").strip().lower() for item in existing}
    saved: list[dict[str, Any]] = []
    dropped = dropped_invalid
    for idea in raw_ideas:
        key = change_key(idea["change"])
        name_key = idea["name"].strip().lower()
        if key in seen_changes or name_key in seen_names:
            dropped += 1
            continue
        saved_item = store.insert_lab_idea(
            name=idea["name"],
            hypothesis=idea["hypothesis"],
            change_proposed=idea["change_proposed"],
            change=idea["change"],
            motivating_stat=idea["motivating_stat"],
            stat_ref=idea["stat_ref"],
            status="pending",
            source="agent",
            date=et_date_str(now_ts),
            created_ts=now_ts,
        )
        saved.append(saved_item)
        seen_changes.add(key)
        seen_names.add(name_key)
    if not saved:
        message = "No new ideas: all proposals repeat tested ideas."
        record = _run_record(now_ts, "ok", message, 0, model, source)
        store.set_kv("lab.last_attempt", record)
        store.set_kv("lab.last_run", record)
        return {"ideas_added": 0, "ideas": [], "dropped": dropped, "message": message, "model": model}
    message = "Saved 1 new idea." if len(saved) == 1 else f"Saved {len(saved)} new ideas."
    record = _run_record(now_ts, "ok", message, len(saved), model, source)
    store.set_kv("lab.last_attempt", record)
    store.set_kv("lab.last_run", record)
    return {
        "ideas_added": len(saved),
        "ideas": saved,
        "dropped": dropped,
        "message": message,
        "model": model,
    }
