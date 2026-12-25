# Laboratorio

Date: 2026-12-25
PR: yescobard76/yedbot#89

## What it does

Laboratorio is YEDBot's native research agent. It reads closed trades, groups them into slices, asks a free model for up to 3 small ideas, and sends each idea through the existing YEDBot gate before anything can become a PR.

- Read-only slices: `GET /api/lab/slices` groups closed trades by weekday, hour, ATR bucket, RSI bucket, trend (EMA50 1m + session VWAP), SMT label, direction and exit reason. Each group returns n, mean R, profit factor and t-stat. Groups with n < 20 are marked `insufficient` with note `not enough data`; the UI shows "Sin datos" / "No slice has 20 trades or more."
- Ideas table: migration v8 adds `lab_ideas` (SQLite) with status `pending`, `testing`, `passed`, `rejected`, result, pre-registration path, hypothesis id and attempts.
- API: `GET /api/lab/ideas`, `POST /api/lab/run`, `POST /api/lab/ideas/{id}/test`.
- Free agent: fixed system prompt, strict JSON output, max 3 ideas, each idea must cite a trusted slice (n >= 20, known group). Reads the last 30 ideas so it does not repeat tested changes. Default route is Pollinations anonymous `https://text.pollinations.ai/openai` with model `openai-fast`, cost $0, no key. Override with `LAB_LLM_BASE_URL`, `LAB_LLM_API_KEY`, `LAB_LLM_MODEL`. If the model fails, no idea is saved and `lab.last_attempt` records the error.
- Gate: `POST /api/lab/ideas/{id}/test` validates the change against an allowlist (strategy/risk/SMT parameters and trend filters), writes a pre-registration `reports/lab/H-LAB-...md` plus SHA-256 lock file, records the attempt in `reports/experiments/attempts.jsonl` (AttemptRegistry), and runs the existing research tooling (`scripts/research_tendencia_20261225`) on W1-W6 only. Gates: G1-G14/Y1-Y3 plus OOS W5+W6 (net > 0, PF >= 1.00), Monte Carlo (p_max_loss <= 0.25, p_target >= p_max_loss, expected max DD <= 8,750 USD), PF > 1.335, DD <= 8,750 USD in 1x and 2x, cost 2x PF >= 1.10, and net > 0 after dropping the top 5 trades. PASS -> proposal `ready_for_pr` (never auto-merge, live config unchanged); FAIL/INCONCLUSIVE -> rejected and kept in "Aprendidas"; non-auto-testable or missing W1-W6 data -> pending with a clear note.
- UI: new "Laboratorio" card on the advanced Inicio dashboard. Shows last run, model/cost/route, trusted slices, open ideas with status and a "Probar" button, learned list, and "Probar ahora". Auto-runs on app open when the last successful run is older than 7 days and the last attempt is older than 1 hour; skips simulated feeds and disabled routes.
- Guardrails: no changes to `server/strategy/strategy.py`, `engine.py`, `execution.py`, `config.py`, `risk.py`, `data/config.json`, live config, backtest results or holdout H1 / forward gate. No paid keys, no real money, no auto-merge.

## Files

Backend: `server/lab.py`, `server/lab_agent.py`, `server/lab_gate.py`, `server/migrations.py` (v8), `server/db.py`, `server/schemas.py`, `server/api.py`, `.env.example`.
Frontend: `frontend/src/components/LabCard.tsx`, `LabCard.module.css`, `frontend/src/labLogic.ts`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/i18n.en.ts`, `frontend/src/pages/Dashboard.tsx`, rebuilt `frontend/dist/`.
Tests: `tests/test_lab_slices.py`, `tests/test_lab_agent.py`, `tests/test_lab_gate.py`, `tests/test_lab_api.py`, `tests/test_db_migrations.py`, `tests/test_trade_journal.py`, `tests/test_security_regression.py`, `frontend/src/labLogic.test.ts`, `frontend/src/components/LabCard.test.tsx`, `e2e/test_lab.py`.
Screenshots: `renders/LABORATORIO/laboratorio.png` and `renders/LABORATORIO/laboratorio-card.png`.

## Verification

- `python -m ruff check server tests`: all checks passed.
- `python -m mypy`: success, 73 source files.
- Backend targeted: 140 passed (`test_lab_*`, migrations, trade journal, security matrix, OpenAPI contract).
- Full backend suite: 1893 passed, 36 skipped. One unrelated pre-existing failure remains in `tests/test_databento_pipeline_edges.py::test_pipeline_bad_responses` because the installed `databento` client rejects the `encoding` keyword in `get_range()`; it is outside this change. The security route matrix failure caused by the new routes was fixed and re-run green (76 passed).
- Frontend: `npm test` 686 passed (77 files); `npm run build` OK.
- E2E: `python -m pytest e2e/test_lab.py e2e/test_mobile.py -q` 4 passed (simulated feed, no console errors, no HTTP >= 400, mobile no overflow).
- Live check on port 8767 with a temporary profile: `/api/lab/slices` 200 (60 trades, 8 dimensions), `/api/lab/ideas` 200 (3 ideas, 1 learned, cost $0), `/api/lab/run` 200 `ok:false` with `LAB_LLM_BASE_URL=off`, `/api/lab/ideas/1/test` 200 pending with "Gate not run: data/bars.csv not found", `/api/lab/ideas/999/test` 404. Server stopped after the check.
- Screenshot captured from the real built app with a temporary profile and seeded trades/ideas; no console errors, no HTTP >= 400.

## Honest limits

- `data/bars.csv` is not in this worktree (gitignored), so the real W1-W6 gate cannot run here. The endpoint returns pending with "Gate not run: data/bars.csv not found; the gate needs the W1-W6 development data." Tests cover PASS/FAIL/INCONCLUSIVE with a fake runner and the missing-data path with the real runner. When `data/bars.csv` is present, `default_gate_runner` imports `scripts/research_tendencia_20261225` and runs the existing gates.
- The free Pollinations route allows 1 reply per 45 seconds per network. A 402/429 returns a clear message and saves nothing; the UI retries after 1 hour on auto-run.
- The screenshot profile uses simulated data, so the card shows "El agente no corre con datos simulados." That is the real behavior on simulated feeds.

## Cost

$0. The default model route is free and anonymous; no paid keys were used.

## Lessons

- Reusing `scripts/research_tendencia_20261225` for the gate keeps one source of truth for W1-W6 gates, cost 2x, OOS and Monte Carlo; the lab only adds the pre-registration, attempt counter and allowlist.
- The OpenAPI contract test checks every interface in `frontend/src/types.ts` against FastAPI components, so new lab types must match the Pydantic schemas exactly.
- The auth matrix test requires every new `/api` route to be listed in `ROUTE_CASES`; adding the lab routes there caught the missing coverage immediately.
- Keeping `/api/lab/run` at HTTP 200 with `ok:false` for model failures avoids console/HTTP errors in the e2e smoke tests while still showing the model message in the card.

## Skills used

`usar-skills`, `unslop-ui`, `unslop-ui-copy`, `anti-ai-slop`, `unslop-writing`, `hallmark`, `design-taste`, `backend-fastapi`, `clean-pytest`.
