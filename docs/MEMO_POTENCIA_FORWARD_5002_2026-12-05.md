# Memo de potencia — forward de 5.002 sesiones (R33 / R34 / R30)

**Fecha:** 2026-12-05  
**Estado:** `read_only`. No ejecuta backtest, replay, forward, paper ni LIVE; no consulta ni toca el 8765; no abre H1; no modifica configuraciones, locks ni documentos previos.  
**Pregunta:** ¿tiene el forward de 5.002 sesiones potencia suficiente para el efecto que pretende detectar y, con esa potencia, vale la pena ejecutarlo?  
**Insumos:** `reports/comparacion_viva_vs_original_raw_20261204/raw_resultados_retracement.json` (trades R30/R33/R34), `raw_resultados_comparacion.json` (viva 0,382), calendario canónico W1–W6 del análisis del 2026-12-04.  
**Reproducción:** `reports/potencia_forward_5002_20261205/potencia_forward_5002.py` → `potencia_forward_5002.json`.

---

## 0. Respuesta corta

| Escenario | Δ/sesión | Δ total en 5.002 | Potencia a 5.002 | Parada por futilidad en 742 | Sesiones esperadas | Años esperados |
|---|---:|---:|---:|---:|---:|---:|
| **Observado** (R33−R30) | 5,908 | 29.553 | **100 %** | 33,4 % | 3.579 | 14,2 |
| **Mitad** | 2,954 | 14.777 | **71,2 %** | 82,3 % | 1.498 | 5,9 |
| **Cero** | 0,000 | 0 | **0,16 %** (= α) | 98,9 % | 790 | 3,1 |

- La potencia **no es una propiedad del diseño**: depende del efecto supuesto. Al punto in-sample es total; a la mitad es 71 %; con efecto cero es exactamente α (0,16 %), es decir, el diseño casi nunca produciría un falso PASS.
- El problema no es el tamaño de la muestra ni el α: es que **el efecto observado no está establecido** (p unilateral 0,053 con error estándar Newey-West), está **sesgado por selección** de la vecindad 0,28–0,34, y el forward dura **19,85 años** sobre 1,4 años de historia.
- La regla de futilidad del pilot tiene **33,4 % de probabilidad de matar un efecto verdadero igual al observado**. Un filtro con 1/3 de falsa parada no es un filtro conservador: es una moneda cargada contra la estrategia.
- **Veredicto: no vale la pena ejecutar el 5.002 tal como está.** Sí vale la pena un forward recalibrado (sección 7), con el contraste que responde a la pregunta de rentabilidad y no solo a la vecindad.

---

## 1. Qué se midió y qué no

Se reutilizan los trades ya producidos, agregados por **fecha de salida** sobre las **362 sesiones** del calendario W1–W6, igual que el bootstrap del análisis del 2026-12-04. Las sumas se verificaron contra el informe: R30 4.291,10; R33 6.429,92; R34 6.268,62; viva 0,382 1.481,62.

- **Contraste primario:** Δ = R33 − R30 por sesión, con 0 en las sesiones sin trade. Es el contraste de G12 en el pre-registro.
- **Test:** unilateral, α = 0,05/32 = **0,0015625** (z = 2,955), tal como fija el pre-registro.
- **Potencia:** normal analítica y control por remuestreo iid de sesiones (5.000 repeticiones, colas empíricas) para verificar que la normalidad no infla el resultado.
- **No se modelan** los gates deterministas G0–G11 ni la probabilidad conjunta de `PASA_R33`; la potencia calculada es la de G12, no la del estado final.
- **No es un backtest:** no se recalcula ninguna señal, fill, stop ni P&L; solo se agrega lo ya calculado.

---

## 2. El efecto observado y su incertidumbre

| Contraste | Δ total | Δ/sesión | SD/sesión | IC95 iid | p iid | IC95 Newey-West | p NW |
|---|---:|---:|---:|---:|---:|---:|---:|
| R33 − R30 | 2.138,82 | 5,908 | 59,43 | [−0,21; 12,03] | 0,029 | [−1,26; 13,07] | **0,053** |
| R34 − R30 | 1.977,52 | 5,463 | 74,92 | [−2,26; 13,18] | 0,083 | [−2,84; 13,77] | 0,099 |
| R33 − viva 0,382 | 4.948,30 | 13,669 | 88,26 | [4,58; 22,76] | 0,0016 | [5,22; 22,12] | 0,0008 |

Lectura:

- El Δ que se usa para potenciar el estudio **no es significativo ni al 5 %** una vez que se corrige la autocorrelación (p = 0,053). Su IC cruza cero.
- Con el α del pre-registro (0,0016), R33−R30 y R34−R30 quedan lejos (0,029–0,099); R33−viva queda en el borde: no pasa con el cálculo iid (0,0016) y solo pasa con la corrección Newey-West (0,0008).
- La serie del primario tiene curtosis 26,3 y skew 2,55: el resultado depende de pocas sesiones. El control iid reproduce la potencia normal (71,9 % vs 71,2 % a la mitad), así que las colas no invalidan el cálculo, pero sí confirman que el punto estimado es frágil.
- R33, R34 y R30 tienen, cada uno, un histórico que no sobrevive al α familiar (p = 0,0064; 0,0054; 0,033). El forward no confirma un edge ya probado: es la primera prueba limpia.

---

## 3. Potencia a 5.002 sesiones: observado, mitad y cero

| Escenario | δ/sesión | Δ total 5.002 | Potencia analítica | Potencia iid empírica | Futilidad en 742 | Sesiones esperadas | Años |
|---|---:|---:|---:|---:|---:|---:|---:|
| Observado | 5,908 | 29.553,32 | 100,0 % | 100,0 % | 33,4 % | 3.579 | 14,2 |
| Mitad | 2,954 | 14.776,66 | 71,2 % | 71,9 % | 82,3 % | 1.498 | 5,9 |
| Cero | 0,000 | 0,00 | 0,16 % | 0,14 % | 98,9 % | 790 | 3,1 |

- **MDE a 80 %** con 5.002 sesiones: **3,191 $/sesión** (15.958 $ en total). A 90 %: 3,560 $/sesión.
- Con σ ajustada por Newey-West (69,54 $/sesión, inflación 1,17): potencia 99,9 % al observado y **52,0 % a la mitad**; MDE80 3,740 $/sesión.
- **Potencia esperada** integrando la incertidumbre sobre δ: 85,5 % con el posterior plano histórico; 56,0 % centrado en la mitad; **34,1 %** con prior escéptico N(0, 6²); **27,2 %** con N(0, 4²).
- La duración esperada no es 20 años: la futilidad corta pronto si el efecto es nulo o la mitad. Pero si el efecto es el observado, hay 2/3 de probabilidad de llegar a los 20 años.

**Conclusión de la sección:** el diseño está bien dimensionado *si* se cree el +2.139 in-sample. Bajo cualquier escepticismo razonable, la potencia esperada es una moneda al aire y el coste en calendario es de una década o más.

---

## 4. El pilot de 742: no confirma y además puede matar de más

El pilot no es un test de éxito por diseño; su potencia al α final es **40,2 %** al efecto observado y **5,5 %** a la mitad. Eso es correcto: no se diseñó para declarar PASS.

El problema es la futilidad. El umbral `Δ < 3.690` equivale a **4,973 $/sesión**. Con el efecto observado (5,908) y el error estándar a 742 sesiones (2,182 $/sesión), el umbral está a solo **0,43 SE** por debajo:

| Efecto verdadero | P(parar por futilidad en 742) |
|---|---:|
| Observado (5,908) | **33,4 %** |
| Mitad (2,954) | 82,3 % |
| Cero | 98,9 % |

Un tercio de las veces, el pilot detendría un programa cuyo efecto verdadero es exactamente el que se usó para justificarlo. Eso no es prudencia: es un error de calibración del umbral. Un corte de futilidad razonable debería dejar la falsa parada en 10–20 %, lo que exige bajar el umbral (o mover la mirada), no subirlo.

---

## 5. Horizontes alternativos (contraste R33 − R30, σ iid)

| Sesiones | Años | Potencia al observado | Potencia a la mitad | MDE80 ($/sesión) |
|---:|---:|---:|---:|---:|
| 742 | 2,94 | 40,2 % | 5,5 % | 8,284 |
| 1.260 | 5,00 | 71,7 % | 11,7 % | 6,357 |
| 1.500 | 5,95 | 81,5 % | 15,2 % | 5,826 |
| 2.000 | 7,94 | 93,2 % | 23,2 % | 5,046 |
| 2.502 | 9,93 | 97,8 % | 32,0 % | 4,511 |
| **5.002** | **19,85** | **100,0 %** | **71,2 %** | **3,191** |

- Para 80 % de potencia al efecto observado bastan **1.459 sesiones** (5,8 años).
- Para 80 % a la mitad hacen falta **5.835 sesiones** (23,2 años): el 5.002 se queda corto y ofrece el 71,2 %.
- No hay atajo que preserve la potencia al efecto observado con un α de 0,0016 y esta varianza. La elección real es **cuánto horizonte se está dispuesto a pagar**, no qué fórmula usar.

---

## 6. Lo que el diseño no responde

1. **La pregunta de rentabilidad no es R33 − R30.** El contraste primario compara dos puntos adyacentes de la misma vecindad; la decisión de despliegue es si 0,33 supera a la config viva 0,382. Ese contraste es **13,669 $/sesión**, 2,3× el primario: 602 sesiones para 80 % al observado y 2.405 a la mitad; el pilot de 742 ya daría **89,7 %** al observado (19,9 % a la mitad).
2. **G12 contra R30 puede fallar aunque 0,33 sea una mejora real** sobre la config actual, porque exige batir a un vecino casi equivalente. Es una prueba de robustez de la vecindad, no de rentabilidad.
3. **Los gates G0–G9 no están modelados.** La probabilidad de `PASA_R33` es menor que la potencia de G12; y bajo efecto cero el riesgo de falso PASS es ≤ 0,16 %, pero el riesgo de `INCONCLUSO` es alto.
4. **Estacionariedad:** 5.002 sesiones son 19,85 años; la historia disponible son 1,4 años. El diseño asume que el edge, el régimen de volatilidad, la liquidez y la microestructura se mantienen dos décadas. Esa es la hipótesis más fuerte de todo el plan y no se testea.

---

## 7. Decisión

**No ejecutar el 5.002 tal como está.** No por falta de potencia al punto in-sample —ahí es 100 %—, sino porque:

- el punto in-sample no es significativo con corrección de autocorrelación (p = 0,053) y está seleccionado de la vecindad 0,28–0,34;
- 19,85 años exceden la vida plausible del edge y de la config;
- el pilot tiene 33,4 % de falsa parada al efecto que pretende proteger;
- el contraste primario responde a la pregunta de vecindad, no a la de rentabilidad.

**Si el objetivo es una confirmación binaria a 20 años y se acepta ese horizonte, el diseño sí está potenciado al efecto observado (100 %) y razonable a la mitad (71 %).** La decisión es entonces una preferencia sobre el tiempo, no un defecto estadístico. Pero esa no es la lectura que recomiendo.

### Opciones, en orden

| # | Opción | Qué cambia | Potencia | Coste | Riesgo |
|---:|---|---|---|---|---|
| **1 (recomendada)** | Pre-registro v1.1 con **primario R33 − viva 0,382**; R34/R30 como robustez/control; pilot 742 con futilidad recalibrada; confirmatorio a 2.405 sesiones | Contraste decision-relevant y más potente; nueva muestra limpia | 80 % a la mitad; ~100 % al observado | 9,5 años (2.405 sesiones); 2,4 años si bastara el efecto observado (602) | Cambia la hipótesis pre-registrada: exige un pre-registro nuevo, no una edición del v1.0 |
| 2 | Mantener R33 − R30 y 5.002, pero **bajar la futilidad** para que la falsa parada al observado sea ≤10 % | Corrige el filtro; conserva la hipótesis | 100 % obs / 71 % mitad | 20 años si el efecto es real | Sigue siendo 20 años y una pregunta de vecindad |
| 3 | No hacer forward nuevo: usar el pilot como descripción y decidir con la historia + auditoría de ejecución | Cero espera adicional | — | 0 | Sin confirmación; se mantiene el 8765 |

La opción 1 es la única que alinea el test con la misión (rentabilidad frente al incumbent), reduce el horizonte a algo defendible y conserva R34/R30 para lo que sirven: robustez y control, no promoción.

**Condición de reversión:** si el usuario prefiere la confirmación de 20 años y acepta el 33,4 % de falsa parada, la opción 2 es coherente; el memo no la declara inválida, solo la considera dominada por coste/beneficio.

---

## 8. Qué no dice este memo

- No repricea la estrategia ni valida 0,33: usa las cifras históricas ya publicadas.
- No estima la probabilidad de `PASA_R33` (requiere modelar G0–G11, DD, bloques y concentración).
- No mide el coste 2× de R34/R30 (sigue sin medirse; el forward lo mediría).
- No autoriza ningún cambio en el 8765, ni promoción, ni LIVE, ni apertura de H1.
- No ejecuta el forward: solo decide sobre su diseño.

---

## 9. Controles y trazabilidad

- **8765:** no consultado, no reiniciado, no modificado; `profiles/live_8765/config.json` no se leyó en este acto.
- **Datos:** solo trades y calendario ya existentes; ninguna señal, fill ni P&L recalculado.
- **H1:** no abierto.
- **Salidas:** `reports/potencia_forward_5002_20261205/potencia_forward_5002.py` (SHA-256 `5ceee1e8…5fedd1`) y `potencia_forward_5002.json` (SHA-256 `0118b7ab…f98432`).
- **Comando:** `python reports/potencia_forward_5002_20261205/potencia_forward_5002.py`.

**Veredicto de este acto:** el 5.002 está potenciado al efecto observado y al 71 % a la mitad, pero el efecto observado no es significativo, el horizonte no es creíble y la futilidad del pilot tiene 1/3 de falsa parada. **No ejecutarlo como está; recalibrar con el pre-registro v1.1.**
