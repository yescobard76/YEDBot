# Plan de paper D2 — condicional, no activado

**Estado:** **NO ACTIVADO**. La compuerta es `NO_VIABLE`; este documento fija los números que se usarían solo si un diseño futuro pasara una compuerta nueva. No hay proceso, API, credenciales ni conexión con el 8765.

| Parámetro | Valor |
|---|---|
| Capital de paper | 10.000 USD |
| Riesgo por operación | 1 % de equity = 100 USD |
| Stop típico OOS | 5,26 % → notional **1.901 USD** |
| Stop máximo observado | 11,92 % → notional **839 USD** |
| Tope de notional | 1× equity |
| Stop diario | −3 % (−300 USD) **o** −2R (−200 USD), el primero que ocurra |
| Kill switch | −15 % desde máximo (−1.500 USD) |
| Después de 3 pérdidas seguidas | notional a la mitad |
| Después de 5 pérdidas seguidas | parada |
| Mínimo para evaluar | 20 operaciones cerradas |
| Mínimo para promoción | **124 operaciones cerradas** (potencia 80 % para 0,48 R; ≈18,3 años a 0,566 ops/mes) |
| Dónde | simulador propio de barras o paper del broker, proceso separado |
| Prohibido | tocar el 8765, usar claves live, cambiar reglas durante el paper |

**Regla de archivo:** 20 = evaluación y seguimiento; **≥124 = mínimo para capital real**; **<124 a los 36 meses = archivo definitivo**. No se promociona con 20.

## Registro obligatorio por operación

`signal_time`, `entry_time`, `entry_fill`, `direction`, `stop`, `target`, `exit_time`, `exit_fill`, `exit_reason`, `fees`, `funding`, `net`, `R`, `equity_after`, `notional`.

## Plazo

A 0,566 ops/mes, 20 operaciones requieren **35,3 meses**; con el filtro estimado post-hoc (−25 %), **47,1 meses**. No es un paper de 12 meses y por eso no se activa.

Además, 20 operaciones **no alcanzan potencia**: a n=20 el mínimo detectable es **1,25 R**; detectar el 0,48 R observado exigiría **~124 operaciones / 18,3 años**. El mínimo de 20 es para evaluar, no para promover.

## Regla de integridad

El simulador debe ser determinista con los mismos klines, fees, slippage y funding que el estudio. Cualquier diferencia de fill > 1 pb se registra como incidencia; no se corrige el histórico. El paper no se mezcla con el 8765.
