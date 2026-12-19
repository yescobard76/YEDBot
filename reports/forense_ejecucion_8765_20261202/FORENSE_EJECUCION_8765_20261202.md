# Forense de ejecución del 8765 — 2026-12-02

> **Solo lectura.** No se abrió la DB, no se escribió la config, no se consultó HTTP y no se tocó el proceso. Sin commit.

## Veredicto

**No hay fills reales de broker que auditar.** El 8765 está en `paper`, con `broker=none`, `live_enabled=false` y `fill_model=signal_price`. El fill que registra la DB es el mismo modelo del motor: **62/72 exactamente +1 tick, ninguno favorable**. La comparación útil es la de tres capas:

| Capa | Ops | Neto | PF | DD | Fees |
|---|---:|---:|---:|---:|---:|
| DB paper (fill registrado) | 72 | 4.883,88 | 1,5499 | 1.330,82 | 295,12 |
| Harness `signal_price` | 72 | 4.550,66 | 1,58 | 1.330,82 | 267,84 |
| Harness `next_open` | 72 | 1.481,62 | 1,17 | 2.054,46 | 262,88 |
| Límite causal 60 min | 61 | 1.223,98 | 1,1679 | 1.991,50 | 212,04 |
| Límite hasta salida | 62 | 974,26 | 1,13 | 1.991,50 | 215,76 |

La diferencia DB paper vs harness `signal_price` es **333,22**, exactamente sizing: la DB arrastra equity compuesto; el harness reinicia 25.000 por ventana. No es un fill distinto.

**`signal_price` no es ejecutable.** Pasar a `next_open` cuesta **3.069,04 USD**. La DB paper no valida ese supuesto: lo repite.

## 1. Fill registrado, `signal_price` y `next_open`

### 1.1 Fill registrado paper

| Medida | Valor |
|---|---:|
| Trades | 72 |
| Neto DB | 4.883,88 |
| PF / DD | 1,5499 / 1.330,82 |
| Fees / contratos | 295,12 / 238 |
| Slip de entrada medio | 1,0083 ticks |
| Mediana / mínimo / máximo | 1,0000 / 0,6800 / 1,4800 ticks |
| Exactamente +1 tick | 62/72 |
| Fill favorable o nulo | 0/72 |
| Slip de salida medio | -1,0032 ticks |
| Salidas a stop/TP con −1 tick exacto | 53/62 |

El registro paper no aporta evidencia independiente: el motor aplica `signal_price + 1 tick`; la DB lo reproduce. La conclusión de la auditoría del 26/11 se mantiene.

### 1.2 `next_open`

| Medida | `signal_price` | `next_open` | Δ |
|---|---:|---:|---:|
| Ops | 72 | 72 | 0 |
| Neto | 4.550,66 | 1.481,62 | -3.069,04 |
| PF | 1,58 | 1,17 | -0,41 |
| DD | 1.330,82 | 2.054,46 | 723,64 |
| Expectancy | 63,20 | 20,58 | -42,62 |

El gap paper → `next_open` es **18,5694 ticks** de media, **39,72 USD/trade**. Empeora en **51/72**, mejora en **19/72** y empata en **2/72**.

## 2. Latencia

- **Señal → fill:** media **11,00 min**, mediana **2,00 min**, p90 **42,00 min**, máximo **153,00 min**. Incluye la espera al retest, no latencia de red.
- **Orden → fill:** 60 s por construcción: la orden se arma al cierre de `entry_ts - 60`.
- **Latencia de red:** no medible. `broker=none`, `mode=paper`, `latency_ms=0`; no hay envío a broker ni timestamp de acknowledgement.

La latencia relevante para el límite es la espera al retest. El motor no registra latencia de red porque no hay broker.

## 3. No-fill y selección adversa

- **Nunca ejecutables antes de la salida:** **9/72**; aportan **4.028,88** a `signal_price` y **9/9** son ganadores a TP.
- **Grupos:** 49 ejecutables en la vela de fill (**705,50**), 14 más tarde (**149,50**), 9 nunca (**4.028,88**).
- **Timeout de 60 min:** 11 no-fills; esas señales habrían aportado **3.413,70** a `signal_price` (9 ganadoras).
- **Hasta salida:** 10 no-fills; **3.664,92** de oportunidad perdida.

El markout a 5 minutos de las llenadas es positivo, pero no compensa el coste de las no llenadas: el límite selecciona en contra precisamente las señales que más aportaban.

## 4. Límite causal con timeout

El límite se coloca al nivel de señal y se considera activo desde `entry_ts`; la orden se arma al cierre de `entry_ts - 60` y el primer fill posible es la vela `entry_ts`. Se llena si la vela toca el nivel en la dirección adversa. La salida y las fees son las de la base, para aislar el efecto entrada. Las señales no llenadas no operan.

**Ventana del timeout:** `0 min` = solo la vela `entry_ts`; `N min` = desde `entry_ts` hasta `entry_ts + N*60`, inclusive. `hasta salida` usa el `exit_ts` de la base.

| Timeout | Fills | Fill rate | Neto | PF | DD | No-fill | P&L paper omitido |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 min | 49 | 68,06% | 623,64 | 1,1031 | 1.992,28 | 23 | 3.996,06 |
| 1 min | 51 | 70,83% | 172,44 | 1,0265 | 2.127,04 | 21 | 4.449,76 |
| 3 min | 52 | 72,22% | 613,74 | 1,0945 | 2.127,04 | 20 | 4.010,96 |
| 5 min | 53 | 73,61% | 391,02 | 1,0582 | 2.349,76 | 19 | 4.235,18 |
| 10 min | 57 | 79,17% | 177,60 | 1,0250 | 2.428,46 | 15 | 4.453,58 |
| 15 min | 57 | 79,17% | 177,60 | 1,0250 | 2.428,46 | 15 | 4.453,58 |
| 30 min | 60 | 83,33% | 807,68 | 1,1108 | 2.020,86 | 12 | 3.827,50 |
| 60 min | 61 | 84,72% | 1.223,98 | 1,1679 | 1.991,50 | 11 | 3.413,70 |
| 210 min | 62 | 86,11% | 974,26 | 1,1292 | 1.991,50 | 10 | 3.664,92 |
| hasta salida | 62 | 86,11% | 974,26 | 1,1292 | 1.991,50 | 10 | 3.664,92 |

**Mejor timeout descriptivo: 60 min**, con **1.223,98**, PF **1,1679**, DD **1.991,50** y **61/72** fills. Aun así queda **-257,64** por debajo de `next_open` y **249,72** por encima del límite hasta salida.

La secuencia no es monótona: 1, 5 y 10–15 minutos empeoran y 60 minutos mejora. Con 72 señales, eso es ruido de muestra, no una regla estable. No se promociona ningún timeout.

## 5. Control de lookahead

Se probó también un límite armado en `trigger_ts + 60`, antes de la confirmación de retest: **72/72 fills**, **4.659,38**, PF **1,5980**, DD **1.321,78**. **No es causal para esta estrategia**: ignora la espera de retest/confirmación y cambia la secuencia de entrada. Se conserva como control, no como resultado. Es la trampa que produciría un backtest “demasiado bueno”.

## 6. Lectura

1. **No hay fill real de broker.** El 8765 es paper; la DB registra el modelo, no una ejecución independiente.
2. **`signal_price` es techo contable.** `next_open` es el contraste ejecutable: 1.481,62, PF 1,17, DD 2.054,46.
3. **El límite causal no rescata el edge.** El mejor timeout (60 min) da 1.223,98, por debajo de `next_open`; el hasta-salida da 974,26.
4. **La selección adversa manda.** A 60 min se omiten 11 señales que habrían aportado 3.413,70 a `signal_price`.
5. **La latencia de red no existe en paper.** La latencia medida es espera al retest; no se puede presentar como latencia de ejecución real.

## 7. No intervención

- **8765:** no se reinició, no se consultó HTTP y no se tocó el proceso.
- **Config:** solo lectura; hash `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- **DB:** no abierta; el snapshot de fills viene del audit read-only del 26/11.
- **Holdout:** no usado.
- **Git:** sin commit.

## 8. Artefactos

| Artefacto | Uso |
|---|---|
| `forense_ejecucion_8765_20261202.json` | Medidas y tablas completas |
| `FORENSE_EJECUCION_8765_20261202.md` | Este informe |
| `build_forense_ejecucion_8765_20261202.py` | Generador read-only |

## 9. Limitaciones

- El límite usa salida base fija; no re-simula SL/TP desde el nuevo fill. Es un reprecio conservador del efecto entrada.
- No hay libro, cola ni latencia real; el fill se asume al nivel límite si la vela lo toca.
- La muestra es W1–W6; no se usó holdout.
- El timeout de 60 min es el mejor del grid, pero no es una regla validada fuera de muestra.

**Cierre:** el 8765 no tiene un fill real que demuestre su rentabilidad; el `signal_price` headline es contable. El límite causal con timeout no supera `next_open` en esta muestra. No se promociona nada y no se toca el proceso.
