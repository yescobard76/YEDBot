# Fase 0 — arnés L/S/R/RS

**Estado:** `phase0_implemented_not_executed` · **can_execute:** `false`  
**Lock:** `reports/auditoria_8765_rentabilidad_20261129/PRE_REGISTRO_VALIDACION_SIZING_RETR30.lock.json`  
**Base P1 congelada:** `logs/live_manual_profile_1b981d247b6c.json`

## 0. Respuesta corta

La política `fixed_risk_usd=250` con cap 2 y los cuatro brazos L/S/R/RS están implementados en el arnés (`server/forward/lsrrs.py`) y materializados como perfiles inmutables de fase 0. Los tests sintéticos cubren sizing, alineación, costes 1×/2×, potencia y contabilidad de no-fills. **No se creó ventana, captura, feed, DB ni se ejecutó motor, replay, backtest o paper; el 8765, H1 y las sesiones de 742 no se tocaron.**

## 1. Política

```text
qty = max(1, min(2, floor(250 / (|fill - stop| * 2.00))))
riesgo_contrato = |fill - stop| * 2.00 USD/punto
```

**250 USD es 1 % de 25.000 inicial, no 1 % del equity corriente.** La config viva P1 (`L`) sigue usando 1 % del equity con cap 8; `S` y `RS` usan el presupuesto fijo y no reescalan. `server/risk.py` no se modificó.

## 2. Brazos

| Brazo | Papel | `or_retracement_pct` | Sizing | Cap | Perfil |
|---|---|---:|---|---:|---|
| **L** | control | 0.382 | 1 % equity | 8 | `profiles/L/config.json` |
| **S** | sizing_validation | 0.382 | 250 fijos | 2 | `profiles/S/config.json` |
| **R** | retr30_validation | 0.300 | 1 % equity | 8 | `profiles/R/config.json` |
| **RS** | candidate | 0.300 | 250 fijos | 2 | `profiles/RS/config.json` |

## 3. Diferencias exactas

| Par | Única diferencia |
|---|---|
| `L_to_S` | `risk.max_contracts`, `sizing.fixed_risk_usd`, `sizing.mode` |
| `L_to_R` | `strategy.or_retracement_pct` |
| `S_to_RS` | `strategy.or_retracement_pct` |
| `R_to_RS` | `risk.max_contracts`, `sizing.fixed_risk_usd`, `sizing.mode` |

Cada par de perfiles difiere solo en la palanca declarada; no hay cambios de feed, coste, señal o sizing fuera del par.

## 4. Tests sintéticos

Archivo: `tests/test_forward_lsrrs.py`

| Área | Qué fija |
|---|---|
| Sizing | Fórmula 250/cap 2, mínimo 1, independencia del equity y semántica dinámica de P1. |
| Alineación | Unidad sesión, ceros explícitos, huecos reportados y no imputados. |
| Costes | 1× = 2,24 USD/contrato ida y vuelta; 2× = 4,48; el 2× duplica exacto. |
| Potencia | Bootstrap de bloques 20, 10.000 réplicas, semilla 20250102, N80 y potencia. |
| No-fills | IDs, fill rate, no imputación, reconciliación L/S y R/RS. |

```bash
PYTHONIOENCODING=utf-8 python -m pytest tests/test_forward_lsrrs.py -q
```

## 5. Artefactos e integridad

| Perfil | `config_file_sha256` | `config_sha256` |
|---|---|---|
| L | `ac0d62cd11322af4…` | `7d98aab329937ddb…` |
| S | `4a6ad64f84714659…` | `f2ef925c95f97c7c…` |
| R | `6d53fda1c8eeccf0…` | `5bcddfb352ca674d…` |
| RS | `491065f79aed8262…` | `3ea14718d155d7e1…` |

- `config_file_sha256` cubre el payload completo, incluido `sizing`; `config_sha256` es el hash canónico de `Settings`, que ignora `sizing`.
- No existe `data/forward/LSRRS-2029-12-03-A` ni `data/forward/LSRRS-2029-12-03-A/capture/bars_forward.csv`; la ventana y el feed quedan para el T0.
- Estos perfiles viven bajo `reports/.../fase0_lsrrs/` y no son lanzables por `run.py`; evitan que el motor ignore el sizing fijo.

## 6. Pendiente antes de ejecutar

- Extender el runner forward a cuatro brazos para que aplique la política del arnés.
- Crear el T0 de 1.287 sesiones y su captura; hoy no existe ventana ni feed.
- Preflight 2x, snapshot de código/config y lock one-shot antes de capturar.

## 7. Límites

- Los perfiles son payloads de fase 0; el motor de producción ignora el bloque sizing.
- La política fija no se ha conectado a RiskManager ni al runner porque el pre-registro lo prohíbe en este acto.
- La evidencia histórica L/S/R/RS es in-sample; estos tests son sintéticos y no miden rentabilidad.
- next_open sigue siendo una modelización, no un fill real de bróker.

## 8. Verificación

- `tests_lsrrs_fase0.log`: salida literal de la suite sintética.
- `verification_lsrrs_fase0.json`: verificación de perfiles, hashes y guardas.
