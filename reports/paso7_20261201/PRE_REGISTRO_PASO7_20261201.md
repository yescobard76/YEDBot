# Paso 7 — pre-registro de la matriz 2×2×2 y del factorial 2⁵

**Fecha:** 2026-12-01  
**Estado:** diseño congelado antes de la corrida; el informe de resultados es un archivo separado.  
**Alcance:** solo `data/bars.csv` (W1–W6, 2025-01-10 → 2026-06-30), configuración viva leída en modo lectura y simulación en memoria. **No** se usa H1, la ventana de 742, 2024, burn-in, la DB del 8765 ni HTTP contra el 8765. No se escribe configuración, no se reinicia el proceso y no hay commit.

> El plan conversacional no tenía un documento localizado llamado “paso 7”. Esta es su especificación operativa: conserva las dos piezas pedidas —matriz de fill × tamaño × reglas y factorial de las cinco reglas— y fija los niveles con la evidencia ya congelada del proyecto. No se añaden variantes después de ver resultados.

---

## 1. Preguntas

1. **Matriz 2×2×2:** ¿cuánto del resultado depende del modelo de fill, de la política de tamaño y del bundle de reglas, y cómo interactúan?
2. **Factorial 2⁵:** ¿qué efecto tienen SL, TP, retracement, retest y validez, y sus interacciones, sobre el edge por contrato?
3. **Costes:** ¿qué múltiplo de coste soporta cada celda antes de que el neto sea cero, y qué sobrevive a coste 2×?

## 2. Datos, ventanas y convención

| Elemento | Valor |
|---|---|
| Dataset | `data/bars.csv`, serie ajustada, rolls excluidos, 151.530 velas 1m |
| Ventanas | W1–W6 canónicas de `reports/backtest/_windows.py` |
| Sesiones | 54 + 61 + 63 + 63 + 60 + 61 = **362** |
| Capital | 25.000 USD por ventana; se concatenan operaciones para métricas |
| Coste primario | 0,62 USD/lado + 1 tick por lado; ida y vuelta = **2,24 USD/contrato** |
| Coste 2× | 1,24 USD/lado + 2 ticks por lado; ida y vuelta = **4,48 USD/contrato** |
| Holdout | **No se abre**; ninguna sesión desde 2026-07-01 |
| qty de aislamiento | **1 contrato** en la corrida base; el tamaño se aplica después |

La corrida base se hace a `max_contracts=1` para que el tamaño no contamine la señal ni el fill. El P&L por contrato es `pnl_base / qty_base`; las comisiones y el slippage son lineales por contrato. La reconstrucción del sizing usa la misma regla que `RiskManager.evaluate`: `stop_ticks = abs(signal.entry_price - stop) / 0,25`, **sin redondear**; no se usa `meta.stop_ticks` (redondeado a 0,1 tick). Se valida contra los dos ledgers publicados: `next_open` (72 ops, 1.481,62 USD, DD 2.054,46) y `signal_price` (72 ops, 4.550,66 USD, DD 1.330,82), con **0 diferencias de qty y 0 de PnL** en ambos.

## 3. Matriz 2×2×2

### 3.1 Ejes y niveles

| Eje | Nivel 0 | Nivel 1 |
|---|---|---|
| **Fill** | `signal_price` (modelo vivo) | `next_open` (modelo ejecutable primario) |
| **Tamaño** | dinámico: `floor(equity × 1 % / (stop_ticks × 0,50))`, cap 8 | fijo: `max(1, min(2, floor(250 / (stop_ticks × 0,50))))` |

`stop_ticks` es la distancia exacta `abs(signal.entry_price - stop) / 0,25`; el redondeo de `meta.stop_ticks` no interviene en el sizing.
| **Reglas** | vivas: SL 300, TP 2,0, retr 0,382, retest 24, validez 210, `or_retracement`/`touch` | bundle original: SL 200, TP 3,0, retest 12, validez 150, `or_mid`/`close`; retr 0,382 inerte |

Las ocho celdas son el producto completo. El tamaño fijo usa **250 USD = 1 % del capital inicial de 25.000**, no 1 % del equity corriente. La celda dinámica es la regla viva (1 % del equity, cap 8); no es P1-F.

### 3.2 Métrica y controles

- Métrica primaria: **neto USD** de las ocho celdas.
- Secundarias: DD, PF, trades, fees, RDD, neto 2×, múltiplo de coste de equilibrio y tasa de fill factible en `signal_price`.
- Efectos: principales de fill, tamaño y reglas; tres interacciones de dos vías; una de tres vías. Bootstrap de bloques por sesión (20 sesiones, 10.000 réplicas, semilla 20261201) y corrección Holm/BH sobre 7 efectos.
- Control 1: la celda manual/`next_open`/dinámica debe reproducir **72 ops, 1.481,62 USD, DD 2.054,46, PF 1,17** del lock repreciado.
- Control 2: la celda original/`next_open`/qty=1 debe reproducir **38 ops y 378,88 USD por contrato** de `_fresh_original_1x.json` (661,44 / 144 contratos).
- La celda `signal_price` reporta además cuántos fills eran factibles en la vela de entrada; no se imputan no-fills.

## 4. Factorial completo 2⁵

### 4.1 Factores y niveles

| Factor | Nivel 0 (vivo) | Nivel 1 (alternativo) |
|---|---:|---:|
| SL (`risk.max_sl_ticks`) | 300 | 200 |
| TP (`strategy.tp_rr`) | 2,0 | 3,0 |
| Retracement (`strategy.or_retracement_pct`) | 0,382 | 0,30 |
| Retest (`strategy.retest_tolerance_ticks`) | 24 | 12 |
| Validez (`strategy.setup_validity_minutes`) | 210 | 150 |

**32 celdas completas**, no fraccionales. Fijos: `entry_reference=or_retracement`, `entry_trigger=touch`, `fill_model=next_open`, `max_contracts=1`, coste 1×. Así el factorial mide el edge por contrato y no mezcla el eje de fill ni el de tamaño, que ya están en la matriz.

### 4.2 Métricas y efectos

- Primaria: **neto USD por contrato**.
- Secundaria: R media por operación, PF, DD, win rate, expectativa, neto 2× y múltiplo de coste de equilibrio.
- Efectos: los **31 contrastes ortogonales** (5 principales, 10 de dos vías, 10 de tres vías, 5 de cuatro vías y 1 de cinco vías), con codificación ±1 y coeficiente `producto de signos / 16`.
- Incertidumbre: bootstrap de bloques por sesión sobre el neto pareado, 10.000 réplicas, bloque 20, semilla 20261201. Holm/BH sobre los 31 efectos. Los p son percentiles, no exactos.
- Robustez: signo del efecto en cada una de las 6 ventanas y concentración top-3.
- No se declara ganador por el mejor neto: se reportan también el neto 2×, el múltiplo de coste y la consistencia por ventana.

## 5. Break-even de costes

Para cada celda:

- `coste_1x = Σ qty × 2,24`.
- `gross_pre_coste = Σ (pnl_1x + qty × 2,24)`.
- `k = gross_pre_coste / coste_1x` es el múltiplo de coste que deja el neto en **cero**.
- `k > 1`: el neto positivo soporta un encarecimiento de `(k−1)×100 %`.
- `k ≤ 1`: el neto no soporta el coste actual; no hay colchón.
- `neto_2x = gross_pre_coste − 2 × coste_1x`, con la ruta de qty de 1×. Para la matriz dinámica se reporta además el 2× con qty reoptimizada, como estrés separado.

## 6. Regla de lectura

- La matriz no promociona una celda: descompone el resultado vivo y muestra qué parte es fill, tamaño o reglas.
- El factorial no promociona un nivel por tener el mejor neto: exige efecto positivo, coste 2× positivo, consistencia y corrección por multiplicidad.
- Cualquier celda con neto 2× ≤ 0 o `k ≤ 1` se marca como **no robusta a costes**.
- Los resultados son in-sample W1–W6. No son forward, no son una prueba de superioridad y no autorizan a tocar el 8765.

## 7. Hashes de referencia

| Artefacto | SHA-256 |
|---|---|
| `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c` |
| `data/bars.csv` | `1cc455e937e6cf2fad201bec95c78774b4028f012311b7a66ecedbad03f0af8a` |
| `reports/autoloop/_fresh_original_1x.json` | `c6092b31233dc67dc0195c65439de6d8701af66fe7b456dd9b26c0fb4708767b` |
| `reports/reprice_fill_audit_20261201/improvements_raw_20261201.json` | `a2950000de9e3eed408065e47499d262226568f9a38bee99921db5eb785f5112` |
