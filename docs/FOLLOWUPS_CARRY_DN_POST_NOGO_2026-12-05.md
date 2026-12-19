# Follow-ups del carry delta-neutral tras el NO-GO — ranking y justificación

| Campo | Valor |
|---|---|
| **ID** | `FU-CARRY-DN-2026-12-05-01` |
| **Fecha** | 2026-12-05 |
| **Estado** | **PROPUESTA — nada ejecutado** |
| **Decisión que sirve** | `DR-CARRY-DN-2026-12-05-01` (NO-GO) |
| **Naturaleza** | Backlog de diseño y medición. **No** autoriza OOS, backtests, runs, órdenes ni cambios en el 8765 |
| **Base de evidencia** | 59 meses / 5.385 eventos; OOS sellado truncado en 3.241 marcas; gates E1–E8; red team causal PASS |
| **Regla de lectura** | El ranking ordena valor esperado de información, no autorización. Cada ítem exige su propio pre-registro antes de mirar resultados |

---

## 1. Cómo se lee este documento

El NO-GO dejó un fallo claro (margen) y una economía fina (~3,9 %/año sobre equity tras coste base). Los follow-ups no son "cosas que probar": son **preguntas que cambian una decisión**. Cada ítem declara qué decisión mueve, qué evidencia lo cerraría y qué lo mataría.

Tres reglas gobiernan el orden:

1. **Primero se fija el listón, después se gasta.** Sin un hurdle de retorno declarado antes de ver resultados, cualquier rediseño de margen se puede celebrar por sobrevivir aunque el retorno no pague el riesgo. Eso es F01.
2. **La relectura solo puede falsar; confirmar exige datos nuevos.** Un rediseño medido sobre las mismas 5.385 marcas puede demostrar que una estructura *no* sirve, pero no que sirva. La confirmación vive en la Ola C.
3. **El techo del 1× isolated es ~4,2 %/año** (funding neto sobre 25.000 de nocional, dividido por 49.925 de capital). Ningún arreglo de margen sube el numerador: para pasar de ahí hay que liberar capital (F03), apalancar el spot (F10), cambiar la distribución de carry (F05/F07/F14) o capar la cola (F13, que no sube el retorno esperado). Los ítems que ignoran esto se ordenan por debajo.

---

## 2. Rúbrica de ranking

Puntuación 1–5 por criterio; peso indicado. `score = Σ peso × puntuación`.

| Criterio | Peso | 1 | 3 | 5 |
|---|---:|---|---|---|
| **D1 Decisividad** | 0,30 | no cambia ninguna decisión | ajusta un gate | puede cerrar o abrir el programa |
| **D2 Información nueva** | 0,20 | relee lo mismo | fuente o ventana nueva parcial | régimen, venue o activo nuevos |
| **D3 Coste/plazo (inverso)** | 0,15 | meses y datos caros | semanas | días, sin datos nuevos |
| **D4 Riesgo de sobreajuste (inverso)** | 0,15 | tuning sobre la muestra vista | fórmula con parámetros a fijar | medición o regla sin parámetros libres |
| **D5 Desbloqueo** | 0,10 | aislado | habilita un ítem | habilita la ola siguiente |
| **D6 Ejecutable sin OOS ni 8765** | 0,10 | requiere OOS | requiere datos nuevos | solo lectura/derivado |

Desempate: D1, luego D2, luego ID.

---

## 3. Ranking

| # | ID | Follow-up | Clase | Ola | D1 | D2 | D3 | D4 | D5 | D6 | **Score** |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | **F01** | Hurdle y economics del carry-only | NUEVO | A | 5 | 2 | 5 | 5 | 5 | 5 | **4,40** |
| 2 | **F13** | Cobertura de cola del rally del perp | NUEVO | C | 5 | 4 | 3 | 3 | 4 | 4 | **4,00** |
| 3 | **F02** | Política de margen isolated y capital mínimo | conocido, reformulado | B | 5 | 3 | 4 | 2 | 5 | 5 | **4,00** |
| 4 | **F03** | Portfolio margin con spot como colateral | sensibilidad → diseño | C | 5 | 3 | 3 | 3 | 5 | 4 | **3,90** |
| 5 | **F04** | Sizing condicionado a volatilidad | NUEVO | B | 4 | 3 | 4 | 3 | 4 | 5 | **3,75** |
| 6 | **F05** | Validez externa en otra venue | NUEVO | C | 4 | 5 | 2 | 4 | 3 | 3 | **3,70** |
| 7 | **F06** | Rebalanceo de delta | NUEVO | B | 4 | 3 | 4 | 3 | 3 | 5 | **3,65** |
| 8 | **F14** | Cash-and-carry con futuros datados | NUEVO | C | 4 | 4 | 2 | 4 | 4 | 3 | **3,60** |
| 9 | **F15** | Custodia, stablecoin y riesgo de contraparte | NUEVO | C | 3 | 2 | 4 | 5 | 4 | 5 | **3,55** |
| 10 | **F07** | Cesta multi-activo (BTC/ETH/SOL) | NUEVO | C | 4 | 5 | 1 | 3 | 4 | 3 | **3,50** |
| 11 | **F08** | Filtro de régimen de funding | NUEVO | B | 4 | 3 | 3 | 2 | 4 | 5 | **3,45** |
| 12 | **F09** | Captura de funding por timing de entrada/salida | NUEVO | B | 3 | 3 | 4 | 4 | 2 | 5 | **3,40** |
| 13 | **F10** | Financiación de la pata spot | NUEVO | C | 3 | 2 | 4 | 4 | 2 | 5 | **3,20** |
| 14 | **F11** | Paquete de replicación, sello append-only y auditoría externa | deuda conocida | D | 2 | 3 | 3 | 5 | 4 | 4 | **3,20** |
| 15 | **F12** | Modularización del motor y tests dorados | deuda conocida | D | 1 | 1 | 4 | 5 | 2 | 5 | **2,55** |

F13 y F02 empatan a 4,00: F13 va antes porque su D2 es 4 (datos de opciones nuevos) frente a 3 (misma muestra).

**Lectura del orden:** los cuatro primeros atacan el fallo o el denominador. F01 fija el listón; F13 capa el modo de fallo concreto (perp subiendo con wallet consumido) a cambio de una prima; F02 cuantifica la frontera de capital en isolated y la cierra si no llega; F03 es la única estructura de la evidencia que recorre las 5.385 marcas sin liquidar y puede liberar el wallet. F05/F07 compran información realmente nueva y por eso pesan, pero su coste y su dependencia de autorización OOS los bajan. F14 es la alternativa clásica, pero sin cross-colateral reproduce el fallo de F02; su valor real es combinada con F03.

---

## 4. Mapa de dependencias

```
F01 (hurdle/techo) ──┬──> F02 (margen isolated) ──> K2
                     ├──> F03 (portfolio margin) ──> K3
                     ├──> F13 (cola) / F14 (futuros)
                     └──> F05 (otra venue) ──> F07 (multi-activo)
F02|F03 ──> F05           (F05 necesita una de las dos estructuras supervivientes)
F02|F03 ──> F15           (custodia se evalúa sobre la estructura que vaya a operar)
F08 ──> F09
F11/F12 (confianza) ── después de F01–F05, no antes
```

Ningún ítem de la Ola B puede confirmar: solo falsar. La confirmación de cualquier rediseño requiere Ola C y autorización explícita.

---

## 5. Fichas

### F01 — Hurdle y economics del carry-only · NUEVO · 4,40

**Pregunta que decide:** ¿el carry, sin la plusvalía del spot, paga el capital que consume y el riesgo que toma?

**Por qué ahora:** el informe midió gates, no atractivo. Las cifras ya selladas bastan para ver que el neto base es 1.938 USD/año (3,88 %) sobre 49.925, solo **188 USD/año** por encima del do-nothing 4 %/3 % y **59 USD/año por debajo** de una T-bill plana al 4 %. Si el listón es 8 %/año, el diseño actual no lo alcanza ni sin liquidar: el techo del 1× isolated es ~4,2 %/año.

**Diseño:** (a) fijar el hurdle antes de calcular nada: propuesta 8 %/año sobre capital comprometido, 6 % en estrés 2×, DD de margen ≤ 5 %, 0 liquidaciones; (b) recalcular el carry-only sobre las cifras selladas separando funding, basis y costes, con la corrección del déficit no cargado (325,99); (c) publicar la tabla de sensibilidad al hurdle (6/8/10 %) y al spread (1/3/5 pp); (d) declarar qué tendría que cambiar para superarlo: más funding por nocional, menos capital por nocional o menos costes; (e) escribir el techo aritmético del 1× y quién puede romperlo.

**Gates:** la tabla debe reproducir 6.149,83 de funding neto, 5.730,71 de neto base, 6.143,94 de neto con déficit cargado y 8,32 % de break-even. Si no reproduce, el ítem se detiene y se revisa la aritmética.

**Kill:** si el hurdle declarado supera el techo del 1× isolated (~4,2 %/año), el diseño 1× isolated se cierra **por aritmética**, no por margen; solo quedan F03/F05/F07/F10/F13/F14 (K1).

**Coste:** 1–2 días, sin datos nuevos. **Riesgo:** ninguno de sobreajuste; es una regla, no un parámetro.

---

### F13 — Cobertura de cola del rally del perp · NUEVO · 4,00

**Pregunta:** ¿se puede capar la pérdida del perp en un rally pagando una prima que salga del propio carry?

**Por qué:** el modo de fallo medido no es un crash, es **el perp subiendo con el wallet consumido** (§3.6 del decision record). Un call/call spread sobre BTC, dimensionado al nocional, convierte esa pérdida en una prima conocida y ataca el mecanismo directamente, no el síntoma.

**Diseño:** cobertura 1:1 con el nocional; strikes y tenor declarados antes (p. ej. 20 %/40 % OTM a 90 días); datos de opciones Deribit; coste de prima contra funding capturado; medir wallet path, distancia mínima y neto con 2× costes; comparar contra el baseline sin cobertura. Reporting separado del coste de la prima y del carry.

**Gates:** 0 liquidaciones; distancia mínima ≥ 5 %; prima ≤ 50 % del funding neto; neto sobre capital comprometido ≥ hurdle declarado (R6) con 2× costes.

**Kill:** si la prima se come > 50 % del funding o no evita la liquidación, no es cobertura: es un coste que empeora el carry.

**Coste:** ~2 semanas (datos + pricing). **Riesgo:** medio; strikes, tenor y sizing se declaran antes de mirar el resultado.

---

### F02 — Política de margen isolated y capital mínimo · conocido, reformulado · 4,00

**Pregunta:** ¿cuánto capital, y con qué regla ex-ante, habría sobrevivido las 5.385 marcas sin liquidar?

**Por qué:** es el fallo vinculante. La posición llegó a 0,5988 % de distancia en la malla y a −2,2064 % intrabar con un wallet de 2.529,30 que se agotó. "Más colateral" no es una política: es una cifra elegida después de ver el breach. Además, en isolated el retorno está topado: añadir wallet baja el retorno sobre capital.

**Diseño:** comparar tres reglas declaradas antes de correr: (i) nocional tal que `mm + z·σ_8h ≤ 1` con `z` fijado (p. ej. 3); (ii) nocional ≤ α × wallet con α fijo; (iii) rescate por regla (aportar cuando la distancia < 8 %, retirar cuando > 20 %). Para cada una: capital total comprometido (incluidos rescates), mínimo de wallet, distancia mínima, neto y retorno sobre capital comprometido. Reportar la frontera completa, no un `k` óptimo.

**Gates:** 0 liquidaciones; distancia ≥ 5 % en malla e intrabar; capital comprometido declarado; neto ≥ 8 %/año sobre ese capital (R6) — que en isolated no se alcanza, y ese es el resultado esperado.

**Kill:** si el capital necesario supera 2× el inicial y el neto queda por debajo del hurdle declarado (R6) sobre el capital nuevo, el diseño isolated se cierra (K2).

**Coste:** 3–5 días sobre series selladas. **Riesgo:** alto de sobreajuste si se elige `z`/`α` mirando el resultado; por eso la fórmula se fija antes y se reporta la frontera.

---

### F03 — Portfolio margin con spot como colateral · sensibilidad → diseño · 3,90

**Pregunta:** ¿la única estructura que recorre las 5.385 marcas sin liquidar (85,96 % de seguridad mínima) es implementable en una venue real, y a qué coste de capital?

**Por qué:** la sensibilidad cross ya existe y es la única que no rompe; pero está fuera del pre-registro y no usa reglas de venue. Sin reglas verificadas no es evidencia, es una pista. Además es la vía que libera el wallet y hace alcanzable el hurdle del 8 % sobre 25.000 de equity.

**Diseño:** (a) memo de capacidades: Binance Portfolio Margin, Bybit UTA, OKX — ratios por activo, admisibilidad del spot como colateral, método de liquidación, mínimos y coste; (b) re-modelo con los ratios exactos de una venue elegida, sin parámetros libres; (c) comparar contra F02 con el mismo denominador (capital comprometido).

**Gates:** reglas documentadas con fuente y fecha; 59 meses sin liquidación; seguridad mínima ≥ 25 % (umbral declarado por debajo del 85,96 % observado, para no ajustarlo a la muestra); retorno sobre capital comprometido ≥ 8 %/año.

**Kill:** si ninguna venue admite spot como colateral para BTC a 50k, o el re-modelo liquida, la rama cross muere (K3).

**Coste:** 1 semana (memo) + 1 semana (re-modelo). **Riesgo:** bajo de sobreajuste; alto de disponibilidad de reglas públicas actualizadas.

---

### F04 — Sizing condicionado a volatilidad · NUEVO · 3,75

**Pregunta:** ¿un shock declarado en unidades de volatilidad (no un 5 % fijo) habría evitado la liquidación sin destruir el retorno?

**Por qué:** E5 usa +5 % plano, que es arbitrario. La distancia de 0,5988 % sugiere que el problema no fue un shock extremo, sino un wallet pequeño para la volatilidad del momento.

**Diseño:** definir el shock como cuantil histórico de retornos 8 h (99 %) o `z·σ_8h` con EWMA, calculado **solo con datos hasta t**; dimensionar el nocional para sobrevivir ese shock; reportar cuántas fechas habrían requerido reducir tamaño y cuánto funding se pierde por hacerlo.

**Gates:** 0 liquidaciones con el shock condicional; reducción media de nocional declarada; funding capturado ≥ 80 % del original.

**Kill:** si la reducción de nocional necesaria para sobrevivir deja el funding por debajo del hurdle de F01, el sizing no salva la economía.

**Coste:** 3–4 días. **Riesgo:** medio; el cuantil y la ventana EWMA son parámetros, se fijan antes.

---

### F05 — Validez externa en otra venue · NUEVO · 3,70

**Pregunta:** ¿la liquidación de 2024-12 es un artefacto de Binance o del diseño?

**Por qué:** un solo activo y una sola venue no permiten separar mecánica de mercado de mecánica de plataforma. Si el mismo diseño sobrevive en Bybit/OKX con sus reglas, el NO-GO es de esta implementación; si también liquida, es del carry 1×.

**Diseño:** mismo pre-registro, misma regla, funding y spot de otra venue; pasada única; E1–E8 incluido margen con las reglas de esa venue. Requiere descarga nueva y autorización explícita del operador. Depende de que F02 o F03 hayan producido una estructura que sobreviva.

**Gates:** E1–E8; 0 liquidaciones; funding neto ≥ 8,5 %/año sobre nocional; ≥ 60 % de slots positivos.

**Kill:** liquidación en la pasada única → se cierra esa venue sin re-tuning (K5).

**Coste:** 2–3 semanas. **Riesgo:** bajo de sobreajuste (pasada única); alto operativo (datos y reglas).

---

### F06 — Rebalanceo de delta · NUEVO · 3,65

**Pregunta:** ¿el "delta-neutral" lo es? Hoy el delta deriva con el basis y no se rebalancea.

**Por qué:** el pre-registro usa una entrada y una salida, sin rebalanceo. Eso deja una exposición direccional residual que el nombre de la estrategia oculta y que puede explicar parte del path del wallet.

**Diseño:** política de rebalanceo por banda (`|delta| > 2 %` → ajustar), coste de turnover con comisión y slippage, y comparación de neto, DD de margen y funding capturado contra la versión sin rebalanceo. Sobre series selladas, con la banda fijada antes.

**Gates:** `|delta| ≤ 2 %` en ≥ 95 % de las marcas; neto 2× > 0; sin liquidación.

**Kill:** si el turnover se come > 25 % del funding, el rebalanceo no es viable a este tamaño.

**Coste:** 3–5 días. **Riesgo:** medio; la banda es un parámetro, se declara antes.

---

### F14 — Cash-and-carry con futuros datados · NUEVO · 3,60

**Pregunta:** ¿un futuro trimestral elimina el path de funding y fija el basis?

**Por qué:** el funding es incierto, se paga cada 8 h y consume wallet; un futuro datado fija el basis al entrar y no paga funding. Pero el margen sigue existiendo: sin cross-colateral, el rally del futuro reproduce el mismo fallo que el perp.

**Diseño:** mismo nocional, futuro trimestral, roll a vencimiento; P&L = basis de entrada − basis de salida + efecto del roll; margen con reglas de la venue; comparación contra el perp con el mismo denominador. Declarar el basis anualizado antes de mirar el resultado.

**Gates:** 0 liquidaciones (con portfolio margin); basis anualizado ≥ funding neto del baseline; neto 2× > 0.

**Kill:** si el basis anualizado queda por debajo del hurdle declarado (R6) o el margen liquida sin cross, no sustituye al perp; se archiva como variante.

**Coste:** ~3 semanas (datos de futuros + roll). **Riesgo:** bajo de sobreajuste; alto de datos y de modelado del roll.

---

### F15 — Custodia, stablecoin y riesgo de contraparte · NUEVO · 3,55

**Pregunta:** ¿dónde se pueden dejar 50.000 USD sin convertirlos en riesgo de contraparte total?

**Por qué:** el estudio modela precio y margen, no la custodia. FTX aparece como escenario de precio, no como freeze de retiradas; un depeg de USDT o un bloqueo de retiros puede costar el capital, no solo el margen. Para un carry que vive dentro de una exchange, es el riesgo de cola que ningún gate cubre.

**Diseño:** memo de custodia por venue (prueba de retirada, segregación, seguro o fondo, jurisdicción); reparto entre dos venues y entre USDC/USDT; límite de exposición por contraparte; test de retirada documentado antes de asignar capital.

**Gates:** retirada de prueba completada en < 24 h; exposición por contraparte ≤ 50 % del capital; stablecoin con mecanismo y reservas verificables.

**Kill:** si no hay una combinación aceptable a 50k, no se despliega aunque el resto pase (K6).

**Coste:** 1 semana (memo + prueba de retirada). **Riesgo:** ninguno de sobreajuste; es un límite operativo, no un parámetro.

---

### F07 — Cesta multi-activo (BTC/ETH/SOL) · NUEVO · 3,50

**Pregunta:** ¿el funding de BTC es un régimen o un activo? ¿Una cesta diversifica el riesgo de cola de margen?

**Por qué:** el evento que tumbó la estrategia fue un rally de BTC con wallet consumido. Una cesta no elimina el riesgo de correlación en estrés, pero diversifica el funding y el timing de los blow-offs.

**Diseño:** mismo diseño y misma regla por activo, capital agregado con presupuesto de margen común; reportar correlación de funding, correlación de retornos y el peor mes conjunto. Requiere datos nuevos y autorización OOS.

**Gates:** E1–E8 agregados; 0 liquidaciones a nivel cartera; funding neto ≥ 8,5 %/año; el peor activo no aporta > 50 % del P&L.

**Kill:** si la correlación en estrés > 0,8 y el margen agregado no mejora, la cesta no diversifica y se descarta.

**Coste:** 4–6 semanas. **Riesgo:** alto de selección (elegir activos después de ver resultados); se fija la cesta antes.

---

### F08 — Filtro de régimen de funding · NUEVO · 3,45

**Pregunta:** ¿entrar solo cuando el funding paga (y salir cuando deja de pagar) mejora el carry por unidad de margen?

**Por qué:** 821 de las 5.385 marcas tuvieron funding negativo (15,2 %); en las 3.241 ejecutadas fueron **444 (13,7 %)**. La estrategia mantuvo la posición en todas. Un filtro de régimen podría subir el funding capturado y reducir el tiempo de exposición al riesgo de rally.

**Diseño:** regla declarada antes (p. ej. entrar si funding realizado > 0 y media móvil de 3 slots > 0; salir si 2 slots negativos consecutivos), medida sobre las series selladas, con coste de entrada/salida por cada cambio y comparación contra buy-and-hold del carry.

**Gates:** funding capturado por unidad de margen-día ≥ baseline; neto ≥ baseline; DD de margen ≤ baseline.

**Kill:** si el filtro reduce el funding capturado o dispara el turnover, se descarta.

**Coste:** 3–4 días. **Riesgo:** alto; es la puerta clásica al overfit de señales. Se declara una sola regla, sin barrido.

---

### F09 — Captura de funding por timing de entrada/salida · NUEVO · 3,40

**Pregunta:** ¿cuánto del funding programado se captura realmente, y cuánto se paga por entrar o salir en el momento equivocado del ciclo de 8 h?

**Por qué:** T4 ya demostró que la entrada es en la apertura siguiente y el primer cobro en t+8h. Falta medir la **tasa de captura**: funding recibido / funding programado en el periodo de tenencia, y el coste de entrar justo antes de un pago negativo.

**Diseño:** contabilidad por evento: funding programado en cada slot de tenencia, funding efectivamente acreditado, diferencia por timing de entrada/salida; simular dos políticas (entrar tras el pago, salir antes del pago) con sus costes.

**Gates:** la suma de funding por evento reconcilia con 6.224,83 ± 1e-6; la política alternativa no mejora el neto solo por desplazar el coste.

**Kill:** si la captura ya es ≈ 100 % y el timing no aporta, se cierra como no-issue.

**Coste:** 2–3 días. **Riesgo:** bajo; es contabilidad, no selección.

---

### F10 — Financiación de la pata spot · NUEVO · 3,20

**Pregunta:** ¿el carry sigue pagando si el spot se compra con préstamo en vez de con caja?

**Por qué:** el diseño actual inmoviliza 25.000 de caja. Un cash-and-carry financiado puede liberar capital y romper el techo del 1×, pero añade un coste de préstamo que compite directamente con el funding. Es la variante clásica del trade y no está medida.

**Diseño:** tasas de préstamo de stablecoin/cripto por venue y tramo, LTV y llamadas de margen; recalcular el coste total y el retorno sobre capital propio (no sobre capital bruto).

**Gates:** coste de préstamo declarado con fuente; retorno sobre capital propio ≥ hurdle de F01; sin llamada de margen en la ventana.

**Kill:** si el coste de préstamo ≥ funding neto, la variante no existe económicamente.

**Coste:** 1 semana (tasas + modelo). **Riesgo:** bajo de sobreajuste; alto de disponibilidad de tasas históricas.

---

### F11 — Paquete de replicación, sello append-only y auditoría externa · deuda conocida · 3,20

**Pregunta:** ¿puede un tercero reproducir el NO-GO sin confiar en este equipo?

**Por qué:** `third_party_audit=NOT_PERFORMED` y el directorio sellado fue re-sellado externamente dos veces (17 → 22 entradas). La trazabilidad actual depende de un sidecar que puede cambiar; eso es un riesgo de credibilidad, no de cálculo.

**Diseño:** (a) paquete de replicación con entorno fijado y un comando; (b) manifiesto append-only con firmas separadas del árbol de trabajo, de modo que un re-sellado externo sea detectable y atribuible; (c) auditoría externa del paquete, no del resultado.

**Gates:** un tercero reproduce 6.469,93 / 6.224,83 y los 8 gates; el manifiesto detecta cualquier entrada añadida.

**Kill:** no aplica; es infraestructura. Si la auditoría externa encuentra una discrepancia, se activa R4 del decision record.

**Coste:** 1–2 semanas. **Riesgo:** ninguno de sobreajuste.

---

### F12 — Modularización del motor y tests dorados · deuda conocida · 2,55

**Pregunta:** ¿se puede cambiar una regla sin romper otra?

**Por qué:** el script del Paso 2 concentra ~84 KB, fórmulas duplicadas y render por f-strings. La auditoría lo calificó de mantenibilidad, no de corrección. Importa si F02–F09 van a tocar el motor; no importa si el programa se cierra en F01.

**Diseño:** separar datos, motor de margen, gates y render; tests dorados con los valores sellados (6.469,93; 6.224,83; 55,63; 0,5988 %; −2,2064 %; 37).

**Gates:** los tests dorados pasan sin cambiar ningún número.

**Kill:** no aplica. **Coste:** 1 semana. **Riesgo:** de regresión; por eso los dorados van primero.

---

## 6. Oleadas y secuencia

| Ola | Qué incluye | Requisito | Qué puede concluir |
|---|---|---|---|
| **A — listón** | F01 | ninguno; solo cifras selladas | si el carry 1× isolated está cerrado por aritmética |
| **B — rediseño sobre la muestra sellada** | F02, F04, F06, F08, F09 | pre-registro de medición; sin OOS | **solo falsar**: qué estructuras no sirven |
| **C — información nueva** | F03, F05, F07, F10, F13, F14, F15 | datos/reglas nuevos + autorización del operador | confirmar o refutar fuera de la muestra vista |
| **D — confianza** | F11, F12 | después de A–C | reproducibilidad y mantenibilidad |

**Secuencia recomendada:** F01 primero y sola. Si el hurdle queda por encima del techo del 1× isolated (~4,2 %/año), K1 cierra esa rama por aritmética; **F02 se ejecuta igualmente**, pero solo como frontera de capital y baseline de F03, no como candidata. Después, F03 (denominador) y F13 (cola) son las dos vías que pueden cambiar el resultado; F05/F07/F14 atacan el numerador y solo se prueban sobre una estructura que ya sobreviva. F15 corre en paralelo a F03: sin custodia aceptable no hay despliegue aunque el resto pase.

---

## 7. Descartados y por qué

| Idea | Por qué no |
|---|---|
| Subir leverage para mejorar el retorno | Empeora E4/E5 y acelera exactamente el mecanismo que liquidó (wallet consumido con el perp subiendo); el leverage efectivo ya era 1,0 |
| Bajar el shock de 5 % a 3 % | Cambia el umbral para aprobar, no el riesgo; el fallo ya está en la malla (0,5988 %) |
| Elegir `z`/`α` de sizing después de ver el breach | Sobreajuste sobre la muestra que define el fallo |
| Usar 2021 como validación | Fuera de alcance por decisión; sería un dataset nuevo con su propio pre-registro (R9) |
| Modelos de ML sobre funding | 5.385 puntos, 821 slots negativos y una sola liquidación: varianza insuficiente y sin teoría |
| Maker rebates | Sin order book ni L2 no es estimable; sería una promesa, no una medición |
| Añadir altcoins ya | Multiplica el problema de margen antes de resolverlo (va después de F02/F03) |
| "Esperar a que el funding suba" | No es un experimento ni una decisión |
| Cambiar a marcas de 4 h o 1 h | No cambia la economía; solo la resolución del mismo path |
| Cortar la muestra en 2024-11 | Elimina el evento que define el riesgo y convierte el backtest en publicidad |
| Cross-margin como rescate sin reglas de venue | La sensibilidad de 85,96 % no es un modelo de venue; es F03 o nada |
| Releer los gates con otros umbrales | Ya está incorporado al NO-GO; no es evidencia nueva |
| Presentar 6.469,93 como neto limpio | Incluye 325,99 de déficit no cargado; el neto económico es 6.143,94 |

---

## 8. Criterios de cierre del programa

| ID | Condición | Efecto |
|---|---|---|
| **K1** | F01: el hurdle declarado supera el techo del 1× isolated (~4,2 %/año) | Cerrar el carry 1× isolated por aritmética; quedan F03/F05/F07/F10/F13/F14 |
| **K2** | F02: capital necesario > 2× inicial y neto < hurdle declarado (R6) sobre capital nuevo | Cerrar la rama isolated |
| **K3** | F03: ninguna venue admite spot como colateral a este tamaño, o el re-modelo liquida | Cerrar la rama portfolio margin |
| **K4** | F05/F07/F14: funding neto < 6 %/año sobre nocional en ventanas nuevas | Cerrar la tesis de carry, no solo el diseño |
| **K5** | Cualquier liquidación en una pasada OOS pre-registrada | Cerrar ese diseño sin re-tuning; no se repite la pasada |
| **K6** | F15: ninguna combinación de custodia/stablecoin aceptable a 50k | No desplegar aunque el resto pase |

K1–K3 y K6 pueden ejecutarse sin OOS. K4–K5 requieren autorización explícita y no forman parte de este documento.

---

## 9. Lo que este documento no hace

- No ejecuta OOS, backtest, replay, forward ni paper.
- No toca el 8765, su config, su DB, el holdout ni los freezes.
- No firma el pre-registro de ejecución: sigue en `DRAFT_UNSIGNED`.
- No convierte el cross-margin en evidencia: lo deja como hipótesis de diseño (F03).
- No promete que algún follow-up vaya a cambiar el veredicto; varios están diseñados para cerrarlo.
