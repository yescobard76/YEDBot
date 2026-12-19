# Oro — tendencia diaria (TSMOM). ¿Sigue la tendencia del propio oro?

**Fecha:** 2026-12-14 · **Instrumento:** oro COMEX `GC` (100 oz), serie diaria `GC=F` · **Ventana:** 2023-01-03 → 2025-12-31 · **2026 sellado, no leído**
**Naturaleza:** estudio aislado. No usa el motor, la config, la DB ni el colector GEX del bot.

## 0. Conclusión en una línea

**`ARCHIVE_NO_POWER`: la regla genera 37 operaciones en tres años (12,33/año), muy por debajo del suelo de 40/año; por el pre-registro sellado no se mide P&L y la hipótesis queda sin probar, no refutada.**

Y la razón no es el coste: el coste por operación es **0,34 % de 1R** (0,67 % con costes dobles). La razón es la **frecuencia**: una señal de tendencia en diario sobre oro es demasiado lenta para una prueba con 40 operaciones al año, y además **1R = 500 USD no es ejecutable en GC** (ver §5).

---

## 1. Fuente y calidad del dato

| Elemento | Valor |
|---|---|
| Fuente | **Yahoo Finance**, chart API v8, símbolo `GC=F` (futuro COMEX continuo) |
| Campo usado | `indicators.quote[0].close` — cierre diario |
| Zona horaria | sesión del exchange: **`America/New_York` (ET)**; `gmtoffset` −18000 al descargar |
| Filas | **755** (2023-01-03 → 2025-12-31) |
| SHA-256 del CSV | `79ae3f8363d50dbec434b11c47ff42282870b6bfad7d2e8b8e1de1189c6fdbb5` |
| Duplicados / OHLC inválidos / precios ≤ 0 | 0 / 0 / 0 |
| Sesión ausente | **2023-01-02** (feriado observado de Año Nuevo). No se inventa. |
| Filas descartadas por cierre nulo | 2025-05-26 (Memorial Day), 2025-06-19 (Juneteenth) |
| Sesiones fuera del calendario estándar, conservadas | 2023-11-23, 2025-01-09, 2025-07-04 (cierres anticipados/feriado). Son precios reales. |
| Rango de cierre | 1.817,1 → 4.552,7 USD/oz |
| ATR(14) mediano | 35,92 USD/oz (1,45 % del precio) |
| Días con \|Δcierre\| > 2 % | 6,63 % — cota de ruido de noticias **más saltos de roll** |

**Fuente alternativa descartada:** Stooq (`xauusd`) se intentó primero en sus dos dominios y **no sirve sin JavaScript**: devuelve una página de verificación del navegador, no un CSV. No hay segunda fuente gratuita limpia en este portátil; la serie es de un solo proveedor.

**Caveat del continuo:** `GC=F` está **encadenado al vencimiento y sin ajustar por roll**. Los saltos de roll son reales en la serie. No se ha tocado el precio, y ningún día se ha rellenado ni interpolado.

---

## 2. Regla medida (fijada y sellada antes de mirar P&L)

| Elemento | Regla |
|---|---|
| Canal | Donchian 55: `upper[t] = max(high[t-55..t-1])`, `lower[t] = min(low[t-55..t-1])` |
| Largo | `close[t] > upper[t]` |
| Corto | `close[t] < lower[t]` |
| Plano | cierre dentro del canal |
| Entrada / salida | al **cierre de `t+1`** (orden del usuario). Sin look-ahead. |
| Stop | **2 × ATR(14)** de Wilder desde la entrada; salida en el nivel, o en el open si abre peor |
| Reentrada | al cierre siguiente si la señal sigue; nunca en la misma sesión de salida |
| Fin de muestra | posición abierta se cierra al cierre del 2025-12-31 |

**Lo que esta regla es, en la práctica:** al quedar plana en cuanto el cierre vuelve dentro del canal, la posición dura **2 días de mediana** (14 de 37 operaciones duran ≤ 1 día, máximo 7). Mide **continuación del día de ruptura**, no "mantener la tendencia". Una versión que mantuviera la posición mientras el cierre siga por encima del canal inferior tendría **menos** operaciones todavía, así que la falta de potencia sería mayor, no menor. Esto se dice aquí, después de medir, como lectura del resultado; no se cambió la regla.

---

## 3. Espacio antes de calcular P&L

| Año | Operaciones |
|---|---:|
| 2023 | 7 |
| 2024 | 11 |
| 2025 | 19 |
| **Total** | **37** |
| **Por año (3,0 años)** | **12,33** |
| Suelo pre-registrado | 40,00 |
| Puerta | **NO PASA → `ARCHIVE_NO_POWER`** |

Reparto: **35 largos, 2 cortos**. Salidas: **36 por señal, 1 por stop**. Entradas del 2023-04-05 al 2025-12-23.

El conteo de entradas crece con el régimen (7 → 11 → 19) porque el oro de 2025 rompió máximos de 55 sesiones muchas más veces. Aun en el mejor año son 19, **menos de la mitad del suelo**.

---

## 4. Resultados: no medidos, por regla

El pre-registro dice: *"si no llega al suelo, archiva sin medir"*. Se cumple. **No hay PF, ni neto, ni drawdown, ni concentración: no se calcularon.** Presentarlos con 37 operaciones sería ruido con formato de evidencia.

Tabla de la puerta tal como queda:

| Régimen de coste | Comisión /lado | Deslizamiento /lado | Coste por ida y vuelta (1 contrato) | Coste en R | PF neto | DD | Mejor op. |
|---|---:|---:|---:|---:|---|---|---|
| Normal 1× | 2,57 USD | 1 tick (10 USD) | **25,14 USD** | **0,0034R** | **no medido** | no medido | no medido |
| Doble 2× | 5,14 USD | 2 ticks (20 USD) | **50,28 USD** | **0,0067R** | **no medido** | no medido | no medido |

**Lo que sí dicen los costes, sin P&L:** con el riesgo medio por contrato de **8.434 USD** (máximo 15.474), el peaje de ida y vuelta es **0,34 % de 1R** y **0,67 %** con costes dobles. **El coste no es la limitación de esta regla.** Con un stop tan ancho, el peaje es despreciable; lo que falta es muestra y ejecutabilidad.

---

## 5. Ejecutabilidad: 1R = 500 USD no cabe en un contrato GC

| Hecho | Número |
|---|---|
| Riesgo de 1 contrato GC con stop 2×ATR | mediana **7.184 USD**; media **8.434**; máximo **15.474** |
| Contratos necesarios para 1R = 500 USD | **0,033 – 0,142** (media 0,067) |
| Mínimo operable en GC | **1 contrato** = **9 a 31 veces** el 1R declarado |
| Micro `MGC` (10 oz, 1 USD/tick), 1 contrato | ≈ **843 USD** de riesgo (media) → `qty ≈ 0,59` |

El estudio se mide en R, que no depende del tamaño, pero **el 1R de 500 USD no es operable en GC**: para respetarlo hay que usar `MGC` (donde 1 contrato ≈ 1,7× el 1R declarado) o aceptar un 1R real de 7–9 mil USD. Ninguna de las dos cosas cambia la señal; cambia el tamaño de la cuenta que hace falta.

---

## 6. Protocolo y verificación

| Control | Resultado |
|---|---|
| Pre-registro sellado antes de medir | `PRE_REGISTRO_ORO_TENDENCIA_20261214.md` |
| SHA-256 del sello | `3c3bd3589871ca937b655c26a7a66b0b4c3337d4ec41cf23bf4f4ac4685050d4` |
| Aborta si el sello no cuadra | Sí: `measure_oro.py` compara contra el valor fijado en el código y en `SEAL.json` |
| Determinismo | Dos ejecuciones **idénticas** byte a byte |
| Verificador independiente | **526 comprobaciones, 0 errores**; recalcula canal, ATR y operaciones con código propio |
| Discrepancia máxima en precio | **8,5 × 10⁻¹⁴** (tolerancia 1 × 10⁻⁶) |
| Look-ahead | Comprobado operación a operación: la señal existe en el cierre anterior a la entrada; ninguna entrada dentro del warmup |
| P&L inventado | Comprobado que **no existe** `out/trades.csv` con P&L |

El verificador reconstruye las 37 operaciones desde el CSV crudo y coincide en fechas, dirección, entrada, stop, distancia de stop y salida.

---

## 7. Qué falta y qué haría falta para responder de verdad

1. **Frecuencia:** el suelo de 40/año es de estrategias intradía. Para probar tendencia diaria de oro con esa potencia hace falta **subir la frecuencia** (marco horario, no diario) o **aceptar un suelo menor** en un pre-registro nuevo, declarando el efecto mínimo detectable.
2. **Ventana:** 3 años dan 37 operaciones. La literatura TSMOM usa décadas; para esta regla harían falta **~10 años** solo para acercarse a 120 operaciones, y aun así no llegaría a 40/año.
3. **Datos de más calidad:** un continuo **ajustado por roll** y contratos individuales (para separar roll de señal). Yahoo encadena sin ajuste.
4. **Intradía gratis:** no se intentó; no era obligatorio y no cambia la conclusión.
5. **Hipótesis sin probar:** este resultado **no** dice que la tendencia del oro no pague. Dice que **esta muestra y esta regla no permiten saberlo** con la puerta exigida.

---

## 8. Archivos

- `var/oro_tendencia_20261214/PRE_REGISTRO_ORO_TENDENCIA_20261214.md` — pre-registro sellado.
- `var/oro_tendencia_20261214/PREREGISTRATION.sha256`, `SEAL.json` — sello.
- `var/oro_tendencia_20261214/fetch_oro.py`, `gc_f_daily.csv`, `manifest.json` — datos y hashes.
- `var/oro_tendencia_20261214/check_quality.py`, `data_quality.json` — calidad del dato.
- `var/oro_tendencia_20261214/measure_oro.py`, `out/space_count.json`, `out/summary.json` — medidor y espacio.
- `var/oro_tendencia_20261214/out/trades_space.csv` — las 37 entradas y salidas (sin P&L).
- `var/oro_tendencia_20261214/stats_oro.py`, `out/stats_space.json` — conteos y aritmética de coste.
- `var/oro_tendencia_20261214/verify_oro.py`, `out/verification.json` — verificador independiente.
