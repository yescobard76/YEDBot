# Auditoría viva del 8765 — configuración manual vs baseline original

**Run:** `AUDITORIA-8765-VIVA-20261129` · **Schema:** `auditoria-8765-viva-20261129-v1`  
**Fecha:** 2026-11-29 · **Estado:** `complete_readonly` · `can_execute=false`  
**Naturaleza:** solo lectura. Config leída del proceso vivo por `GET /api/config`; no se usó un fichero estático como fuente primaria.

## 0. Veredicto

- **El servidor está vivo, pero el bot no está operando.** PID **16016**, `127.0.0.1:8765` LISTENING, `/api/status.status=stopped`, sesión **2026-06-30**, sin posición.
- **La config real es la del endpoint:** `signal_price`, `max_contracts=8`, `max_sl_ticks=300`, `tp_rr=2.0`, `entry_reference=or_retracement`, `entry_trigger=touch`, `setup_validity=210`, `retest=24`. Body de `/api/config`: `ca7629296abf3ee4…`.
- **El headline no es PnL ejecutable:** 9 de 72 trades no eran ejecutables al nivel signal y aportan **+4.028,88 (82,49%)**; los ejecutables suman **+855,00**.
- **Delta aparente vs original: +4.222,44.** El comparable `signal_price` vs original es **+3.889,22**: **+3.069,04 (78,91%)** por el fill `signal_price` vs `next_open` y **+820,18 (21,09%)** por el bundle de parámetros. El sizing/equity live añade **+333,22**.
- **Mejora aparente de win rate y DD, pero no promotable:** win rate **47,22% vs 31,58%** (+15,64 pp), DD **1.330,82 vs 1.967,82** (-637,00), fees **+116,56**. A 2× la manual next_open cae a **+1.014,74** con DD **2.284,92 > 2.000**.
- **Propuestas por impacto medido:** `retr30` (+2.809,48), `validity_240` (+1.034,52 vs original) y `p1_reset` (+510,64 vs manual). Ninguna es promovible con la evidencia actual; se detallan riesgo y medición en la sección 5.

## 1. Lectura viva

| Elemento | Valor observado | Evidencia |
|---|---|---|
| Fuente de config | **`GET /api/config` HTTP 200** | body SHA-256 `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| Settings normalizados | SHA-256 `71881818f5ce2e658160ca6815c5fa038e6227e578a28e7043db1d35b3a5e975` | JSON de `settings` del endpoint |
| Fichero de perfil (solo corroboración) | `profiles/live_8765/config.json`; SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` | coincide con el endpoint: `True` |
| PID / inicio | **16016** · `2026-11-25T17:16:56.8276027-06:00` | `Get-Process` + `Win32_Process` |
| Uptime antes / después | 340.830,785 s → 340.831,655 s | misma captura before/after |
| Estado | `stopped` · `paper` · sesión `2026-06-30` · posición `None` | `/api/status` |
| Dataset | `bars.csv` · hash `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` | `/api/status.data` |
| Stats | **72 trades** · neto **4.883,88** · fees **295,12** · win rate **47,22%** · DD **1.330,82 (4,77%)** · PF **1,55** | `/api/stats` |
| Peticiones | 4 GET, 0 mutantes | `4` requests; `mutating_requests=[]` |

**La fuente primaria es el endpoint.** El hash del fichero de perfil se incluye solo para corroborar que el proceso sirve la misma config; no se usó el fichero para construir la tabla de parámetros.

## 2. Configuración real vs baseline

**Baseline original:** `docs/protocolo_backtest.lock.json` · congelado `2026-11-20` · protocolo `1.2` · SHA-256 `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`. Settings: 5 contratos, `max_sl_ticks=200`, validez 150, retest 12, TP 3, `or_mid`/`close`, `next_open`, 0,62/lado, 1 tick. Métricas 1×: `reports/autoloop/_fresh_original_1x.json`.

| Parámetro | Viva (endpoint) | Original (`protocolo_backtest.lock.json`) | Estado |
|---|---|---|---|
| `execution.fill_model` | `signal_price` | `next_open` | económico |
| `risk.max_contracts` | `8` | `5` | económico |
| `risk.max_sl_ticks` | `300` | `200` | económico |
| `strategy.tp_rr` | `2.0` | `3.0` | económico |
| `strategy.entry_reference` | `or_retracement` | `or_mid` | económico |
| `strategy.entry_trigger` | `touch` | `close` | económico |
| `strategy.retest_tolerance_ticks` | `24` | `12` | económico |
| `strategy.setup_validity_minutes` | `210` | `150` | económico |
| `strategy.or_retracement_pct` | `0.382` | `n/a (or_mid)` | no activo en baseline |
| `feed.csv_path` | `data/bars.csv` | `data/real/bars_mnq_nq_es_1m.csv` | no económico |
| `feed.replay_speed` | `8.0` | `2.5` | no económico |
| `feed.series_mode` | `adjusted` | `raw` | no económico |

**Conteo:** 8 diferencias económicas y 3 no económicas (dataset/replay). `or_retracement_pct` no se cuenta porque el baseline usa `or_mid`.

**Iguales:** fees `0,62/lado`, slippage `1` tick, max slippage `4`, ORB/SMT, ventanas 09:00–15:30, cierre 15:55, capital 25.000, riesgo 1%, 3 trades/día, 1 concurrente, `close_at_session_end=true`, cooldown 5.

**Caveat de baseline:** el lock fija dataset raw `data/real/bars_mnq_nq_es_1m.csv` y replay 2,5; la medición R3 usa `data/bars.csv` adjusted. La comparación económica es sobre R3; el lock se usa para parámetros.

## 3. Métricas: viva vs original

| Métrica | Viva (`/api/stats`) | Original 1× (`_fresh_original_1x`) | Delta | Lectura |
|---|---:|---:|---:|---|
| P&L neto USD | 4.883,88 | 661,44 | +4.222,44 USD | no comparable: mezcla fill, sizing y 9 no-fills |
| Fees USD | 295,12 | 178,56 | +116,56 USD | 84,32 de bundle + 32,24 de sizing |
| Nº operaciones | 72 | 38 | +34 | más señales aceptadas; 9 no ejecutables al signal |
| Win rate % | 47,22 | 31,58 | +15,64 pp | mejora aparente; no aislada del fill/params |
| Profit factor | 1,55 | 1,13 | +0,42 | mejora aparente |
| Expectancy USD/trade | 67,83 | 17,41 | +50,42 USD | distorsionada por no-fills |
| Max drawdown USD | 1.330,82 | 1.967,82 | -637,00 USD | mejor a 1×; 2× manual falla 2.000 |
| Max drawdown % | 4,77 | 7,14 | -2,37 pp | mejor a 1× |
| Contratos | 238 | 144 | +94 | sizing 8 vs 5 + equity |
| MOC qty | 18 | 12 | +6 | 18 vs 12; 9,00 vs 6,00 USD |

**Lectura:** el neto no es directamente comparable. El win rate sube **15,64 pp** y el DD baja **637,00 USD** a 1×, pero el neto incluye **+4.028,88** de 9 trades no ejecutables. La comparación honesta es el puente de la sección 4.

### 3.1 Coste 2× (overlay, no ledger independiente)

| Variante | Trades | Net 2× | DD 2× | Fees 2× |
|---|---:|---:|---:|---:|
| Original | 38 | 347,38 | 2.064,14 | 357,12 |
| Manual next_open | 72 | 1.014,74 | 2.284,92 | 525,76 |
| Manual signal_price | 72 | 3.954,80 | 1.371,14 | 535,68 |
| **Cuenta viva** | 72 | **no medido** | — | — |

El 2× reprecio comisión 1,24/lado y slippage 2 ticks sobre el mismo ledger 1×; no se ejecutó un ledger 2× independiente. La manual next_open 2× y la original 2× superan DD 2.000; la signal_price 2× no es ejecutable.

## 4. Delta y atribución

| Componente | USD | % del delta comparable | Alcance |
|---|---:|---:|---|
| Delta aparente live vs original | 4.222,44 | — | live; no comparable |
| Delta comparable signal_price vs original | 3.889,22 | 100,00% | backtest comparable |
| Fill signal_price vs next_open | 3.069,04 | 78,91% | comparable; medido |
| Bundle de parámetros next_open vs original | 820,18 | 21,09% | comparable; no aislado |
| Sizing/equity live vs harness signal_price | 333,22 | — | live; medido |
| Fees live vs original | 116,56 | — | live; 84,32 bundle + 32,24 sizing |
| MOC live vs original | 3,00 | — | live; qty, coste supuesto |
| No ejecutables en la cuenta viva | 4.028,88 | — | live; 82,49% del neto |
| Ejecutables en la cuenta viva | 855,00 | — | live; medido |
| Slippage live | no identificado | — | 68,50 es referencia comparable, no live |

**Explicación numérica.** El fill `signal_price` explica **3.069,04** de los **3.889,22** comparables (78,91%). El resto, **820,18** (21,09%), es el bundle de 8 diferencias económicas: `fill_model`, `max_contracts`, `max_sl_ticks`, `tp_rr`, `entry_reference`, `entry_trigger`, `retest_tolerance_ticks` y `setup_validity_minutes`. Las identidades de coste no permiten repartir ese bundle por parámetro; no se afirma causalidad individual.

**Fees.** 295,12 − 178,56 = **116,56**, compuesto por **84,32** de bundle (`262,88 − 178,56`) y **32,24** de sizing (`295,12 − 262,88`).

**Sizing/equity.** La cuenta viva tiene 238 contratos y 4.883,88; el harness signal_price tiene 216 contratos y 4.550,66. La diferencia **+333,22** es sizing/equity, no fill.

**MOC.** La cuenta viva cierra 18 contratos a session_close; a 0,5 USD/contrato son **9,00** frente a **6,00** de la original (delta **+3,00**). A 2× la sensibilidad es 18,00 vs 12,00; no ejecutada.

**No-fills.** Los 9 `never_fillable_before_exit` aportan **+4.028,88 (82,49%)** con 38 contratos; son ganadores a TP. El neto ejecutable es **+855,00**. Cualquier comparación que use el headline +4.883,88 está midiendo el techo del fill `signal_price`, no un PnL ejecutable.

**Slippage live.** No identificado. La diferencia comparable `next_open` manual vs original es **68,50**; se reporta como referencia, no como slippage live.

## 5. Propuestas priorizadas por impacto

**Criterio:** orden por impacto medido en 1×, no por probabilidad de promoción. Las bases no son idénticas: `retr30` y `p1_reset` se miden contra la manual next_open; `validity_240` contra la original 150→240. Ninguna se adopta con esta evidencia.

| # | Mejora | Base | Impacto 1× | DD | 2× net / DD | OOS | Estado |
|---|---|---|---:|---:|---:|---:|---|
| 1 | `retr30` | manual next_open | +2.809,48 | -371,04 | 3.951,70 / 1.750,84 | 610,04 | `candidate_not_adopted` |
| 2 | `validity_240` | original 150→240 | +1.034,52 | -384,38 | no medido | no reportado | `coverage_pilot_not_promotable` |
| 3 | `p1_reset` | manual next_open | +510,64 | -106,64 | 1.607,02 / 2.044,14 | -1.875,44 | `risk_control_hypothesis_not_promotable` |

### 1. `retr30` — candidate_not_adopted

**Cambio:** strategy.or_retracement_pct: 0,382 → 0,30; el resto de la viva no cambia.

**Impacto medido:** +2.809,48 USD a 1× frente a manual next_open; DD -371,04; 68 ops; 2× 3.951,70 / DD 1.750,84.

**Riesgo:** Selección entre 32 variantes; p=0,1396 y IC95% incluye cero; OOS de solo 12 ops; W3 −1.354,60 y concentración en W4 3.585,78; no hay corrección familiar.

**Medición:** Pre-registrar 1.286 sesiones (o el N80 que fije el forward) con next_open y coste 1×/2×; exigir OOS positivo, DD<2.000 y p<0,05 antes de promover. 742 no alcanza: MDE 7.582,81 > 2.809,48.

**Gate:** No adoptar con 362; no promover hasta replicar OOS y pasar 2× con DD<2.000.

### 2. `validity_240` — coverage_pilot_not_promotable

**Cambio:** strategy.setup_validity_minutes: 210 → 240 (la evidencia mide 150→240 sobre la original; el tramo 210→240 no está medido).

**Impacto medido:** +1.034,52 USD a 1× frente a original 150→240; DD -384,38; 51 ops; 2× no medido.

**Riesgo:** Medido sobre la original 150→240, no sobre la viva 210→240; W4 aporta 119,9 % del neto; W5/W6 negativas; P2 de concentración falla; tier C y promotion=false.

**Medición:** Piloto de cobertura, no de rentabilidad: 742 sesiones con next_open, 2×, ≥24 ops y ≥5/6 trimestres activos; calcular potencia con la SD observada antes de promover. Sin N80 persistido, no se puede fijar un número con la evidencia actual.

**Gate:** No adoptar; no pasar el gate de concentración ni el OOS.

### 3. `p1_reset` — risk_control_hypothesis_not_promotable

**Cambio:** max_contracts 8→5; max_sl_ticks 300→200; tp_rr 2,0→3,0; entry_reference or_retracement→or_mid; entry_trigger touch→close; mantener 210/24 y next_open.

**Impacto medido:** +510,64 USD a 1× frente a manual next_open; DD -106,64; 46 ops; 2× 1.607,02 / DD 2.044,14.

**Riesgo:** El OOS es −1.875,44 (13 ops): la ventaja es in-sample; 2× DD 2.044,14 > 2.000; el bundle de cinco cambios no aísla el efecto; W5/W6 negativas.

**Medición:** No promover: el OOS ya es negativo. Si se quiere un control de riesgo, pre-registrar 2.021 sesiones frente a la original (o 61.753 frente a la manual) y exigir OOS positivo; 742 solo detecta efectos >4.501,70/9.548,54.

**Gate:** No adoptar; no es una mejora de rentabilidad demostrada.

### Cambios de medición, no de estrategia

- **Usar `next_open` como fill primario** y `signal_price` solo como contabilidad. El fill signal explica 78,91% del delta comparable y 82,49% del neto viva viene de no ejecutables.
- **No promover con 362 sesiones.** `retr30` requiere 1.286,5 sesiones; `p1_reset` requiere 61.752,9 frente a la manual; `validity_240` es tier C y no tiene N80 persistido.
- **MOC:** el ledger actual costea 0; la propuesta 1/2 ticks añade 9,00 USD a 1× y 18,00 a 2× si el qty no cambia. Es una decisión de coste, no una mejora de señal.

## 6. Decisiones que solo puede tomar el usuario

- **¿0,62/lado es all-in?** Si faltan exchange/clearing/regulatoria, todos los nets están subestimados. Default: no asumir.
- **¿MOC 0 o 1/2 ticks?** Default del informe: propuesta 1/2; el legacy 0 queda cuantificado.
- **¿La original establecida es el lock 2026-11-20 o el baseline R3 2026-11-26?** Default: lock para parámetros, R3 para PnL comparable; pendiente de confirmación.
- **¿Se acepta `next_open` como fill primario y `signal_price` solo contable?** Default: sí; `signal_price` no debe usarse para promover.
- **¿Se mantiene DD < 2.000?** Default: sí; la manual next_open 2× (2.284,92) y la original 2× (2.064,14) fallan.
- **¿Se reinicia el motor para forward?** El proceso está vivo pero `stopped`; no se tocó. Es una decisión separada.

## 7. Verificación y límites

- **22/22 checks aritméticos y de captura en verde.**
- Solo 4 GET (`health`, `config`, `status`, `stats`); 0 PUT/POST/DELETE.
- No se abrió SQLite, no se escribió config/DB, no se reinició ni paró el 8765.
- No se ejecutó forward/replay/backtest/paper; no se usó H1; no hay commit.
- No se modificó la estrategia desplegada ni el código del gemelo. `data/twin` no existe.
- La config se leyó del endpoint; el fichero solo corrobora. El hash del body de `/api/config` está en la tabla 1.

## 8. Fuentes y hashes

| Fuente | SHA-256 |
|---|---|
| `reports/auditoria_8765_viva_20261129/live_capture_20261129.json` | `bb49218a6ba747e685c37fb8baa66155a03857d7e05866b0663318e4a2b5c809` |
| `reports/auditoria_8765_viva_20261129/evidence/api_config.json` | `ca7629296abf3ee42a18af64d36103d21e8be2178d3c1a1808ce0199df68c6a3` |
| `reports/auditoria_8765_viva_20261129/evidence/api_status.json` | `13204167a41769bd27982bc614e72bf9c2b361b4cccf44dc2860a0c4932b5944` |
| `reports/auditoria_8765_viva_20261129/evidence/api_stats.json` | `4d5c14bf514ae2245ea81545fa87f91bd9d14e258d074f1f652c57606cb92798` |
| `docs/protocolo_backtest.lock.json` | `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/autoloop/_fresh_original_2x.json` | `a6886e452fd0cb116fee5de8d4aba4a1f48a8abd1c2463af3591c91bc8f15c9a` |
| `reports/autoloop/live_manual_vs_original_20261126.json` | `41012333ab9beac69f515f52b66e7e4d9ab4d8fd05861fa5a508771b82efa340` |
| `reports/autoloop/live_vs_original_final_20261126.json` | `2823cda4c4adbb002570ab8a2187a15726257077a2e1ba9c11bd3a3310f83e88` |
| `reports/autoloop/fill_audit_8765_20261126.json` | `b6aac4adc9ccaa6f0fdf9252be04f8929a3f79f6c8feed4c83525275047dcfd0` |
| `reports/autoloop/valoracion_manual_vs_original_20261127.json` | `49ccd389938c555fc575af92b471fe656ad5958711c0c3a7d759da48ecd4f5fb` |

## 9. Siguiente paso

1. Confirmar fee schedule real y MOC 0 vs 1/2.
2. Confirmar lock 2026-11-20 vs baseline R3 para la comparación económica.
3. Si se acepta `next_open` como primario, pre-registrar `retr30` con 1.286,5 sesiones; no promover con 362.
4. No reiniciar el 8765 para forward sin decisión explícita y pre-registro nuevo.

