# Matriz de ablación de una sola clave: config viva 8765 vs original C

**Run:** `ABLACION-10-DIFERENCIAS-20261129` · **Schema:** `ablacion-10-diferencias-20261129-v1`  
**Fecha:** 2026-11-29 · **Estado:** `design_only_not_executed` · `can_execute=false`  
**Naturaleza:** diseño de medición read-only. No se consultó el 8765, no se abrió su DB, no se escribió config, no se ejecutó forward/replay/backtest/paper y no hay commit.

## 0. Veredicto

- **Hay 10 filas, pero 9 diferencias efectivas de config.** `feed.provider` es un artefacto default `simulated` vs perfil `csv`: C y la config viva comparten `csv`. Se conserva como control de harness, no como ablación de estrategia.
- **8 claves son de estrategia:** `fill_model`, `max_contracts`, `max_sl_ticks`, `entry_reference`, `entry_trigger`, `setup_validity`, `retest_tolerance`, `tp_rr`. Las otras 2 son entorno: `replay_speed` y `feed.provider`.
- **La base de la matriz es L\***, la config viva con `execution.fill_model=next_open`. Si se ablate sobre `signal_price`, todos los brazos heredan el modelo no ejecutable y la comparación no sirve.
- **La primera fila no es una mejora: es la compuerta de validez.** Sin `next_open`, el P&L de los otros 9 brazos no es ejecutable.
- **El cap 5 solo no arregla el sizing.** La cota estática recupera +185,18 USD (1×) y +200,86 USD (2×), pero deja −621,06 / −991,62. El +1.316,86 de P1-F es otra política (250 fijos/cap 2), no una consecuencia de `max_contracts=5`.
- **TP3 mejora in-sample, pero el OOS es negativo.** El proxy T/tp30 deja 65 ops, 7 no-fills, 8,147 R, 1.091,40 USD 250 y OOS −5,816 R. Además, alarga la salida y hace fillable 2 entradas que con TP2 no lo eran: no es una ablación pura de salida.
- **`max_sl_ticks` tiene evidencia contradictoria.** En la DB los stops >200 dejan +1.710,92; en el set ejecutable `next_open` dejan −883,60. El replay es obligatorio; no se puede concluir 300 vs 200 solo por el stop.
- **Reference y trigger están entrelazados.** Los brazos C1 y C2 son single-key de config, pero no de canal: cambian precio, timing y selección. Si ambos son materiales, exigen un 2×2; los efectos single-key no son aditivos.
- **La matriz no promueve nada.** Es in-sample, con 20 comparaciones (10 filas × 2 costes). Cualquier avance exige un forward pre-registrado y no toca el 8765.

## 1. Base, dirección y definición de “una sola clave”

### 1.1 Las tres configuraciones

| Config | Qué es | Uso en la matriz |
|---|---|---|
| `L_raw` | Config viva tal como corre: `8/300/210/24`, TP2, `or_retracement`/`touch`, `signal_price`, `csv`, replay 8,0 | Base de A0 |
| `L*` | `L_raw` con `execution.fill_model=next_open`; mismas señales, único cambio de ejecución | Base de A1–A8 y D2; referencia ejecutable |
| `C` | Original canónica: `5/200/150/12`, TP3, `or_mid`/`close`, `next_open`, `csv` | Referencia de los valores “original” |

`C` se reconstruye desde `profiles/backtest_real/config.json` + parche en memoria `strategy.setup_validity_minutes=150` y `strategy.retest_tolerance_ticks=12`. El archivo físico está contaminado con 210/24; **no se edita**. El hash de los defaults canónicos es `87b8b9f1…e708`; el hash del perfil físico es `8fd7cfa2…df4f`.

### 1.2 Regla de una sola clave

Cada brazo cumple:

1. Se parte de una base declarada: `L_raw` para A0, `L*` para A1–A8 y D2.
2. Se cambia **exactamente una hoja** de la config.
3. Las otras 65 claves quedan idénticas.
4. El diff se registra y se verifica con `G0`.
5. Si el brazo no es admisible o produce un set vacío, se marca `NO_EJECUTABLE`; no se imputa un cero.

`D1_feed_provider` es la excepción: no tiene patch porque **no es una diferencia efectiva C vs L**. Se conserva como control de comparabilidad.

### 1.3 Por qué 9 diferencias efectivas y no 10

`C` y `L*` comparten `feed.provider=csv`. La diferencia que recoge el informe es `simulated` (default) vs `csv` (perfil), no C vs L. El diff real C vs L tiene 9 hojas:

```
execution.fill_model
risk.max_contracts
risk.max_sl_ticks
strategy.entry_reference
strategy.entry_trigger
strategy.setup_validity_minutes
strategy.retest_tolerance_ticks
strategy.tp_rr
feed.replay_speed
```

`feed.provider` se mantiene como décima fila para no perder la trazabilidad del informe y para probar que el harness usa la misma serie. No entra en el ranking.

## 2. La matriz

| # | Clave | Viva → C | Brazo (base + patch) | Canal | Evidencia ya medida | Métrica primaria | Gate específico | Coste |
|---:|---|---|---|---|---|---|---|---|
| 1 | `execution.fill_model` | `signal_price` → `next_open` | `L_raw + fill_model=next_open` → `L*` | Ejecución | DB 4.883,88; `next_open` 72 = 1.481,62; 63 ejecutables = **−806,24**; 2× = −1.192,48; 9 no-fills | `ops`, `no_fills`, `net`, `DD` | `A0_reconcile` | 0 corridas; reuso |
| 2 | `risk.max_contracts` | **8** → **5** | `L* + max_contracts=5` | Sizing | Cota estática 1×: **−621,06**, DD 2.521,90, Δ +185,18; 2×: −991,62, Δ +200,86; 5 trades >5 | `USD_250`, `USD_dyn`, `DD`, `qty` | `A1_static_vs_replay` | 1 derivación + 1 replay ×2 |
| 3 | `strategy.tp_rr` | **2,0** → **3,0** | `L* + tp_rr=3.0` | Salida/fillability | T/tp30: 65 ops, 7 no-fills, 8,147 R, RDD 0,852, 1.091,40 USD 250, OOS **−5,816 R**; 2 IDs pasan a fillable | `R`, `RDD_R`, `USD_250`, `OOS_R` | `A2_fillability` | 1 replay ×2 (proxy T) |
| 4 | `risk.max_sl_ticks` | **300** → **200** | `L* + max_sl_ticks=200` | Elegibilidad/stop | 25/63 stops >200 dejan **−883,60** (1×); 24/72 en DB dejan +1.710,92; máximo 299 | `ops`, `lost`, `R`, `DD` | `B1_selection_vs_risk` | 1 replay ×2 |
| 5 | `strategy.setup_validity_minutes` | **210** → **150** | `L* + setup_validity=150` | Selección | 13/72 entradas >150m; máximo 205m; no hay variante aislada | `ops`, `lost`, `R`, `RDD_R` | `B2_expiry` | 1 replay ×2 |
| 6 | `strategy.retest_tolerance_ticks` | **24** → **12** | `L* + retest_tolerance=12` | Selección | 72 señales vs 38; no hay variante aislada | `ops`, `lost`, `fill_rate` | `B3_tolerance` | 1 replay ×2 |
| 7 | `strategy.entry_reference` | `or_retracement` → `or_mid` | `L* + entry_reference=or_mid` | Precio/selección | 32 señales comunes; precio −3.422,00; selección +1.266,34 ejecutable; neto combinado negativo | `common`, `price_effect`, `selection_effect` | `C1_admissible` | 1 replay ×2 |
| 8 | `strategy.entry_trigger` | `touch` → `close` | `L* + entry_trigger=close` | Precio/selección | 72 vs 38 señales; 9 no-fills; entra antes y con más fills potenciales | `common`, `fill_rate`, `timing` | `C2_admissible` | 1 replay ×2 |
| 9 | `feed.provider` | `csv` → `csv` (perfil) / `simulated` (default) | **Control; sin patch** | Entorno | C y L comparten `csv`; `simulated` cambiaría la serie | `pnl_invariance` | `D1_comparability` | 0; no se ejecuta |
| 10 | `feed.replay_speed` | **8,0** → **4,5** | `L* + replay_speed=4.5` | Entorno | Solo cambia tiempo de pared; no cambia señales ni precios | `pnl_invariance`, `wall_time` | `D2_invariance` | 0; control |

**Lectura de la tabla:** las filas 1–8 son las claves de estrategia; 9–10 son controles. La fila 1 es la compuerta que hace ejecutable el resto. La fila 2 es sizing puro. La fila 3 es salida + fillability. Las filas 4–6 cambian qué señales existen. Las filas 7–8 cambian precio y timing, y están entrelazadas.

## 3. Orden de ejecución

El orden es por **coste e información**, no por el resultado esperado. Primero lo que no cambia el set de señales y ya está medido; después elegibilidad/selección; al final la geometría de entrada entrelazada y los controles.

| Orden | Brazo | Bloque | Por qué en este punto | Corre antes que |
|---:|---|---|---|---|
| 1 | `A0_fill_model` | A. Validez | Sin `next_open` no hay P&L ejecutable; es la compuerta de todas las demás | Todo |
| 2 | `A1_max_contracts` | A. Sizing | Aísla el cap de contratos; no cambia señales; la cota estática ya está hecha | A2, B1–B3, C1–C2 |
| 3 | `A2_tp_rr` | A. Salida | Salida/fillability; el proxy T ya existe; no cambia la generación de señales | B1–B3, C1–C2 |
| 4 | `B1_max_sl_ticks` | B. Elegibilidad | Guardia de stop antes del sizing; puede eliminar señales y condicionar el resto | B2, B3, C1, C2 |
| 5 | `B2_setup_validity` | B. Selección | Corte de validez; no cambia la geometría de entrada | B3, C1, C2 |
| 6 | `B3_retest_tolerance` | B. Selección | Tolerancia de retest; complementa a B2 | C1, C2 |
| 7 | `C1_entry_reference` | C. Geometría | Cambia nivel de entrada y selección; más caro y confundido | C2 |
| 8 | `C2_entry_trigger` | C. Geometría | Cambia timing y precio; entrelazado con C1 | D1, D2 |
| 9 | `D1_feed_provider` | D. Control | No es estrategia; verifica que la serie es la misma | D2 |
| 10 | `D2_replay_speed` | D. Control | Verifica invariancia temporal; si cambia el P&L, hay bug | — |

**Fases:**

- **A — validez ejecutable, sizing y salida.** A0 elimina la regresión; A1 y A2 prueban si el problema es tamaño o salida antes de tocar la selección.
- **B — elegibilidad y selección.** B1–B3 cambian el set de señales; se ejecutan después de sizing/salida y antes de la geometría de entrada.
- **C — geometría de entrada.** C1 y C2 son los brazos más caros y más confundidos; van al final.
- **D — controles.** D1 y D2 no son estrategia; si fallan, el resto no es interpretable.

**Regla de parada:** si A0 no reconcilia los 9 no-fills y los 63 fills, no se ejecuta nada más. Si B1–B3 o C1–C2 producen un set vacío o degenerado, se marca `NO_EJECUTABLE` y no se imputa.

## 4. Contrato de métricas

### 4.1 Primarias

| Métrica | Definición | Para qué |
|---|---|---|
| `R_total` | Suma de `(net_pnl / qty) / (abs(fill − stop) × 2,00)`; fees incluidas | Edge normalizado por riesgo |
| `DD_R` | Máximo drawdown de la curva de R acumulado por `exit_ts` | Riesgo de la curva |
| `RDD_R` | `R_total / DD_R` | Retorno por unidad de drawdown |
| `USD_250` | qty = `max(1, min(2, floor(250 / (abs(fill − stop) × 2,00)))`; P&L por contrato × qty | Política de sizing 1 %/2 |
| `ops_exec` | Operaciones ejecutables; excluye `never_fillable_before_exit`; sin imputación | Cobertura real |

### 4.2 Secundarias

`PF`, `win_rate`, `payoff`, `DD_USD`, `R/op`, `fill_rate`, `no_fills`, `OOS_R` (W5–W6), concentración top-5.

### 4.3 Selección y atribución

- `common_signals`, `lost_signals`, `new_signals`, `lost_net`, `entry_delay`.
- Descomposición: `selection`, `price`, `exit`, `sizing`.
- Si la suma no cierra o el brazo cambia más de un canal sin descomposición: `NO_ATRIBUIBLE`; no se afirma causalidad.

### 4.4 Incertidumbre y costes

- Bootstrap moving-block 20, 10.000 réplicas, semilla 20250102; IC95 % y p descriptivo. **No es criterio de promoción.**
- 1× y 2×; comisión 0,62/lado; slippage 1 tick; `next_open`.
- `USD_dyn` = política viva 1 % del equity corriente, cap 8; depende del path.
- `USD_250` no es una curva de equity: es una política de qty entera.

## 5. Gates

### 5.1 Gates comunes

| Gate | Regla | Si falla |
|---|---|---|
| **G0** | Una sola hoja; otras 65 idénticas; diff y hash registrados | `ANULA` |
| **G1** | `Settings` valida; set de señales no vacío y no degenerado | `NO_EJECUTABLE` |
| **G2** | 362 sesiones, mismo feed/calendario, W1–W6; sin H1, sin 742, sin look-ahead | `ANULA` |
| **G3** | `next_open`; 1×/2×; `signal_price` solo para reconciliar | `ANULA` |
| **G4** | No-fills contados y clasificados; IDs comparados; sin imputación | `INCOMPLETO` |
| **G5** | Todas las métricas del contrato; no se elige la métrica después | `NO_ATRIBUIBLE` |
| **G6** | Descomposición por canal; si no se puede, no se afirma causalidad | `NO_ATRIBUIBLE` |
| **G7** | 10 × 2 = 20 comparaciones; p/IC descriptivos; sin promoción por p | `NO_PROMOCIÓN` |
| **G8** | La matriz no promueve; solo un forward pre-registrado puede promover | `NO_PROMOCIÓN` |

### 5.2 Gates específicos

| Brazo | Gate específico | Criterio |
|---|---|---|
| A0 | `A0_reconcile` | 9 no-fills + 63 fills; DB vs ledger; si no cuadra, `ANULA` |
| A1 | `A1_static_vs_replay` | Cota estática y replay; si la equidad compuesta cambia qty, manda el replay; no confundir con P1-F |
| A2 | `A2_fillability` | 9 IDs de L vs 7 de T; identificar los 2 que pasan a fillable; si no, `INCOMPLETO` |
| B1 | `B1_selection_vs_risk` | Reportar stops >200 perdidos/ganados; si la mejora es solo quitar perdedores, etiquetar selección |
| B2 | `B2_expiry` | Comparar las 13 entradas >150m; no imputar; si el set queda vacío, `NO_EJECUTABLE` |
| B3 | `B3_tolerance` | Comparar common/lost; no imputar; si el set queda vacío, `NO_EJECUTABLE` |
| C1 | `C1_admissible` | Combinación válida; `or_retracement_pct=0.382` intacto; `retest_depth=1.0` intacto |
| C2 | `C2_admissible` | Combinación válida; `require_recovery_close=true` intacto; comparar timing y precio |
| D1 | `D1_comparability` | No es diferencia efectiva; `simulated` no es comparable; excluido del ranking |
| D2 | `D2_invariance` | Ledger idéntico salvo timestamps; si cambia el P&L, `ANULA` |

## 6. Coste

### 6.1 Coste experimental

| Brazo | Corridas nuevas | Regímenes | Modo | Nivel |
|---|---:|---:|---|---|
| A0 | 0 | 2 | Reuso de L\*/T | Nulo |
| A1 | 1 (+ estática ya hecha) | 2 | Derivación + replay | Bajo |
| A2 | 1 | 2 | Proxy T + replay exacto | Medio-bajo |
| B1 | 1 | 2 | Replay | Medio |
| B2 | 1 | 2 | Replay | Medio |
| B3 | 1 | 2 | Replay | Medio |
| C1 | 1 | 2 | Replay | Alto |
| C2 | 1 | 2 | Replay | Alto |
| D1 | 0 | 0 | Control | Nulo |
| D2 | 0 | 0 | Control | Nulo |

**Total:** 5 replays obligatorios (B1–B3, C1–C2) × 2 costes = **10 corridas**. Si se confirman A1 y A2 con replay exacto, **14 corridas** (7 brazos × 2). A0 reutiliza el ledger; D1/D2 no corren. El coste de multiplicidad es **20 comparaciones**; no hay promoción por p.

### 6.2 Coste de ejecución

- 1× y 2×; comisión 0,62/lado; slippage 1 tick; `next_open`.
- El coste 2× no es un escenario de “más comisiones”: es el mismo modelo con el doble de coste, para ver si el signo sobrevive.
- `signal_price` solo se usa para reconciliar la DB viva; no entra en el ranking.

## 7. Evidencia ya disponible

| Referencia | 1× | 2× | Lectura |
|---|---:|---:|---|
| **L\*** (viva con `next_open`) | 63 ops; **−806,24**; DD 2.676,36; PF 0,908 | 63 ops; **−1.192,48**; DD 2.873,22 | Base ejecutable; negativa en ambos costes |
| **C** (original ajustada) | 37 fills; **+670,14**; DD 1.967,82; PF 1,135 | — | Crudo 38 = 661,44; excluye 1 no-fill (2026-05-26, −8,70) |
| **P1-F** (250 fijos/cap 2) | **+510,62**; DD 1.492,80 | +266,74 | No es una de las 10; no se atribuye a `max_contracts` |
| **Cap 5 estático** | **−621,06**; DD 2.521,90; Δ +185,18 | −991,62; DD 2.709,80; Δ +200,86 | Solo sizing; R y RDD_R no cambian |
| **T/tp30** (TP3 sobre entrada viva) | 65 ops; 7 no-fills; 8,147 R; RDD 0,852; 1.091,40 USD 250; OOS **−5,816 R** | 65 ops; 7 no-fills; 6,352 R; RDD 0,627; 848,30 USD 250; OOS −6,180 R | In-sample positivo, OOS negativo; 2 IDs pasan a fillable |

### 7.1 Lo que ya se puede afirmar

- **La regresión de fill es el hecho dominante.** La DB muestra 4.883,88, pero 9/72 fills nunca fueron ejecutables y aportan 4.028,88 al modelo `signal_price`. A `next_open`, los 72 dejan 1.481,62; los 63 ejecutables, −806,24.
- **El cap 5 no es el arreglo del sizing.** Solo 5 trades ejecutables usan >5 contratos; caparlos recupera +185,18 (1×), no +1.316,86. La diferencia entre ambos números es la política P1-F (250 fijos/cap 2), que no es una de las 10 diferencias.
- **TP3 no es una mejora robusta.** Mejora el punto in-sample, pero el OOS es −5,816 R; además cambia la fillability (65 vs 63). No se promueve por este proxy.
- **El cap de stop tiene signo contradictorio.** En la DB los >200 dejan +1.710,92; en el set ejecutable dejan −883,60. Cualquier conclusión 300 vs 200 sin replay es prematura.
- **Reference y trigger no son dos perillas independientes.** En las 32 señales comunes, el precio empeora −3.422,00 y la selección aporta +1.266,34; el neto combinado sigue negativo. C1 y C2 son single-key de config, pero no de canal.
- **Los dos controles no son estrategia.** `feed.provider` es un artefacto default/perfil; `replay_speed` solo cambia tiempo de pared. Si alguno mueve el P&L, el problema es el harness.

### 7.2 Los 2 IDs que pasan a fillable con TP3

```
2025-08-14-long-1755181800
2025-11-11-short-1762874100
```

Los 7 no-fills que persisten con TP3 son:

```
2025-01-24-short-1737731700
2025-02-13-long-1739459700
2025-06-24-long-1750775400
2025-08-26-long-1756217700
2026-04-16-long-1776351600
2026-05-14-long-1778769000
2026-05-26-long-1779804000
```

`A2_fillability` exige reconciliar estos conjuntos antes de usar T/tp30 como evidencia.

## 8. Interacciones y seguimientos

| Par | Por qué | Seguimiento |
|---|---|---|
| **C1 × C2** | Reference y trigger cambian precio, timing y selección a la vez | 2×2 reference × trigger si ambos son materiales |
| **B1 × A1** | El cap de stop cambia stop, qty y elegibilidad; el cap de contratos es condicional al set que sobrevive | Reportar A1 condicionado a stop ≤200 y el neto de las señales perdidas |
| **A2 × A0** | TP3 alarga la salida y hace fillable 2 entradas que con TP2 no lo eran | Reconciliar 9 vs 7 no-fills; correr L\*+TP3 con `next_open` |
| **B2 × B3** | Ambos son selección; pueden sustituirse o solaparse | 2×2 validity × tolerance si ambos son materiales |
| **A1 × P1-F** | A1 es cap 5 con 1 % equity; P1-F es 250 fijos/cap 2 | No atribuir el +1.316,86 de P1-F al cap 5; P1-F va como política separada |

## 9. Protocolo de decisión

1. **A0 primero.** Si no reconcilia, no se ejecuta el resto.
2. **Brazos de estrategia:** A1–A8; 1× y 2×; `next_open`; métricas del contrato.
3. **Ningún brazo se promueve por esta matriz.** Es in-sample, con 20 comparaciones y múltiples interacciones.
4. **Un brazo solo pasa a candidato** si: el efecto es material, el mecanismo es causal, el OOS no es negativo, el DD es aceptable y el resultado sobrevive a 2×.
5. **Cualquier candidato exige un forward pre-registrado** con el mismo modelo de fill, 1×/2×, y gates de DD/OOS. No se toca el 8765.
6. **La matriz no decide** entre C y L; mide qué claves explican la diferencia. La decisión de estrategia sigue siendo del pre-registro y del forward.

## 10. Lo que no se tocó

- No se consultó el 8765 por HTTP.
- No se abrió `profiles/live_8765/yedbot.db` ni `data/yedbot.db`.
- No se escribió ninguna config; `profiles/live_8765/config.json` conserva su SHA-256 `1b981d24…f945f81c`.
- No se leyó `data/bars.csv` ni H1; no se usó la ventana de 742.
- No se ejecutó forward, replay, backtest ni paper.
- No se modificó el pre-registro locked ni su lock.
- No hay commit.

## 11. Archivos y verificación

- `reports/ablacion_10_diferencias_20261129/MATRIZ_ABLACION_10_DIFERENCIAS_20261129.md` — este informe.
- `reports/ablacion_10_diferencias_20261129/matriz_ablacion_10_diferencias_20261129.json` — especificación machine-readable de los 10 brazos, patches, métricas, gates y coste.
- `reports/ablacion_10_diferencias_20261129/verify_matriz_ablacion_20261129.py` — verificador read-only.

**Verificación:** `verify_exit=0`, `ok=true`. Comprueba:

- 10 brazos, orden 1–10, claves únicas.
- 9 diferencias efectivas C vs L; `feed.provider` es control, no diferencia efectiva.
- 1 regresión, 7 materiales, 2 inocuas; 8 claves de estrategia.
- Cada brazo cambia exactamente una hoja; A0 desde `L_raw`, A1–A8/D2 desde `L*`.
- `C` reconstruida desde el perfil + 150/12; 37 fills, 670,14, DD 1.967,82, PF 1,135; crudo 38 = 661,44.
- `L*` 63 ops, −806,24, DD 2.676,36, PF 0,908; 2× −1.192,48, DD 2.873,22.
- Cap 5 estático: −621,06/DD 2.521,90 (1×), −991,62/DD 2.709,80 (2×); 5 trades afectados.
- 9 no-fills de L, 7 de T, 2 IDs que pasan a fillable.
- Restricciones: sin 8765, sin DB, sin H1, sin 742, sin ejecución, sin commit.

## 12. Siguiente paso

Si se autoriza la fase de medición, el orden mínimo es:

1. **A0** — reuso y reconciliación (0 corridas).
2. **B1, B2, B3** — 1 replay × 2 cada uno (6 corridas).
3. **C1, C2** — 1 replay × 2 cada uno (4 corridas).
4. **A1, A2** — confirmación exacta si la cota estática o el proxy T no bastan (4 corridas).

No se empieza ninguna corrida en este acto. La matriz queda como especificación verificada, no como resultado.
