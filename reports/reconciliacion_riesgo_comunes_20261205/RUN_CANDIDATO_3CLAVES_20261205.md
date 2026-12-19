# Corrida aislada del candidato de 3 claves — 2026-12-05

**Estado:** ejecutada (exit 0). **Corrida aprobada como evaluación; promoción no aprobada.**  
**Alcance:** W1–W6, 362 sesiones (2025-01-10..2026-06-30), `data/bars.csv` adjusted, 25.000 USD, coste 1×.  
**Aislamiento:** config en memoria; sin escritura de config viva, sin DB, sin API, sin órdenes, sin holdout. El 8765 sigue en `1b981d…`, PID 16016.  
**Fuente de las cifras:** `RUN_CANDIDATO_3CLAVES_20261205.json` (sellado en `SHA256SUMS`).

---

## 1. Brazos y control

| Brazo | Config | Papel |
|---|---|---|
| `control` | viva + `execution.fill_model=next_open` | Ledger de decisión reconciliado |
| `candidate` | control + `risk.max_contracts=5` + `risk.min_stop_or_ratio=0.25` | Candidato de 3 claves (M5+M4+M3) |

El control **reprodujo el ledger exacto** en las cinco comprobaciones: 72 trades, neto 1.481,62, DD 2.054,46, OOS (W5+W6) −668,00 y 362 sesiones. La comparación es, por tanto, equivalente a la viva reconciliada y no a una reconstrucción nueva.

---

## 2. Resultado comparativo

| Métrica | Viva reconciliada | Candidato real | Δ |
|---|---:|---:|---:|
| Trades | 72 | 43 | **−29** |
| Neto | 1.481,62 | **1.853,58** | **+371,96** |
| Profit factor | 1,17 | **1,42** | +0,25 |
| DD | 2.054,46 | **1.698,28** | **−356,18** |
| DD % | 7,784 % | 6,356 % | −1,428 pp |
| Win rate | 47,22 % | 48,84 % | +1,62 pp |
| Expectancy | 20,58 | 43,11 | +22,53 |
| Fees | 262,88 | 102,92 | −159,96 |
| OOS W5+W6 | −668,00 | **−681,66** | **−13,66** |
| Ex-W4 | −1.120,36 | −450,32 | +670,04 |
| W4 | 2.601,98 | 2.303,90 | −298,08 |
| Peor pérdida | −456,72 | **−371,20** | **+85,52** |
| Máx. riesgo/trade | 2,625 % | **1,488 %** | **−1,137 pp** |
| Ops con riesgo >1 % | 26/72 | 9/43 | −17 |
| Ops con riesgo >2 % | 3/72 | 0/43 | −3 |
| Máx. qty | 8 | 5 | — |

**Neto +25,1 % y DD −17,3 %** frente a la viva, con 29 trades menos y menos fees. El riesgo máximo baja de 2,625 % a 1,488 %, pero **sigue por encima del 1 %**: la regla de sizing al fill (M2) no está implementada en esta corrida.

### Por ventana

| Ventana | Viva | Candidato | Δ |
|---|---:|---:|---:|
| W1 | 359,88 | 1.050,16 | +690,28 |
| W2 | 71,48 | −52,88 | −124,36 |
| W3 | −883,72 | −765,94 | +117,78 |
| W4 | 2.601,98 | 2.303,90 | −298,08 |
| W5 | −376,06 | −139,24 | +236,82 |
| W6 | −291,94 | −542,42 | −250,48 |

La mejora no es uniforme: W1 y W5 sostienen el delta; W4 cede 298,08 y W2/W6 empeoran. El OOS sigue negativo y con solo **6 trades** (17 en la viva): −681,66 en 6 ops es un resultado más concentrado, no una mejora.

---

## 3. Contraste con el contrafactual aritmético

El contrafactual de M3 en `RECONCILIACION_RIESGO_COMUNES.json` daba 1.739,34 / DD 1.812,52. La corrida real da **1.853,58 / DD 1.698,28**: **+114,24 de neto y −114,24 de DD**.

El desglose por ventana lo localiza por completo en **W3**: el contrafactual −880,18, la corrida real −765,94 (+114,24). W1, W2, W4, W5 y W6 coinciden al céntimo, igual que OOS, peor pérdida, riesgo máximo y número de trades (43).

**Lectura:** el contrafactual fijaba los 72 trades y solo recomponía qty/selección. Al rechazar una señal, el motor real **libera el slot** y puede tomar otra señal del mismo día; eso ocurrió en W3 y valió +114,24. La aritmética no podía verlo. Es la prueba empírica de que M1 (41/72 descartados) y M2 (sizing que cambia el camino de equity) **no se pueden decidir con recomposición**: exigen re-simulación de motor. Ver `PROTOCOLO_AISLAMIENTO_M1_M2.md`.

---

## 4. Veredicto

**Corrida aprobada** porque el control reproduce el ledger y el candidato valida contra `Settings`; sirve como evaluación aislada y como nueva base config-only.

**Promoción no aprobada.** Bloqueos, por orden:

1. **OOS interno negativo** (−681,66) y con solo 6 trades.
2. **Riesgo máximo 1,488 % > 1 %**: el objetivo del 1 % sigue sin cumplirse sin M2.
3. **W4 concentra 124,3 % del neto** (2.303,90 / 1.853,58); el gate es ≤70 %.
4. **W5+W6 no es holdout limpio**: ya se usó en la reconciliación y en esta corrida.
5. **DD 2× no recalculado**: el 2.284,92 de la viva ya incumplía 2.000 y este brazo no se ha estresado a 2×.

El candidato config-only es la mejor variante de config medida hasta ahora, pero no es un edge desplegable: es la base sobre la que probar M2 y, después, el forward pre-registrado.

---

## 5. Reproducción y límites

```bash
python scripts/run_candidato_3claves_20261205.py --workers 6
```

- Runner: `scripts/run_candidato_3claves_20261205.py` (sellado).
- Salida: `RUN_CANDIDATO_3CLAVES_20261205.json` (sellada).
- `candidate_config_sha256`: `388d144bb2403ddffae4afa7001a40263a8a5b9700bd0902d07c0749d2f8f7e2`.
- Duración: 303,3 s; 362 sesiones; 2 brazos × 6 ventanas.
- Restricciones declaradas en el JSON: `live_config_written=false`, `db_opened=false`, `api_called=false`, `process_8765_touched=false`, `orders_sent=false`, `holdout_accessed=false`, `canonical_modified=false`.

**Límites:** la corrida es in-sample (W1–W6); W5+W6 está visto y no es holdout; el DD es de la curva de trades concatenados con 25.000, no de una curva continua con sizing arrastrado; no incluye M2, M1, coste 2× ni TCA; no autoriza ningún cambio en el 8765.
