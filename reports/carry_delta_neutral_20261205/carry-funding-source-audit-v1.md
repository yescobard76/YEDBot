# Carry delta-neutral — P0 data provenance audit v1

**Report ID:** `CARRY-P0-DATA-AUDIT-20261205-01`  
**Status:** **FAIL (blocking)**  
**Date:** 2026-12-05  
**Scope requested:** carry delta-neutral BTCUSDT, manifest of 213 files, 71 months (2021-01..2026-11), 6,480 funding events, 6,390 historical events, 90 events in 2026-11 with 21 common / 69 added.  
**Scope found in YEDBot:** manifest of 2 files, 59 months (2022-01..2026-11), 5,385 funding events, 0 local 2021 events.

## 1. Verdict

| Gate | Result | Why |
|---|---|---|
| **1a. Manifest audit (self-audit; external NOT_PERFORMED)** | **FAIL** | The manifest has 2 files, not 213. The 2026-11 ZIP and its 90 events are exact, but there is no 21-event baseline to verify “21 common / 69 added”. No third-party auditor signed it, so 1a also fails on independence. |
| **1b. Historical reconciliation 2021–2026** | **FAIL** | The local series starts in 2022. 2021 has 0 rows; the official 2021 ZIPs contain 1,095 events. 5,385 + 1,095 = 6,480, but 2021 is absent from the dataset. |
| **2a–2d. Economic validity / causal red team** | **NOT EXECUTED** | Blocked by the explicit stop rule: 1a/1b did not pass. No prereg, no OOS, no parameter tuning. |

The data that **does** exist is clean: all 59 actual months reconcile exactly against the official monthly ZIPs, all 5,385 rows match, and 2026-11 has 90/90 exact events. The failure is one of **scope/provenance**, not of the present 2022–2026 values.

## 2. Step 1a — manifest and 2026-11 (self-audit)

**External audit status:** **NOT_PERFORMED**. This is a self-audit by the same agent; there is no independent reviewer, signature or third-party artifact. It is not presented as the requested external audit.

| Check | Result | Evidence |
|---|---|---|
| Manifest file count | **FAIL** | Requested 213; actual manifest declares 2 (`funding_series`, `funding_provenance`). |
| External independence | **FAIL** | Same agent, no third-party signer or independent artifact. |
| SHA-256 of declared files | PASS | 2/2 declared hashes and byte sizes match. Funding `11687bf6…`; provenance `3261297d…`; manifest `4f7cdebd…`. |
| Re-download 2026-11 ZIP | PASS | `BTCUSDT-fundingRate-2026-11.zip`, 897 bytes, SHA-256 `984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2`. |
| 2026-11 events | PASS | 90 local rows and 90 official rows; exact timestamp/rate match; no duplicates. |
| 21 common / 69 added | **UNVERIFIABLE** | The 90 events sum to 21 + 69, but no original 21-event baseline exists in YEDBot. This cannot be confirmed or refuted without that baseline. |
| No imputation | PASS | Provenance declares `imputation.applied=false`; the 90 local events match observed official values. |
| Data-Quality Gate | PASS | `btc_data_quality_gate.py` exit 0; C1–C4 PASS. |
| Window / gaps | PASS | 5,385/5,385 slots from `2022-01-01T00:00:00Z` to `2026-11-30T16:00:00Z`; 0 gaps; 0 duplicate timestamps. |
| PID 16016 / 8765 | PASS | PID 16016 alive; 8765 listening; live config SHA-256 `1b981d24…` matches. |
| Freeze/DB inventory | **SNAPSHOT, NOT A PASS** | 155 pre-existing freeze-like files (excluding this audit's own sidecar) and 22 DBs hashed; 0 holdout artifacts. There is no signed baseline, so historical intactness is not proven. |

## 3. Step 1b — official history

The read-only audit downloaded **71 monthly ZIPs** from Binance Vision: 12 for 2021 and 59 for 2022-01..2026-11.

| Check | Result | Evidence |
|---|---|---|
| Actual 59 months | **PASS** | 59/59 months downloaded; 5,385/5,385 local rows matched the official timestamps and rates. |
| ZIP provenance for actual months | **PASS** | 59/59 declared ZIP SHA-256, byte size and row count match the re-downloaded files. |
| Rate tolerance | **PASS** | 0 mismatches at `<= 1e-12`; timestamps exact at the 8 h slot. |
| Duplicate official events | **PASS** | 0 duplicate slots across the 71 official ZIPs. |
| 2026-11 | **PASS** | 90/90 exact. |
| 2021 local coverage | **FAIL** | 0 local 2021 rows. |
| 2021 official coverage | PASS (source exists) | 12/12 monthly ZIPs; 1,095 official events. |
| Requested 71 months | **FAIL** | Actual dataset has 59 months; 12 months (2021) are missing. |
| Requested 6,480 events | **FAIL** | Actual dataset has 5,385; 1,095 events are missing. |
| Requested 6,390 historical events | **FAIL** | Actual historical subset is 5,295 (5,385 minus the 90 of 2026-11); 1,095 are missing. |
| No interpolation | PASS (actual subset) | Exact set match for all 59 months; no synthetic rows in the actual series. |

**Timestamp nuance:** the local series stores `funding_time_ms` normalized to the 8 h slot; it does not preserve the raw `calc_time` millisecond. The official ZIPs show a maximum offset of 31 ms. Slot equality is exact, but raw-millisecond equality is **not** satisfied by construction. If the P0 criterion requires raw `calc_time` equality, 1b also fails on normalization.

**Conclusion of 1b:** the 2022–2026 subset is fully reconciled; the requested 2021–2026 dataset is not present. Adding 2021 would be a data change and is prohibited by this task.

## 4. Live isolation and final state

| Item | State |
|---|---|
| `127.0.0.1:8765`, PID 16016 | Alive and listening; config SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`. |
| Forward paper 8775/8776 | **Not listening** at audit time. No process was started, stopped or modified. |
| M2 under A4 | **Not verifiable in YEDBot**: no explicit M2/A4 artifact was found in docs/reports/profiles. |
| 0.22 line closed | **Not verifiable in YEDBot**: no explicit 0.22 closure artifact was found in docs/reports/profiles. |
| DBs | All 22 DBs hashed; full list in `carry-inventory-v1.json`. No writes. |
| Holdout | No explicit holdout artifact found; no writes. |
| Freezes/locks | 155 pre-existing freeze-like files hashed; full list in `carry-inventory-v1.json`. No writes. |
| Worktree note | `git status` already showed `M profiles/live_8765/config.json` before this audit. Its SHA-256 remained `1b981d…`; this audit did not write it. |
| Commits | None. |
| OOS | Not executed by this audit. A preexisting `RUN_CARRY_OOS_20261205.json` was detected but not re-run and not used as P0 evidence. |

## 5. Decision

Per the requested rule:

> si 1a o 1b falla: detener aquí, reportar el fallo exacto y no congelar preregistro ni tocar la estrategia.

Therefore:

- `carry-execution-prereg-v1` was **not** created or frozen.
- The economic validity checks 2a–2d were **not executed**; the blocked record is `carry-economic-validity-v1.BLOCKED.json`.
- No OOS was executed.
- No data, spec, DB, holdout, freeze or process was modified.
- No external audit was performed: 1a fails on independence as well as on scope.

## 6. What is needed to unblock

1. Provide the **213-file manifest**, the **original 21-event 2026-11 baseline**, and an **independent external auditor**; this report is only a self-audit. Alternatively, explicitly authorize a revised 59-month/5,385-event P0 scope for YEDBot.
2. Add 2021 to the dataset through a **new manifest + new gate + new audit** (not by editing the present frozen files), if the 71-month/6,480-event scope is mandatory.
3. Restore or provide evidence for the **8775/8776 forward paper** state, and point to the correct **M2/A4 and 0.22** artifacts if they belong to this repo.
4. Only after a new PASS on 1a and 1b: execute 2a–2d, then decide whether the prereg can be frozen.

## 7. Input hashes

| Artifact | SHA-256 |
|---|---|
| `data/carry/funding_btcusdt_8h_2022_2026.csv` | `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3` |
| `reports/carry_delta_neutral_20261205/MANIFEST_CARRY_DELTA_NEUTRAL_20261205.json` | `4f7cdebd48703be99cee3f6f7d43045d3e1dd5a07fb80d2f659aeb431bb09408` |
| `reports/carry_delta_neutral_20261205/FUNDING_SOURCES_20261205.json` | `3261297dc5247a34ea00b1b0257efa8a169c8868aa0a9772099a8b9a617a19ff` |
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `data/yedbot.db` | `af5bce151fcace45367afa2351ebed9cf89c2fd0ddf75d3439d0f9d7a2a7fd7d` |
| `profiles/live_8765/yedbot.db` | `4b56cb4e36572b59854ef3ed36ec4c4dc91921ed66184a3c24aa9a08dedab07a` |

The sidecar `carry-p0-audit-v1.sha256` contains the hashes of this report, the JSON report, the blocked economic report, the inventory manifest, the read-only audit script and the audit inputs. `carry-inventory-v1.json` lists each of the 155 freeze-like files and 22 DBs with its own SHA-256.

## 8. Reproducibility

The read-only audit script is `scripts/audit_carry_p0_20261205.py`. It downloads the official ZIPs, compares the local series, re-runs the gate and writes only a temporary JSON; it does not write data, specs, DBs, freezes or OOS artifacts.

```
python scripts/audit_carry_p0_20261205.py
```

Its SHA-256 is in `carry-p0-audit-v1.sha256`.
