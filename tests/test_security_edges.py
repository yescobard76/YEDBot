"""Edge cases for Host/Origin checks, log redaction and security headers."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from server.security import (
    DEV_ORIGINS,
    RedactSecretsFilter,
    add_security_headers,
    allowed_origins,
    host_allowed,
    install_log_redaction,
    is_loopback_host,
    origin_allowed,
    redact_query_secrets,
)


def test_is_loopback_host_rejects_hostnames_and_handles_ports() -> None:
    assert is_loopback_host("") is True
    assert is_loopback_host("localhost:8765") is True
    assert is_loopback_host("[::1]:8765") is True
    assert is_loopback_host("evil.example.com") is False
    assert is_loopback_host("127.0.0.1.evil.com") is False


def test_host_allowed_normalizes_case_trailing_dot_and_brackets() -> None:
    assert host_allowed("LOCALHOST:8765") is True
    assert host_allowed("localhost.") is True
    assert host_allowed("[::1]") is True
    assert host_allowed("::1") is True
    assert host_allowed("desktop.tailnet.ts.net.") is True
    assert host_allowed("evil.ts.net.evil.com") is False
    assert host_allowed("[::1") is False
    assert host_allowed("   ") is False


def test_host_allowed_env_normalizes_entries(monkeypatch) -> None:
    monkeypatch.setenv("YED_ALLOWED_HOSTS", " YED.example.com:443 , [::1]:9000 ")
    assert host_allowed("yed.example.com") is True
    assert host_allowed("yed.example.com:8765") is True
    assert host_allowed("::1") is True
    assert host_allowed("other.example.com") is False


def test_allowed_origins_dedupes_and_strips_trailing_slash(monkeypatch) -> None:
    monkeypatch.setenv(
        "YED_ALLOWED_ORIGINS",
        "https://a.example.com/, https://a.example.com, ,https://b.example.com/",
    )
    origins = allowed_origins()
    assert origins[: len(DEV_ORIGINS)] == list(DEV_ORIGINS)
    assert origins.count("https://a.example.com") == 1
    assert "https://b.example.com" in origins
    assert "" not in origins


def test_origin_allowed_rejects_malformed_and_foreign_schemes() -> None:
    assert origin_allowed("ftp://127.0.0.1:8765", "127.0.0.1:8765") is False
    assert origin_allowed("http://", "127.0.0.1:8765") is False
    assert origin_allowed("null", "127.0.0.1:8765") is False
    assert origin_allowed("  http://127.0.0.1:8765  ", "127.0.0.1:8765") is True
    assert origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765:80") is True
    assert origin_allowed("https://127.0.0.1:8765", "127.0.0.1:8765:443") is True


def test_redact_query_secrets_is_case_insensitive_and_handles_empty_values() -> None:
    assert redact_query_secrets("/x?TOKEN=abc&Auth=def") == "/x?TOKEN=[redacted]&Auth=[redacted]"
    assert redact_query_secrets("/x?token=&auth=") == "/x?token=[redacted]&auth=[redacted]"
    assert redact_query_secrets("/x?mytoken=abc") == "/x?mytoken=abc"


def test_install_log_redaction_covers_error_logger_and_stays_idempotent() -> None:
    install_log_redaction()
    install_log_redaction()
    for name in ("uvicorn.access", "uvicorn.error"):
        filters = [
            item
            for item in logging.getLogger(name).filters
            if isinstance(item, RedactSecretsFilter)
        ]
        assert len(filters) == 1, name


def test_add_security_headers_keeps_existing_header() -> None:
    app = FastAPI()

    @app.get("/custom")
    def custom() -> JSONResponse:
        return JSONResponse({"ok": True}, headers={"X-Frame-Options": "SAMEORIGIN"})

    app.middleware("http")(add_security_headers)

    with TestClient(app) as client:
        response = client.get("/custom")

    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
