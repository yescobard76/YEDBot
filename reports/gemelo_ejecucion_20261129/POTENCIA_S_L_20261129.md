# Potencia específica de S-L — sizing 1 %/2 (P1-F)

**Run:** `S-L-POWER-20261129` · **Schema:** `s-l-power-20261129-v1`  
**Fecha:** 2026-11-29 · **Muestra:** 368 sesiones, 2025-01-10 → 2026-06-30, sin H1 ni 742.  
**Naturaleza:** solo lectura sobre el ledger ejecutable. No se consultó el 8765, no se abrió su DB, no se leyó `data/bars.csv`, no se ejecutó forward/replay/backtest/paper. Sin commit.

## 0. Respuesta corta

- **S-L histórico 1×:** 1.316,86 USD sobre 63 ops ejecutables (510,62 de S frente a -806,24 de L).
- **S-L histórico 2×:** 1.459,22 USD.
- **N80 1×:** **1.612 sesiones**; **N80 2×:** **1.324 sesiones**.
- **Potencia a las 1.287 sesiones pre-registradas:** **70,68 %** en 1× y **78,90 %** en 2×. La ventana no alcanza el N80 de S-L.
- **MDE total a 1.287 sesiones:** 5.152,88 en 1× y 5.174,53 en 2×; el efecto histórico es 1.316,86/1.459,22.
- **Lectura:** el gate de sizing es un gate de riesgo sin p; un S-L positivo a 1.287 sesiones no es una confirmación estadística. No se cambia el pre-registro locked; si se quiere potencia de 80 %, hace falta un addendum (1.612 sesiones en 1×) o aceptar la lectura como gate de riesgo.

## 1. Contraste y definición cerrada

| Brazo | Señal | Sizing | Cap | Papel |
|---|---|---|---:|---|
| **L** | `or_retracement_pct=0,382` | `floor(equity × 1 % / riesgo_contrato)` | 8 | control (P1, config viva) |
| **S** | `0,382` | `max(1, min(2, floor(250 / riesgo_contrato)))` | 2 | sizing 1 %/2 (P1-F) |

**250 USD = 1 % de 25.000 inicial, no 1 % del equity corriente.** Con el equity vivo de 29.883,88, 1 % serían 298,84 USD; S no reescala. `riesgo_contrato = |fill − stop| × 2,00 USD/punto`.

S y L comparten exactamente las mismas 63 operaciones ejecutables: mismo `signal_id`, mismo fill, mismo stop, mismo target, misma salida. Lo único que cambia es la qty. Por eso el contraste es pareado por operación y por sesión, y no hay ruido de señal.

## 2. Método

- **Unidad:** sesión elegible. Las 368 sesiones del ledger incluyen 63 con operación y 305 sin operación; las sesiones sin operación valen 0, como en el pre-registro.
- **Base:** L `next_open` sin los 9 IDs `never_fillable_before_exit`; S reescala cada operación por qty. No se imputan no-fills ni se convierten en trades.
- **Bootstrap:** moving block de 20 sesiones, 10.000 réplicas, semilla 20250102, IC95 % por percentiles 2,5/97,5. Es el método fijado por el pre-registro.
- **N80:** `((z0,975 + z0,80) · SE_media · √n / |media|)²`, equivalente a `(z · σ / δ)²`. **Potencia a 1.287:** `Φ(|media| / (SE_media · √(n/1.287)) − z0,975)`.

### 2.1 Por qué no se usan solo las 63 sesiones activas

El cálculo sobre sesiones activas daría N80 279 en 1× (iid), pero es un artefacto: trata cada sesión con operación como si la estrategia operara todos los días y elimina 305 ceros. El pre-registro define `net(s)=0` si no hay operación y la ventana forward cuenta sesiones elegibles, no operaciones. El denominador correcto es 368, no 63.

## 3. Resultados

| Coste | Señales | Fills | No-fills | Neto L | Neto S | S−L | Media/sesión | SD/sesión | SE media | IC95 % media | p | N80 | Potencia @1.287 | MDE total @1.287 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| 1× | 72 | 63 | 9 | -806,24 | 510,62 | **1.316,86** | 3,5784 | 51,81 | 2,6726 | [-2,2082; 8,1189] | 0,2588 | **1.612** | 70,68 % | 5.152,88 |
| 2× | 72 | 63 | 9 | -1.192,48 | 266,74 | **1.459,22** | 3,9653 | 52,20 | 2,6838 | [-1,8289; 8,5475] | 0,2080 | **1.324** | 78,90 % | 5.174,53 |

El t estadístico es 1,325 en 1× y 1,457 en 2×: el efecto histórico no es significativo ni siquiera en la muestra que lo produjo. El p es descriptivo; el pre-registro no lo usa para el sizing.

### 3.1 Sensibilidad del bloque

| Coste | Bloque | SE media | N80 | Potencia @1.287 | IC95 % media | p |
|---|---:|---:|---:|---:|---|---:|
| 1× | 10 | 2,7461 | 1.702 | 68,33 % | [-2,0780; 8,5921] | 0,2520 |
| 1× | 20 | 2,6726 | 1.612 | 70,68 % | [-2,2082; 8,1189] | 0,2588 |
| 1× | 40 | 2,2118 | 1.104 | 85,67 % | [-0,8030; 7,7509] | 0,1170 |
| 2× | 10 | 2,7648 | 1.405 | 76,49 % | [-1,7161; 9,0334] | 0,1996 |
| 2× | 20 | 2,6838 | 1.324 | 78,90 % | [-1,8289; 8,5475] | 0,2080 |
| 2× | 40 | 2,2341 | 917 | 91,30 % | [-0,4584; 8,1769] | 0,0806 |

El N80 primario es el de bloque 20, el fijado por el pre-registro. La sensibilidad es material: con bloque 10 el N80 sube a 1.702/1.405 y con bloque 40 baja a 1.104/917. La conclusión de potencia **no es robusta al bloque**: a 1.287 sesiones se está por debajo del N80 con 10/20 y por encima con 40. Se reporta el bloque locked (20) y no se elige el bloque después de ver el resultado; el bloque 40 queda como limitación, no como alternativa para declarar potencia.

### 3.2 Cola y concentración

| Coste | Δ positivo | Δ negativo | Top 1 | Top 3 | Top 5 | Top 5 / total | Ops con Δ>0 | Ops con Δ<0 | Ops con Δ=0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 3.227,30 | -1.910,44 | 304,48 | 831,20 | 1.284,14 | 97,52 % | 23 | 10 | 30 |
| 2× | 3.327,10 | -1.867,88 | 308,96 | 842,40 | 1.310,22 | 89,79 % | 23 | 10 | 30 |

La cola es material: el efecto no es un edge distribuido, es la corrección de qty en unas pocas operaciones donde la viva había cargado tamaño. Eso refuerza que S-L sea un gate de riesgo, no una tesis de rentabilidad.

## 4. Implicación para el gate

- **N80 1× = 1.612** y **N80 2× = 1.324**; el objetivo locked es **1.287** sesiones.
- **Potencia al objetivo:** 70,68 % / 78,90 %. El MDE total al objetivo es 5.152,88 / 5.174,53.
- **El gate de sizing no es un test de significación.** El pre-registro exige `S > 0`, `S−L > 0`, `DD(S) < 2.000` y los mismos no-fills que L, sin p. Con 1.287 sesiones, un `S−L > 0` puede ser ruido; la probabilidad de detectar el efecto histórico si existe es ~71 %/79 %.
- **Opciones antes de ejecutar:**
  - A: mantener el gate como gate de riesgo, con S-L > 0 y DD < 2.000 en 1x/2x, y reportar p/IC solo como descriptivos; no promover por sizing solo.
  - B: extender el brazo de sizing a 1.612 sesiones (1x) para 80 % de potencia; rompe la ventana común de 1.287 y exige un addendum pre-registrado.
  - C: mantener 1.287 y añadir un tamaño mínimo de efecto o consistencia de signo 1x/2x como criterio de lectura, sin cambiar el gate locked.
- **Recomendación:** A o C antes de ejecutar; cualquier cambio del protocolo locked exige un addendum explícito, no una edición silenciosa.

No se modifica el pre-registro locked. Cualquier cambio de N, gate o lectura exige un addendum explícito y una nueva versión del lock; no se edita el protocolo después de ver este cálculo.

## 5. Límites

- El efecto S-L es in-sample y la regla 250/cap 2 se eligió mirando esta misma muestra; el N80 es optimista si el efecto forward es menor.
- S-L no es un edge de señal: es la diferencia de P&L al reducir qty sobre las mismas operaciones; no cambia el R ni el DD-R.
- El bootstrap de bloques con 368 sesiones y 63 operaciones tiene pocos eventos; el IC y el p son descriptivos.
- next_open es una modelización, no un fill real de bróker; el gate de sizing no prueba liquidez.
- El cálculo no usa los 9 no-fills como trades; se excluyen de L y S y las sesiones quedan en 0.
- La ventana pre-registrada usa 362 sesiones elegibles; este cálculo usa las 368 del ledger. La diferencia en N80 es pequeña (<2 %), pero el número exacto depende del calendario.

## 6. Integridad

- Ledger: `624066755a85edcf…` (3000 filas).
- Auditoría de no-fills: `80273a2339703c13…`.
- Script: `19b12910dec396c1…`.
- No se consultó el 8765, no se abrió su DB, no se leyó `data/bars.csv` ni H1, no se usó la ventana de 742.
- No se ejecutó forward, replay, backtest ni paper; no se escribió config; no hay commit.

## 7. Reproducibilidad

```bash
python reports/gemelo_ejecucion_20261129/potencia_s_l_20261129.py
sha256sum -c reports/gemelo_ejecucion_20261129/POTENCIA_S_L_20261129.md.sha256
sha256sum -c reports/gemelo_ejecucion_20261129/potencia_s_l_20261129.json.sha256
```
