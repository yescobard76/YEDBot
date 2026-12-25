# Datos

Date: 2026-12-25
PR: yescobard76/yedbot#90

## What it does

Datos is a read-only page that shows the status of the new Databento dataset. It reads four files and never writes or deletes them:

- `reports/backtest/databento_provenance.json`
- `reports/backtest/databento_qa.json`
- `reports/backtest/databento_validator.json`
- `data/real/bars_mnq_nq_es_1m_summary.json`

- API: `GET /api/dataset/status` returns `status` (`empty`, `ready` or `review`), `status_text` in Spanish ("Sin datos nuevos todavía", "Datos listos", "Revisar QA"), `read_only`, per-file status, the dataset plan, summary, QA gates, validator, provenance (queries, hashes, acceptance gates), holdout H1 and the next eligible session (2027-01-04).
- Status rules: `empty` when none of the four files exist; `review` when any file is missing, invalid or has an error, or QA is not PASS, or the validator is not ok; `ready` only when all four files exist, are valid JSON, QA is PASS and the validator is ok.
- Empty state: shows the plan (Databento, GLBX.MDP3, ohlcv-1m + definition, MNQ/NQ/ES, development 2025-01-10 to 2026-06-30), the three-stop data rail (development, sealed holdout H1, new data from 2027-01-04), the four expected files and the sealed holdout card.
- Ready / review state: shows summary stats, QA gates QA1-QA9 with lamps, validator card, provenance tables with hashes and acceptance gates P1-P12, files card and holdout card.
- UI: new "Datos" page in advanced mode after Reporte, shortcut `d`, command palette entry, ES/EN copy, dark/light themes, mobile layout, reduced motion. The page has a refresh button and a read-only badge.
- Also in this PR: the "Laboratorio" card now shows in basic mode (InicioBasico) below the basic content, using the same `LabCard` and snapshot, so it is visible in both modes.
- Guardrails: no changes to strategy, engine, execution, config, risk, live config, backtest results, holdout H1 or the forward gate. No dataset files are created or modified.

## Files

Backend: `server/dataset_status.py`, `server/schemas.py`, `server/api.py`.
Frontend: `frontend/src/pages/DatosPage.tsx`, `DatosPage.module.css`, `frontend/src/datasetLogic.ts`, `frontend/src/types.ts`, `frontend/src/api.ts`, `frontend/src/icons.tsx`, `frontend/src/App.tsx`, `frontend/src/components/Sidebar.tsx`, `frontend/src/components/ShortcutsHelp.tsx`, `frontend/src/components/CommandPalette.tsx`, `frontend/src/i18n.en.ts`, `frontend/src/pages/InicioBasico.tsx`, rebuilt `frontend/dist/`.
Tests: `tests/test_dataset_status.py`, `tests/fixtures/dataset_status/*.json`, `tests/test_security_regression.py`, `frontend/src/datasetLogic.test.ts`, `frontend/src/pages/DatosPage.test.tsx`, `frontend/src/pages/InicioBasico.test.tsx`, updated Sidebar/ShortcutsHelp/HelpPage/App/CommandPalette tests, `e2e/test_datos.py`, `e2e/test_lab.py`, `e2e/support.py`, `e2e/test_language.py`, `e2e/test_accessibility.py`, `e2e/test_command_palette.py`.
Screenshots: `renders/DATOS/`.

## Verification

- `python -m ruff check server tests`: all checks passed.
- `python -m mypy`: success, 74 source files.
- Backend targeted: `tests/test_dataset_status.py` 9 passed, `tests/test_openapi_contract.py` 10 passed, `tests/test_security_regression.py` 77 passed.
- Full backend suite: 1906 passed, 36 skipped. One unrelated pre-existing failure remains in `tests/test_databento_pipeline_edges.py::test_pipeline_bad_responses` because the installed `databento` client rejects the `encoding` keyword in `get_range()`; it is outside this change.
- Frontend: `npm test` 699 passed (79 files); `npm run build` OK.
- E2E: `test_datos.py`, `test_lab.py`, `test_accessibility.py`, `test_mobile.py`, `test_language.py`, `test_dashboard_smoke.py`, `test_command_palette.py`, `test_help.py`, `test_report_page.py` all passed (30 tests).
- Live check on port 8767 with a temporary profile: `/api/dataset/status` 200 with `status: empty`, `read_only: true`, all four files missing, holdout sealed, next eligible session 2027-01-04. Page renders with no console errors. Server stopped after the check.
- Screenshots: empty, ready and review states in light/dark desktop and mobile, plus EN ready, captured from the real built app on 8767 (ready/review use a mocked API response with the test fixtures; no dataset files were written).

## Honest limits

- The real dataset files do not exist in this worktree, so the live page shows the empty state. Ready and review states are covered by backend tests with real small pipeline runs, frontend tests with JSON fixtures, e2e with a mocked API response and screenshots.
- The page is read-only by design: it never runs the pipeline, never downloads data and never edits the four files.

## Cost

$0. No paid keys, no real money.

## Lessons

- `DatasetRange` and `DatasetSessions` already existed in `server/schemas.py` and `frontend/src/types.ts`; the new dataset types were renamed to `DatasetDateRange` and `DatasetSessionCounts` to avoid shadowing the existing OpenAPI components.
- The OpenAPI contract test checks every interface in `frontend/src/types.ts` against FastAPI components, and the auth matrix test requires every new `/api` route in `ROUTE_CASES`.
- The e2e server serves the built `frontend/dist/`, so the frontend must be rebuilt before running e2e after UI changes.

## Skills used

`usar-skills`, `unslop-ui`, `unslop-ui-copy`, `anti-ai-slop`, `unslop-writing`, `hallmark`, `design-taste`, `accessibility-engineering`, `frontend-design`, `webapp-testing`, `onboarding-empty-state-prompts`, `backend-fastapi`, `clean-pytest`.
