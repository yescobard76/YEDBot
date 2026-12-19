# Entrada viva (retesteo 38,2 %), A (ruptura) y B (límite) — MNQ

**Fecha:** 2026-12-13.  
**Pre-registro:** `var/entrada_viva/PREREGISTRO_ENTRADA_VIVA_20261213.md` · `4a3f93a65d799676e857b6f66990f6426b059d3c4f5c6a9e4e1f4273e65f557e`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`.  
**Config:** `profiles/live_8765/config.json` · `7061d5fd957fa1897e656d1f6ff7873ab7ba429289081a0dfd1b29106d5ac514`.  
**Baseline ejecutable:** `var/mes_micro/trades_MNQ.csv` · `996920258fc40493ebd368cd44c5dfd00535b2f3e983234d3ff44405e94ec440`.  
**Periodo:** 2023-01-10 → 2026-06-30 · 856 sesiones.  
**Costes:** 0,94 USD por contrato y lado; 1 tick de deslizamiento por lado; presupuesto 1R = 400 USD.  

## 0. Respuesta corta

La entrada viva **no es** la ruptura de A. Es un retesteo del **38,2 % del ancho del Opening Range**, con tolerancia de **24 ticks**, y exige un cierre posterior de recuperación. El toque se busca desde la vela de confirmación de la ruptura (`breakout.ts + 15 min`, `strategy.py:324`); la señal se emite solo después de la recuperación. Está en `server/strategy/strategy.py:323-332` (toque), `:375-385` (recuperación) y `:599-606` (referencia); la config lo fija en `profiles/live_8765/config.json:31-36`.  

**PF neto R de la entrada viva ejecutable: 0,9693** (297 operaciones, neto **-881,44 USD**, PF neto USD **0,9843**).  
**A:** 246 operaciones, PF neto R **1,1584**, neto **5.648,02 USD**. **B:** 213 operaciones, PF neto R **1,0645**, neto **3.354,22 USD**.  
**Hallazgo de fill:** la config usa `fill_model=signal_price` (línea 70), que llena al cierre del toque, un precio anterior a la recuperación. Esa lectura da PF **1,1941** y neto **12.599,16 USD**, pero **no es ejecutable**. El resultado económico es el de `next_open`, no el de la config literal.  

## 1. La regla viva exacta

| Pieza | Regla | Archivo:líneas |
|---|---|---|
| Opening Range | 09:00–10:00 ET; high y low redondeados al tick | `server/strategy/orb.py:51-61` |
| Referencia | largo: `ORH − 0,382 × ancho`; corto: `ORL + 0,382 × ancho` | `server/strategy/strategy.py:599-606` |
| Toque | primera vela desde `breakout.ts + 15 min` con `low <= ref + 24 ticks` (largo) o `high >= ref − 24 ticks` (corto) | `server/strategy/strategy.py:323-332` |
| Recuperación | vela posterior al toque que cierre `>= ref + 0,5` (largo) o `<= ref − 0,5` (corto) | `server/strategy/strategy.py:375-385` |
| Entrada | con `entry_trigger=touch`, precio = cierre del toque; señal después de la recuperación | `server/strategy/strategy.py:391-399`, `446-452` |
| Fill de la config | `signal_price`: `sig.entry_price ± 1 tick`, no el open actual | `server/execution.py:183-186` |

El toque no es la vela de ruptura: es una vela **posterior a la confirmación** de la ruptura. La referencia es el rango OR, no el cuerpo de la vela de ruptura. La tolerancia de 24 ticks es 6,00 puntos en MNQ. La recuperación exige un cierre a 2 ticks (0,50 puntos) del nivel.  

## 2. Tabla única — viva, A y B

| Entrada | Ops | PF neto R | PF neto USD | Neto USD | Neto R | DD máx R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Viva ejecutable (retesteo 38,2 %, next_open) | 297 | 0,9693 | 0,9843 | -881,44 | -5,2108 | 21,0190 | -0,0175 |
| A — mercado en ruptura | 246 | 1,1584 | 1,1520 | 5.648,02 | 17,2328 | 10,4688 | 0,0701 |
| B — límite en ruptura | 213 | 1,0645 | 1,0960 | 3.354,22 | 6,6815 | 13,9410 | 0,0314 |

**Muestras distintas, declaradas:** A y B parten de **246** señales; la viva, de **297**. B llena **213/246**; las **33** no llenadas no se emparejan con la viva. No se comparan operación por operación entre las tres columnas.  

**Lectura:** A gana a la viva en PF y en neto. B también gana a la viva en PF, pero queda por debajo de A. La entrada viva ejecutable, tal como corre, **no supera 1** en PF neto R. El riesgo efectivo medio es menor que 400 USD porque la cantidad se redondea hacia abajo: el presupuesto es 1R, no una pérdida fija.  

## 3. Por año

| Entrada | Año | Ops | PF neto R | Neto USD | DD R | R medio |
|---|---:|---:|---:|---:|---:|---:|
| Viva | 2023 | 111 | 1,0905 | 2.669,48 | 8,9873 | 0,0481 |
| Viva | 2024 | 101 | 0,8005 | -3.626,80 | 18,9890 | -0,1209 |
| Viva | 2025 | 65 | 1,1917 | 1.671,64 | 11,8422 | 0,1059 |
| Viva | 2026 | 20 | 0,6105 | -1.595,76 | 7,4398 | -0,2612 |
| A | 2023 | 120 | 1,1045 | 1.686,04 | 8,7295 | 0,0444 |
| A | 2024 | 87 | 1,0699 | 831,44 | 8,3498 | 0,0354 |
| A | 2025 | 37 | 1,6207 | 2.887,86 | 6,9064 | 0,2134 |
| A | 2026 | 2 | 1,8689 | 242,68 | 1,0721 | 0,4658 |
| B | 2023 | 101 | 1,0920 | 1.749,80 | 10,2228 | 0,0422 |
| B | 2024 | 76 | 0,8227 | -1.905,38 | 11,3855 | -0,1025 |
| B | 2025 | 34 | 1,7328 | 3.097,32 | 6,2202 | 0,2651 |
| B | 2026 | 2 | 2,1781 | 412,48 | 1,0175 | 0,5994 |

## 4. Diagnóstico del `signal_price` de la config 7061

| Lectura | Ops | PF neto R | PF neto USD | Neto USD | DD R | R medio |
|---|---:|---:|---:|---:|---:|---:|
| Config literal (`signal_price`) | 298 | 1,1941 | 1,2097 | 12.599,16 | 11,4141 | 0,1097 |
| Ejecutable (`next_open`) | 297 | 0,9693 | 0,9843 | -881,44 | 21,0190 | -0,0175 |

El fill literal cambia el neto en **13.480,60 USD** y el PF en **0,2248**. No se interpreta como edge en ninguna dirección: compra el cierre del toque después de haber esperado una recuperación que aún no había ocurrido cuando ese precio existió. En vivo, la orden nace después de la recuperación y no puede obtener ese precio. **El PF que decide es el ejecutable.**  

Si se leyera la config tal cual, la viva parecería tener PF **1,1941** y superar a A (**1,1584**). Es exactamente el artefacto que este informe separa: esa fila no es una victoria de la entrada viva, es un precio que ya no existe cuando la orden nace. No se usa para aprobar ni para elegir filtros.  

La corrida literal produjo **298** operaciones, frente a **297** del libro ejecutable. No se emparejan: hay una operación de diferencia y no se investigó su causa. No se usa esa diferencia para elegir nada; el veredicto se apoya en la señal y en el fill ejecutable.  

## 5. Auditoría de herencia — cada veredicto de hoy

| Veredicto | Entrada medida | Fill | Muestra | Fuente | Herencia |
|---|---|---|---|---|---|
| Filtro de hora 13:00–15:00 | Viva (señal 38,2 %) | next_open | 296 señales TP3; 69 con TP2 | `var/filtro_hora/measure_filtro_hora.py; var/tp2_vs_tp3/` | Viva, no A. El TP3 es distinto del TP2 de 297; la entrada es la misma. |
| Baja volatilidad | Viva (señal 38,2 %) | next_open | 297 baseline; 148 variante | `var/baja_volatilidad/baja_volatilidad.py` | Viva, no A. Usa el libro 297 como baseline. |
| NQ | Viva (señal 38,2 %) | next_open | 23 operaciones | `var/mes_micro/trades_NQ.csv` | Viva, no A. Misma señal, distinto contrato. |
| MES | Viva (señal 38,2 %) | next_open | 433 operaciones | `var/mes_micro/trades_MES.csv` | Viva, no A. Precio de ES con multiplicador 1/10. |
| Riesgo fijo 1R | Viva (señal 38,2 %) | next_open | 297 operaciones | `var/mes_micro/measure_mes_micro.py` | Viva, no A. Solo cambia el sizing a 1R = 400 USD. |
| TP2 vs TP3 | Viva (señal 38,2 %) | next_open | 298 señales | `var/tp2_vs_tp3/measure_tp2_vs_tp3.py` | Viva, no A. Compara dos objetivos sobre la misma entrada. |
| Ejecución v3 | Otra config: f520/live_new | límite sobre señal sellada | 39 + 52 + 176 señales | `var/ejecucion_2025_2023_2024/` | No es 7061 ni A. Config f520 anterior, otra referencia y otro TP; no se puede heredar. |
| Bloqueo 10:30 y 12:30 | Viva (señal 38,2 %) | next_open | 297 operaciones | `var/bloqueo_ventanas/measure_bloqueo_ventanas.py` | Viva, no A. Bloquea por hora real del fill. |

**Conteo:** 7 veredictos sobre la **viva**; **0 sobre A**; 1 sobre **otra config** (ejecución v3, f520).  

**Ningún veredicto se midió sobre A. La entrada viva es la señal 38,2 %; A solo aparece como brazo de comparación en el estudio de límite.**  

**Qué rehacer:** **0 veredictos por herencia de A.** El filtro de hora, volatilidad, NQ/MES, riesgo fijo, TP2/TP3 y bloqueo se midieron sobre la señal viva (con fill ejecutable), no sobre la reconstrucción de ruptura. El único que no es la viva es **ejecución v3**: usa f520/`live_new`, otra referencia y otro TP. Si se quiere un veredicto de ejecución de la config 7061, hay que rehacer **ese** sobre la viva; no los otros siete.  

## 6. Límites y lo que no se puede afirmar

- **La config literal no es operable.** `signal_price` llena al cierre del toque después de la recuperación. Se midió para auditoría, no se presenta como resultado económico.
- **Muestras distintas.** A/B usan 246 señales; la viva, 297. No hay una tabla operación a operación entre las tres.
- **Coste conservador.** La config viva tiene 0,62 USD/lado; aquí se usan 0,94 USD/lado, igual que A/B y el baseline, para que las columnas sean comparables. El PF viva con 0,62 sería algo mejor; no se cambia el modelo de costes.
- **Sin look-ahead en la señal.** El toque y la recuperación se leen en orden de barras. El único problema es el fill `signal_price`, que sí usa un precio anterior; por eso se separa.
- **Ambigüedad intra-barra.** El motor mantiene su regla de stop/objetivo; si una vela toca ambos, resuelve stop primero y lo registra (`server/execution.py:351-357`). No se reordena a favor. Operaciones marcadas ambiguas en la viva: **0**.
- **Hora del filtro.** El filtro de hora y la volatilidad usan `entry_ts − 60` (hora de la vela de señal/armado), no el `trigger_ts` del toque. Es la misma entrada viva, pero no es la hora del toque; se declara para que nadie lea el 13:00–15:00 como si fuera hora del retesteo.

## 7. Reproducción y integridad

```bash
python var/entrada_viva/measure_entrada_viva.py
python var/entrada_viva/verify_entrada_viva.py
python -m pytest tests/test_entrada_viva_20261213.py -q
```

**Chequeo de la corrida:** `Comando: python -m pytest tests/test_entrada_viva_20261213.py -q · Resultado: 6 passed in 0.84s · Comando: python var/entrada_viva/verify_entrada_viva.py · Resultado: OK. 297 vivas, 246 A, 213 B, 298 signal_price; PF R 0,9693 / 1,1584 / 1,0645 / 1,1941; 7 viva, 0 A, 1 otra config.`.  
**Salidas:** `var/entrada_viva/trades_signal_price.csv`, `var/entrada_viva/resultados.json`, `reports/backtest/ENTRADA_VIVA_VS_A_VS_B_20261213.md`.  
**SHA de integridad:** `var/entrada_viva/SHA256SUMS_ENTRADA_VIVA.txt` (10 archivos, incluido este informe).  

Sin commits, sin push, sin LIVE, sin tocar motor, config, base, 8765 ni OOS.  
