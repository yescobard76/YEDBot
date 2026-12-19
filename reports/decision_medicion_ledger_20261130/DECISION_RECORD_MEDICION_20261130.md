# Decision record de medición — ledger ejecutable del 8765

**Run:** `DECISION-MEDICION-8765-20261130` · **Schema:** `decision-medicion-8765-20261130-v1`  
**Fecha:** 2026-11-30 · **Estado:** `proposed_for_ratification` · **Effective:** `false` · **Can execute:** `false`  
**Naturaleza:** solo lectura de artefactos ya capturados. No se consultó el 8765 por HTTP, no se abrió su SQLite, no se escribió config/DB, no se ejecutó forward/replay/backtest/paper y no se hizo commit. No se reescribió ni borró ningún artefacto previo. Se añadió un fixture sintético de contrato de 2 sesiones y su evidencia; **no es un ledger ni contiene P&L histórico real**.  
**Validación del contrato:** `jsonschema 4.26.0`, Draft 2020-12; C1–C4 en §4.1.

---

## 0. Decisión en una frase

**Para medir la config manual, el fill primario es `next_open`; de las 72 señales se conservan las 72, 63 son ejecutables y 9 son no-fills con PnL primario 0. El resultado primario es −806,24 USD, no +4.883,88. `signal_price` queda solo como contabilidad, nunca como base de promoción.**

Este documento no decide si la manual es rentable —la evidencia ya dice que no está demostrada— ni autoriza un forward. Decide **cómo se mide** y deja explícito qué falta por decidir.

---

## 1. Autoridad y universo

| Elemento | Valor | Fuente |
|---|---|---|
| Baseline económico | **R3 2026-11-26** | `reports/cierre_nucleo_8765_20261130/CIERRE_NUCLEO_8765_20261130.md` |
| Autoridad de parámetros | lock **2026-11-20**, protocolo 1.2 | `docs/protocolo_backtest.lock.json` (SHA-256 `55d89872804ea091c31291cad04d4bdc49d4558aa8e60455ff7d6d1e179f353c`) |
| Original | 5 contratos; SL 200; validez 150; retest 12; TP 3R; `or_mid`/`close`; `next_open` | lock + R3 |
| Manual viva | 8 contratos; SL 300; validez 210; retest 24; TP 2R; `or_retracement`/`touch`; `signal_price` | `profiles/live_8765/config.json` (SHA-256 `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`) |
| Muestra | W1–W6, **362 sesiones**, `2025-01-10..2026-06-30` | `reports/backtest/_windows.py` + auditoría |
| Señales manuales | **72** | `fill_audit_8765_20261126.json` |
| Fills ejecutables | **63** | ídem |
| No-fills | **9** | ídem; 9/9 take-profit |
| Contabilidad live | **+4.883,88**, fees 295,12, DD 1.330,82, 238 contratos | `/api/stats` ya capturado |
| Contabilidad ejecutable | **−806,24**, fees 218,24, DD 2.676,36, PF 0,908, 176 contratos | fase 0 L `next_open` + no-fill overlay |

**Regla de autoridad:** el lock fija parámetros; R3 fija el PnL original. No se mezcla el lock (raw) con R3 (adjusted) ni se rerun para “arreglar” la comparación.

---

## 2. Decisiones de medición

Estas son las decisiones que el ledger debe implementar **si este borrador se ratifica**. No son una promoción ni una autorización forward.

| ID | Tema | Decisión | Evidencia / consecuencia | Estado |
|---|---|---|---|---|
| **D1** | Unidad de análisis | **Una fila por señal**, no por fill ni por día. Universo = 72 señales; se conservan las 9 no-fill. `signal_id` es la clave; `trade_id = L-<signal_id>`. | Permite conciliar 72/63/9 sin borrar señales fallidas. | Decidido para el ledger |
| **D2** | Fill primario | **`next_open`**: fila L de fase 0, `model=next_open`, `fill_price_1x = open + dir × 1 tick` y `fill_price_2x = open + dir × 2 ticks`. El estado final no es el `is_fill` de fase 0: se **sobrescribe** con el grupo del `fill_audit`. | Reproduce 72 fills modelados y 63 ejecutables; `signal_price` no es fill. | Decidido para el ledger |
| **D3** | No-fill | **`never_fillable_before_exit` = 9 IDs**. `pnl_primary = 0`, `fees_primary = 0`, `qty_primary = 0`; no se imputa, no se convierte en trade, no se elimina la sesión. Se conserva el contrafactual como diagnóstico. | 9/72; +4.028,88 live y 2.287,86 `next_open` quedan fuera del primario. | Decidido para el ledger |
| **D4** | `fillable_later` | **Se mantienen en el primario** (14 filas), porque el modelo primario es entrada a mercado en `next_open`; se marcan `late_fillable=true`. La sensibilidad *strict-touch* (solo 49 que tocan en la vela de entrada) es un diagnóstico separado, **no** el primario. | Evita cambiar el denominador 63 sin declararlo; el 63 es el estándar de la auditoría. | Decidido; sensibilidad pendiente |
| **D5** | Costes | **1×:** 0,62 USD/contrato/lado + 1 tick de entrada y salida. **2×:** 1,24 USD/lado + 2 ticks. Misma cantidad en 1× y 2×; el 2× no se redimensiona. | Coste congelado en `COST-1X2X-20261129`; fees 1× = 1,24 × qty; 2× = 2,48 × qty. | Decidido para el ledger |
| **D6** | MOC | **Histórico:** 0 ticks, porque es el ledger que produce −806,24 y no se reescribe. **Sensibilidad y forward:** 1 tick en 1× y 2 en 2×, reportados como overlay separado. La inclusión de MOC en el gate de promoción **sigue pendiente**. | El legacy no paga MOC; el modelo congelado sí. No se mezclan. | Decidido para reconciliación; pendiente para promoción |
| **D7** | 2× | **Overlay determinista de coste** sobre las mismas señales y qty; no es una muestra independiente. Se usa la fila L 2× de fase 0 para reconciliar y el overlay para explicar. La excepción histórica de qty `T 2025-09-03-long-1756909800` (2→1) se reporta; **no se normaliza** en los totales. | 2× lleva 212 contratos en L; no se re-dimensiona. | Decidido para el ledger |
| **D8** | Drawdown | **DD realizado:** ordenar por `exit_ts`, acumular `net_primary`, calcular pico a valle. Sin MTM intratrade, sin anualizar. Mismo cálculo para 1× y 2×. | Reproduce exactamente 2.676,36 (L 1×), 2.873,22 (L 2×) y 1.967,82 (C). | Decidido para el ledger |
| **D9** | Bases de PnL | Cuatro bases separadas y etiquetadas: **live_signal** 4.883,88; **harness_signal** 4.550,66; **next_open_all** 1.481,62; **primary** −806,24. No se suma ni se sustituye una por otra. | Evita el error de presentar 4.883,88 o 1.481,62 como ejecutable. | Decidido para el ledger |
| **D10** | Muestra | W1–W6 está **quemada**; H1 y 2024 **reservadas**; 742 **preparada, no ejecutada**; post-742 **solo un lock**. No se reutiliza una muestra como holdout. No se anualiza 362 sesiones. | Política del cierre y del lock `retr30`. | Decidido; asignación pendiente |
| **D11** | Estadística | Unidad = sesión; pareado por fecha; bootstrap por bloques de 20; 10.000 remuestras; semilla 20250102; p bilateral; IC95 %. N80 nominal; corrección familiar se reporta como diagnóstico, no como rescate. | Mismo marco que el pre-registro `retr30`. | Decidido para el ledger |
| **D12** | Gates de promoción | Δ1× > 0; **p bilateral < 0,05**; Δ2× > 0; **DD < 2.000** en 1× y 2×; no-fills 100 % conciliados, 0 imputados; 2× completo; N comprometido. PF y win rate son descriptivos, no gates primarios. | Un resultado que falla DD o p no se “arregla” con otro filtro. | Decidido; ratificación pendiente |
| **D13** | Control de cambios | Cualquier cambio de fill, coste, MOC, qty, ventana o semilla **después de ver resultados** crea una versión nueva; no se edita el ledger ni el lock en silencio. | Evita p-hacking por reescritura. | Decidido para el ledger |
| **D14** | Integridad | Este acto no consulta el 8765, no abre su DB, no ejecuta estrategia y no hace commit. El registro no es efectivo hasta ratificación del operador. | `http_8765=0`, `db_8765_opened=false`, `strategy_executed=false`. | Decidido |
| **D15** | Agregado de sesión | **Una fila por sesión activa**: 72 sesiones, una señal por sesión; 63 con fill y 9 no-trade. `session_id` = fecha ET; `net_1x/2x` suma de fills; los no-fill quedan con 0 y `no_trade=true`. | La suma de sesiones reproduce −806,24 / −1.192,48; las 9 no-trade no se eliminan. | Decidido para el ledger |

---

## 3. El puente numérico que el ledger debe reproducir

| Vista | Señales/fills | Neto | Fees | DD | Qty | Uso |
|---|---:|---:|---:|---:|---:|---|
| Cuenta paper viva, `signal_price` | 72/72 | **+4.883,88** | 295,12 | 1.330,82 | 238 | Contabilidad; **no promoción** |
| Harness, `signal_price` | 72/72 | **+4.550,66** | 267,84 | 1.330,82 | 216 | Reconciliación de sizing |
| Manual, `next_open`, todos | 72/72 | **+1.481,62** | 262,88 | 2.054,46 | 212 | Contrafactual; incluye 9 no-fills |
| **Manual, primario ejecutable** | **72/63** | **−806,24** | **218,24** | **2.676,36** | **176** | **Base de decisión** |
| Manual, primario 2× | 72/63 | **−1.192,48** | 436,48 | 2.873,22 | 176 | Robustez de coste |
| Original ejecutable | 38/37 | **+670,14** | 172,36 | 1.967,82 | — | Control |
| Original publicada | 38/38 | +661,44 | 178,56 | 1.967,82 | 144 | Control |

**Puente exacto:**

- `+4.883,88 − +4.550,66 = +333,22` → sizing/equity, no fill.
- `+4.550,66 − +1.481,62 = +3.069,04` → fill `signal_price` vs `next_open`.
- `+1.481,62 − (−806,24) = +2.287,86` → impacto de los 9 no-fills en `next_open`.
- `+4.883,88 − (−806,24) = +5.690,12` = 333,22 + 3.069,04 + 2.287,86.

**No-fills:** 9/72, 38 contratos live, +4.028,88 a `signal_price`, 9/9 take-profit. En `next_open` su contrafactual es +2.287,86 (1×) y +2.207,22 (2×), 36 contratos. **Ninguno entra en el PnL primario.**

**Nivel sesión:** 72 sesiones activas, una señal por sesión; 63 con fill y 9 no-trade; suma exacta −806,24 (1×) / −1.192,48 (2×). Las 9 no-trade conservan su fila con neto 0 y su `no_fill_id`; no se borran ni se imputan.

---

## 4. Qué queda decidido

Para el ledger, y sujeto a ratificación:

1. **`next_open` es el fill primario** y `signal_price` solo contabilidad.
2. **72 filas, 63 fills ejecutables, 9 no-fills**; los no-fills aportan 0 y no se imputan.
3. **1×/2× con el mismo qty**, coste 0,62/1,24 por lado y 1/2 ticks; 2× no es muestra independiente.
4. **DD realizado por `exit_ts`**, sin MTM intratrade, con gate < 2.000.
5. **R3 + lock** como baseline; 362 sesiones in-sample; sin anualizar.
6. **W1–W6 quemada; H1/2024 reservadas; 742/post-742 no se tocan** sin asignación.
7. **Cuatro bases de PnL separadas** y trazables; no se mezclan.
8. **Ledger de sesión derivado**: 72 sesiones activas, 63 fill + 9 no-trade; suma = primario; no-trade con 0, no se elimina.
9. **Cambios post-resultado = nueva versión**, no edición silenciosa.

### 4.1 Validación del contrato

El schema no queda solo escrito: se validó con un validador real. **Estos checks no son T1–T24 y no cambian `checks_total=24`**; son la puerta de contrato previa al ledger.

| ID | Check | Resultado |
|---|---|---|
| **C1** | Schema contra meta-schema Draft 2020-12 | **PASS**; `Draft202012Validator.check_schema` sin errores |
| **C2** | Fixture positivo de 2 sesiones: 1 fill + 1 no-fill, 1×/2×, IDs canónicos | **PASS**, 0 errores; sumas sintéticas 10,00 / 8,00 |
| **C3** | Fixture negativo: `NO_FILL` con `fill_id` no nulo | **REJECT**, 1 error: `/trades/1/fill_id`, `const`, esperado `null` |
| **C4** | Guard de modo: `HISTORICAL` con 2 sesiones | **REJECT**; un fixture no puede pasar por el ledger de 72 |

- **Validador:** `jsonschema 4.26.0` sobre Python 3.12.10, Draft 2020-12, instalado en un venv temporal fuera del proyecto. No se añadió dependencia al proyecto.
- **Reproducción:** `python reports/decision_medicion_ledger_20261130/validate_ledger_contract_8765.py`.
- **Evidencia:** `reports/decision_medicion_ledger_20261130/contract_validation_8765_20261130.json`.
- **Modos:** `HISTORICAL` exige 72 trades/72 sesiones, 63 fills/9 no-fills y fija por `const` −806,24 / −1.192,48, fees 218,24/436,48 y DD 2.676,36/2.873,22. `FIXTURE` exige 2/2, 1 fill/1 no-fill y totales sintéticos; no sustituye al ledger.
- **Límite declarado:** JSON Schema no puede sumar arrays. La identidad `suma de sesiones = total` se verifica en T21 y §4.7, y en el chequeo semántico del fixture; el schema no fija una suma contradictoria, solo el total histórico esperado.

| Artefacto | SHA-256 |
|---|---|
| `ledger_schema_8765_20261130.json` | `67b57f02b6490a246e525dc43eab6f2d0fbb20d14317a495bf1da206f6731d6c` |
| `fixtures/ledger_fixture_positive_20261130.json` | `b4a066bc911f09e7f84ff7dbf71afdb3435dd036472eff8dd328d78693b01055` |
| `fixtures/ledger_fixture_negative_20261130.json` | `12cfee5f9c7de1c61121d854aae4ca0ac7fdbe8c244ada243b4b088a2a5e7a61` |
| `validate_ledger_contract_8765.py` | `cfca60356a873c11b78c6efbb133aaf3e9ffaa045530db7064f4417a9c58830a` |
| `contract_validation_8765_20261130.json` | `bcd0d6196dec738ba8dabd0da1e329f8faefe3e07fde1fec9eee32fc72137d1b` |

---

## 5. Qué sigue pendiente

| ID | Pendiente | Default actual | Bloquea | Qué falta |
|---|---|---|---|---|
| **P1** | **Fee all-in** | 0,62/lado es el fee del ledger, sin exchange/clearing/regulatoria | Promoción y live | Confirmar la fee schedule real del bróker; si falta, 1× es un suelo y el neto está subestimado |
| **P2** | **MOC definitivo** | Histórico 0; sensibilidad 1/2 ticks | Promoción | Decidir si MOC 1/2 entra en el gate o queda como overlay informativo |
| **P3** | **Slippage live** | 1 tick 1× / 2 ticks 2×; no calibrado | Live | Validación con paper broker; el `62/72` es una identidad de redondeo, no una distribución de mercado |
| **P4** | **DD y PF de promoción** | DD < 2.000; PF descriptivo | Promoción | Ratificar el gate y si PF ≥ 1,10 es exigible o solo diagnóstico |
| **P5** | **N80 y corrección familiar** | `retr30`: 1.287 nominal; 2.629 con corrección | Confirmación | Decidir si se exige el N80 corregido; el lock actual no basta en ese caso |
| **P6** | **Asignación post-742** | `retr30` es primera prioridad, pero no está asignado | Forward | Elegir un solo lock; el segundo queda `ANULA` por muestra compartida |
| **P7** | **Reinicio del 8765 / inicio forward** | Motor `stopped`; no se reinicia | Live/forward | Decisión separada del operador; no se deduce de este ledger |
| **P8** | **Strict-touch vs `next_open`** | Primario conserva los 14 `fillable_later` | Precisión metodológica | Si se quiere un primario “solo toque en la vela”, crear una sensibilidad nueva; no cambiar el 63 en silencio |

**Pendientes que no bloquean construir el ledger:** P1–P8 se pueden documentar; el ledger se puede construir en borrador con los defaults actuales. **P1, P2 y P4 bloquean cualquier promoción.**

---

## 6. Lo que este decision record no decide

- **No decide que la manual sea rentable.** La evidencia dice lo contrario: −806,24 ejecutable, IC95 % con cero y DD 2.676,36.
- **No decide que la original sea superior** en términos generales: +670,14 con 37 fills y DD 1.967,82; es el control, no una prueba de robustez.
- **No decide adoptar `retr30`, `p1_reset` ni `validity_240`.**
- **No decide un forward ni un reinicio del 8765.**
- **No decide la fee all-in, el MOC final ni el slippage live.**
- **No cambia ninguna config, DB, perfil o lock previo.**

---

## 7. Ratificación

- **Estado:** `proposed_for_ratification`.
- **Efectivo:** `false`.
- **Puede ejecutar:** `false`.
- **Firma del operador:** pendiente.
- **Alcance de la firma:** aceptar D1–D15 como política de medición; no autoriza forward, live ni cambio de config.
- **Si no se ratifica:** el ledger puede construirse solo como borrador y no puede usarse para promover.

**Fuentes principales:** `reports/cierre_nucleo_8765_20261130/CIERRE_NUCLEO_8765_20261130.md`; `reports/autoloop/fill_audit_8765_20261126.json`; `reports/autoloop/exec_v2_phase0_20261129/ledger_exec_v2_phase0.jsonl`; `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json`; `docs/protocolo_backtest.lock.json`.
