# Pre-registro de la base de riesgo de M2

**ID:** `M2-BASE-RIESGO-20261205-01`
**Estado:** BORRADOR — **no autoriza ejecución**
**Fecha:** 2026-12-05
**Firma requerida:** Yoanis Escobar Domínguez
**Sustituye a:** nada. **Sucede** a `M2-SIZING-20261205-01`, que permanece
**DETENIDO bajo el aborto A4**.

---

## 1. Objeto

Fijar **antes de cualquier nueva corrida** la base de cálculo del riesgo por
operación de la línea M2, para que el mismo resultado no pueda declararse PASA
o FALLA cambiando el denominador.

Este documento **no reabre** `M2-SIZING-20261205-01`, **no re-puntúa** su E4 y
**no autoriza** ninguna corrida, backtest, forward ni cambio de config. Su
único efecto es definir la regla que regirá la próxima corrida autorizada.

## 2. Estado congelado

- **M2:** detenido por A4. E4 falló con la base pre-registrada (capital
  inicial): máximo **1,0380 %**, **4 operaciones > 1 %**. No se cambia el
  umbral ni se re-clasifica el resultado con otra base.
- **Config viva:** `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
  Sin cambios.
- **Proceso 8765:** PID 16016, intacto. No se reinicia, no se le llama, no se
  toca su DB ni su API.
- **Línea 0,22 (15m y 1h):** cerrada por
  `CLOSED_ECONOMIC_NEGATIVE + RECONSTRUCTION_NOT_EXECUTED_V4` y NO-GO OOS. No se
  reejecuta ni se traslada el floor de 1h a 15m.
- **W5–W6:** en cuarentena. No se usan como validación.

## 3. Definiciones

Sea cada operación `t` de un brazo:

| Símbolo | Definición |
|---|---|
| `initial` | `risk.initial_capital` = 25.000,00 USD de la config viva |
| `equity_prev(t)` | `initial + Σ pnl` de los trades cerrados **antes** del fill de `t` (sin look-ahead) |
| `risk_amount(t)` | `qty × |fill_eff − stop| / tick_size × tick_value`, redondeado a centavos |
| `r_init(t)` | `risk_amount(t) / initial` |
| `r_eq(t)` | `risk_amount(t) / equity_prev(t)` |

`equity_prev` es exactamente la equity que usa el motor al dimensionar: en
backtest, `initial + Σ closed_trades.pnl`; en paper/live, la equity de la
cuenta (`equity_source`). No se recalcula con la equity de cierre del trade ni
con la equity final de la corrida.

## 4. Base fijada: doble, no alternativa

Se fijan **dos bases obligatorias** y se reportan juntas:

1. **Base económica — `equity_prev`:** el 1 % se mide sobre la equity realmente
   arriesgable en el momento de entrar. Es la definición de
   `risk_per_trade_pct` y la que implementa el motor.
2. **Base absoluta — `initial`:** el mismo 1 % se mide sobre el capital
   inicial, para que el crecimiento de la equity no diluya el riesgo absoluto
   ni oculte un dimensionamiento agresivo.

**Un trade es elegible solo si cumple ambas.** No se elige la base que conviene
al resultado: la que falla manda. El umbral sigue siendo **1,00 %** en las dos;
este documento **no mueve ningún umbral**.

Tolerancia: se compara el `risk_amount` reportado (centavos) contra
`0,01 × base`; un trade exactamente en 1,00 % pasa; se cuenta como violación
todo valor `> 1,00 % + 1e-9`.

## 5. Evidencia congelada (referencia, no re-puntuación)

| Brazo | n | Neto | DD | Peor | máx `r_init` | ops > 1 % init | máx `r_eq` | ops > 1 % eq |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C0_1x | 55 | 2.149,62 | 2.054,46 | −456,72 | 2,6248 % | 19 | 2,6052 % | 19 |
| M2_1x | 55 | 2.894,92 | 1.787,62 | −266,20 | **1,0380 %** | **4** | **0,9820 %** | **0** |
| C3M2_1x | 37 | 2.567,98 | 1.689,02 | −243,48 | 1,0380 % | 2 | 0,9545 % | 0 |
| M2_2x (estrés) | 55 | 1.794,74 | 2.718,28 | — | 1,0440 % | 5 | 0,9944 % | 0 |

Lectura: M2 **pasa** la base económica y **falla** la absoluta. Por eso A4 se
mantiene. La tabla no se usa para declarar un nuevo veredicto.

## 6. Gates de la próxima corrida autorizada

Todos son obligatorios. Un solo fallo aborta.

| Gate | Criterio |
|---|---|
| **G0 Precondiciones** | Autorización firmada; hash de config y de dataset fijados; 8765/DB/API/holdout intactos; M1 no ejecutado; W5–W6 en cuarentena |
| **G1 Reproducción** | C0 = 55 trades / 2.149,62 / peor −456,72 / DD 2.054,46; M2 = 55 / 2.894,92 / −266,20 / 1.787,62; trade a trade contra el JSON sellado |
| **G2 Base equity** | `máx r_eq ≤ 1,00 %` y `0` operaciones `> 1,00 %` |
| **G3 Base inicial** | `máx r_init ≤ 1,00 %` y `0` operaciones `> 1,00 %` |
| **G4 No degradar el control** | Peor pérdida ≥ −456,72 y DD ≤ 2.054,46 (W1–W4) |
| **G5 Integridad E6** | `0` cancelaciones no registradas y `0` sustituciones no auditadas |
| **G6 Artefactos** | Ledger completo, atribución M2 cerrada y SHA-256 de todos los artefactos |

Resultado sobre la evidencia actual: **G2 PASA, G3 FALLA**. La línea queda
donde está.

## 7. Criterios de aborto

| Aborto | Disparador |
|---|---|
| **A0** | Sin autorización firmada o con hash distinto al de este documento |
| **A1** | G1 no reproduce el control o el brazo trade a trade |
| **A2** | Cambia el hash de config/dataset, la semilla o el motor |
| **A3** | Se toca el 8765, su DB, su API o el holdout |
| **A4** | Falla G2 o G3: la línea se detiene y no se re-basa para rescatarla |
| **A5** | Sizing en paper/live sin `equity_source` real, o con equity ≤ 0 / no finita: el motor lanza y no dimensiona |
| **A6** | Se cambia el denominador, el umbral o el horizonte después de ver resultados |
| **A7** | Artefactos incompletos o ledger descuadrado |

Un aborto invalida la corrida completa; no se reutilizan brazos parciales.

## 8. Condición de levantamiento

Solo un **pre-registro nuevo y firmado** que incluya un cambio de sizing capaz
de pasar **G2 y G3 a la vez** en una corrida autorizada. `M2-SIZING-20261205-01`
no se reabre y su E4 no se re-puntúa. Sin forward ni promoción a producción.

## 9. Blindaje de código

`ExecutionEngine` rechaza `risk.size_at_fill` en `paper`/`live` si no recibe
`equity_source` (`ValueError` al construir). En ejecución, una fuente ausente,
≤ 0 o no finita lanza `RuntimeError` antes de calcular qty. El motor vivo
(`Engine`) pasa la equity de la cuenta restaurada de la DB, no la de la sesión.
En `backtest` se conserva `initial + Σ closed_trades.pnl`, que es la equity
autoritativa de la simulación.

## 10. No ejecución y firma

Este documento **no se ha ejecutado**: no hay corrida, ni backtest, ni forward,
ni cambio de config, ni llamada al 8765. Su único registro es este archivo y su
hash en `SHA256SUMS`.

Firma: ______________________________  Fecha: __________

Yoanis Escobar Domínguez
