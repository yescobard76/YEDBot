# Pre-registro — estrategia BTCUSDT perp direccional

**Fecha:** 2026-12-08 · **Instrumento:** BTCUSDT USDⓈ-M perpetual (Binance) · **Naturaleza:** estudio independiente; no toca el bot MNQ del puerto 8765.

## 0. Respuestas del usuario y decisiones delegadas

- Instrumento/venue: **BTCUSDT perp, Binance**.
- Señal y entrada: el usuario delegó los timeframes. Se eligen **4H tendencia, 1H señal, 15m ejecución**.
- Entrada: no se seleccionó un estilo; se fija **ruptura Donchian a mercado** como baseline, para que la comparación sea reproducible y sin supuestos de fills limit.
- Salida/stop: no se seleccionó; se fija **stop ATR y TP fijo** como baseline.
- Tamaño: **notional fijo 10.000 USDT**, una posición, sin compounding, 1×.
- Estructura: **solo perp direccional**, largo y corto.

## 1. Datos y ventanas

- Klines 15m de `data.binance.vision`, USDⓈ-M `BTCUSDT`, 2021-10-01 → 2026-11-30 UTC. El warmup 2021-10..2021-12 no se evalúa.
- Funding real de 8h: `data/carry/funding_btcusdt_8h_2022_2026.csv` (2022-01-01 → 2026-11-30).
- Desarrollo: **2022-01-01 → 2023-12-31** (24 meses).
- Validación: **2024-01-01 → 2024-12-31** (12 meses).
- OOS: **2025-01-01 → 2026-11-30** (23 meses), no usado para elegir.
- Reloj: las señales 1H y 4H solo se usan cuando su vela ha cerrado; la entrada se ejecuta en el **siguiente open de 15m**. No hay look-ahead.

## 2. Baseline congelada

- **Tendencia 4H:** EMA50 > EMA200 para largo; EMA50 < EMA200 para corto, con la última vela 4H cerrada.
- **Señal 1H:** cierre > máximo de las 20 velas 1H previas (largo) o < mínimo de las 20 previas (corto).
- **Entrada:** market en el siguiente open 15m tras el cierre 1H; slippage 2 pb.
- **Stop:** 1,5 × ATR14(1H) desde el fill; **target 3R**; **time stop 72h**.
- **Gestión:** una posición; sin pyramiding; sin reentrada en la misma barra; stop-first si una vela 15m toca stop y target.
- **Costes:** taker 5 pb por lado; slippage 2 pb por lado; funding real en cada timestamp 8h mientras la posición esté abierta.
- **Tamaño:** qty = 10.000 / precio de entrada; el PnL se mide en USD y como retorno sobre 10.000. Sin interés sobre el colateral.

## 3. Variantes pre-registradas (una sola hipótesis por variante)

| ID | Cambio respecto a baseline | Hipótesis |
|---|---|---|
| `no_trend` | sin filtro EMA 4H | ¿El filtro de tendencia aporta o solo recorta? |
| `donchian55` | Donchian 55 en 1H | ¿Una ruptura más lenta mejora la señal? |
| `buffer10bp` | cierre debe superar el nivel por 0,10% | ¿Se evitan falsas rupturas? |
| `atr10` | stop 1,0 ATR | ¿Un stop más ajustado mejora R? |
| `atr20` | stop 2,0 ATR | ¿Un stop más ancho sobrevive al ruido? |
| `tp2` | target 2R | ¿Asegura más y compensa la menor cola? |
| `tp4` | target 4R | ¿La cola paga el menor win rate? |
| `time24` | time stop 24h | ¿El edge es de corto plazo? |
| `time120` | time stop 120h | ¿El edge necesita más tiempo? |
| `be1r` | al alcanzar +1R, stop a breakeven; TP3 | ¿Protege sin matar la cola? |
| `trail2r` | al alcanzar +2R, trailing 1,5 ATR; sin TP fijo | ¿El trailing captura tendencias? |
| `vol_filter` | ATR/close 1H entre 0,25% y 4,0% | ¿Evita regímenes muertos/explosivos? |
| `weekday` | solo entradas lun–vie UTC | ¿El fin de semana tiene peor microestructura? |
| `funding_filter` | no largo si funding > +0,03%/8h; no corto si < −0,03% | ¿Evita pagar el lado crowded? |
| `ema_slope` | pendiente EMA50 4H de 3 velas alineada | ¿La dirección de la tendencia importa además del cruce? |
| `long_only` | solo largos | ¿El short aporta o destruye? |
| `combo_vol_slope` | `vol_filter` + `ema_slope` | ¿La combinación de régimen y pendiente es más robusta? |

No se prueban combinaciones adicionales ni se optimizan parámetros continuos. Cualquier resultado se etiqueta como exploratorio.

## 4. Regla de selección y promoción

1. En **desarrollo**, se corre baseline y todas las variantes. Se reportan todas, sin seleccionar por el mejor número.
2. Pasan a **validación** las variantes con: neto > baseline, PF ≥ 1,10, ≥ 30 operaciones y Max DD ≤ 1,25× el DD del baseline.
3. En **validación**, se elige como máximo **una** mejora: mayor neto entre las que mantienen PF ≥ 1,10, ≥ 25 operaciones y DD ≤ 1,25× baseline. Las demás quedan como evidencia, no como recomendación.
4. La elegida se evalúa **una vez** en OOS. Solo se promociona si OOS neto > 0, PF ≥ 1,10 y DD ≤ 20% del notional. Si falla, el veredicto es **NO-GO** y no se cambia nada.
5. Si el baseline ya es negativo en validación, no se promociona ninguna variante por el mero hecho de ser menos negativa; se reporta como no viable.

## 5. Métricas

- Operaciones, neto USD, retorno sobre 10k, expectancy, PF, win rate, avg win/loss, Max DD USD/%, duración, exposición, fees, funding, R medio, desglose largo/corto y por año.
- Bootstrap: 10.000 remuestreos de trades para el IC95% de la expectancy; bootstrap por bloques mensuales para el IC95% del neto. Para comparar variantes, bootstrap pareado de diferencias mensuales contra baseline.
- Toda cifra se calcula desde los trades, no desde un resumen.

## 6. Costes, límites y honestidad

- No hay ticks, libro de órdenes, latencia variable ni impacto de mercado; el fill es open de 15m con slippage fijo y stop-first.
- El funding es el histórico de Binance, no una constante inventada.
- El baseline y las variantes se eligen con reglas ex ante; el OOS es una sola pasada.
- Un resultado positivo no demuestra rentabilidad futura. Si el OOS falla, no se recomienda operar la estrategia.
- No se modifica el 8765, su configuración, su DB ni su proceso.
