# Decision record — NO-GO del carry delta-neutral (BTC, 1×, isolated)

| Campo | Valor |
|---|---|
| **ID** | `DR-CARRY-DN-2026-12-05-01` |
| **Fecha** | 2026-12-05 |
| **Estado** | **ACEPTADO — NO-GO** |
| **Decisión** | No firmar, no ejecutar y no asignar capital al carry delta-neutral BTC 1× en su diseño actual |
| **Sustituye a** | Ninguno |
| **Sustituido por** | Ninguno |
| **Autoriza** | El usuario, para documentar el veredicto y rankear follow-ups. **No** autoriza OOS, backtests, runs, cambios de config ni escrituras en el 8765 |
| **Alcance** | Solo escritura documental. Sin replay, sin órdenes, sin API, sin escritura en DB, freezes u holdout |
| **Evidencia madre** | `STEP2_ECONOMIC_VALIDITY_20261205.json` (`5d16db78…`), `REDTEAM_CAUSAL_20261205.json` (`9401f5ed…`), `INFORME_STEP2_20261205.md` (`6eda83c0…`) |
| **Pre-registro** | `CARRY-DN-FULL-PNL-20261205-01` rev. 4 + AMEND-01 (sellado, no se modifica); `carry-execution-prereg-v1` en `DRAFT_UNSIGNED` |
| **Follow-ups** | `docs/FOLLOWUPS_CARRY_DN_POST_NOGO_2026-12-05.md` (`FU-CARRY-DN-2026-12-05-01`) |

---

## 1. Decisión

**El carry delta-neutral BTC 1× en margen aislado queda en NO-GO.** No se firma el pre-registro de ejecución, no se autoriza una pasada OOS nueva y no se asigna capital. La posición liquidó dentro de la ventana oficial: el fallo no es de señal, de datos ni de coste de capital, es de **margen path-dependent**.

La decisión tiene tres partes inseparables:

1. **Veredicto cerrado:** el NO-GO del Paso 2 se acepta como resultado del programa en su diseño actual. No se reabre releyendo la misma ventana.
2. **Nada se ejecuta:** `carry-execution-prereg-v1` permanece en `DRAFT_UNSIGNED` con `execution_authorized=false` y `oos_authorized_now=false`. El pre-registro firmado rev. 4 y su freeze no se tocan.
3. **La carga de la prueba queda escrita:** solo **R9, R11 y R12** (muestra nueva) pueden reabrir el veredicto. R5–R8 y R10 se miden sobre la ventana ya vista: pueden cerrar una rama o corregir una medición, y como máximo ganan un OOS nuevo pre-registrado. R8 usa datos nuevos (mark price 1 m) pero solo corrige E4 en la misma ventana; no reabre la economía. Ningún criterio autoriza por sí mismo ejecutar ni desplegar.

La razón no es que el carry "no funcione" en abstracto: es que **esta implementación no sobrevive su propio margen y, además, su economía anual está topada por la estructura**. Un arreglo de margen que solo añada capital baja el retorno sobre capital; el techo del 1× isolated (~4,2 %/año) está por debajo del listón razonable (§3.8).

---

## 2. Qué se midió

### 2.1 Perímetro y integridad

Universo oficial `CARRY-DN-59M-20261205`: **59 meses** (2022-01 .. 2026-11), **5.385 eventos** (5.295 históricos + 90 de 2026-11), marcas cada 8 h en 00/08/16 UTC, reparto 1.795/1.795/1.795. Verificación independiente: 59/59 meses, 5.385/5.385 filas, 0 duplicados, 0 faltantes, 0 huecos, 0 diferencias de tasa > 1e-12, 59/59 `.CHECKSUM` oficiales OK, `calc_time` con offset máximo 31 ms. `third_party_audit=NOT_PERFORMED`.

| Insumo | SHA-256 | Contra freeze |
|---|---|---|
| Spot 8 h | `b03b9a687f13468be8eaea5c57109887f14b98d4cad5f69550c3c696b587c796` | OK |
| Perp 8 h | `f68330a3aeda75fb98af2b2fe2e311b5a18f9d75b867978dcbbb1d5347fbb8e7` | OK |
| Funding | `11687bf67a2af8b979cd4b6d4a332497cbba5ef399ed9661f5a6ea5918507dd3` | OK |
| Manifiesto de ejecución | `3e9e49695fd98db4474d993417de9ccc98a26078cb4bb48acfd1d6a921490cf8` | OK |
| Freeze | `c0b29ddf6bc7cda6926bfb9c163427a67c3e282c81f0d9c465db385c8d4824db` | — |

La replay reproduce el resultado sellado: 3.241 marcas, liquidación en `2024-12-16T00:00:00Z`, funding **6.224,83 USD** (sellado 6.224,83), neto **6.469,93 USD** (sellado 6.469,93). No hay divergencia de motor.

### 2.2 Gates E1–E8

| Gate | Resultado | Valor medido | Umbral |
|---|---|---|---|
| E1_net_positive | PASS | 2.559,38 USD (3.291,07 sin coste de capital) | > 0 |
| E2_cost_stress | PASS | 2.484,38 USD con costes 2× | > 0 |
| **E3_drawdown** | **FAIL** | DD 55,63 USD (**0,11 %** de 50.000) y `liquidation=true` | DD ≤ 10 % **y** sin liquidación |
| **E4_liquidation_distance** | **FAIL** | mínimo **0,5988 %** en la malla de marcas (`2024-12-05T08:00Z`); **−2,2064 %** intrabar con comisión (`2024-12-05T00:00Z`); −1,7199 % sin comisión | ≥ 5 % |
| **E5_shock_5pct** | **FAIL** | **37** liquidaciones con shock de +5 % sobre marcas; primera `2024-11-22T00:00Z` | 0 |
| E6_yearly | PASS | `PASS_SOLO_CONTRAFACTUAL`: 5/5 años positivos en ventana completa; 3 años en la truncada, no evaluable | 3 de 5 |
| E7_funding_positive | PASS | 5.872,34 USD | > 0 |
| E8_funding_go_sensitivity | PASS | 5.396,82 USD | > 0 |

**E3 no falla por el DD.** El DD de equity es 55,63 USD (0,11 %), muy por debajo del límite de 5.000. Falla por la bandera de liquidación. Esa asimetría es informativa (§3.3): la curva de equity no ve el riesgo que mata la posición.

### 2.3 Coste de capital

`coste_neto = 25.000 × (r_op − r_y) × años`, sin doble conteo del buffer (el wallet de 25.000 = 2.500 IM + 22.500 buffer se cuenta una sola vez).

| Escenario | Spread | Coste ejecutado | Neto ejecutado | Años |
|---|---:|---:|---:|---:|
| Sin coste de capital | 0,0 pp | 0,00 | 6.469,93 | 2,9569 |
| **Base (4 % / 3 %)** | **1,0 pp** | **739,22** | **5.730,71** | 2,9569 |
| Estrés (5 % / 0 %) | 5,0 pp | 3.696,10 | 2.773,83 | 2,9569 |
| Break-even ejecutado | 8,32 pp | 6.149,83 | ≈ 0 | 2,9569 |
| Break-even ventana completa | 8,57 pp | 10.527,79 | ≈ 0 | 4,9135 |

El break-even **es exactamente el funding neto sobre el nocional**: 6.149,83 / (25.000 × 2,9569 años) = **8,32 % anual**. La estrategia solo cubre su coste de oportunidad si el spread es ≤ 8,32 pp.

### 2.4 Trayectoria de margen

Modelo: mark-to-market → funding → wallet → MM (0,5 %) → comprobación en la marca → shock intrabar con el `high` de la vela de 8 h. `P* = P0 × (1,9985 + f_t) / (1 + mm + fee_liq)`.

| Variante | Fecha | Marcas | Precio de referencia | High de la barra | Wallet en la marca | Neto |
|---|---|---:|---:|---:|---:|---:|
| Marca (sellado) | `2024-12-16T00:00Z` | 3.240 | 104.460,50 (marca) | — | −325,99 | 6.469,93 |
| Intrabar sin comisión | `2024-12-05T00:00Z` | 3.207 | `P*` 102.830,87 | 104.630,40 | 2.529,30 | 3.291,07 |
| Intrabar con comisión 0,5 % | `2024-12-05T00:00Z` | 3.207 | `P*` 102.321,80 | 104.630,40 | 2.529,30 | 3.291,07 |

En la liquidación de marca no hay `P*`: el wallet ya es negativo en `2024-12-16T00:00Z` y la posición se cierra a la marca (104.460,50). La comisión de liquidación no cambia el neto intrabar: solo adelanta `P*` (102.321,80 vs 102.830,87) y el wallet positivo se agota íntegro.

### 2.5 Escenarios históricos y shocks

| Escenario | Aplicable | High/P0 | Low/P0 | Breach |
|---|---|---|---|---|
| 2021-05 | NO (fuera de alcance) | — | — | — |
| LUNA (2022-05) | SÍ | 0,7410 | 0,5763 | NO |
| FTX (2022-11) | SÍ | 0,4621 | 0,3346 | NO |
| Agosto 2024 | SÍ | 1,3220 | 1,0579 | NO |
| Blow-off 2024-11-20..12-05 | SÍ | 2,2642 | 1,9664 | **SÍ** |

Shocks sobre marcas: +5 % → 37 liquidaciones (primera 2024-11-22); +10 % → 75; +20 % → 102; +30 % → 107. La pata spot no tiene margin call: al liquidar el perp queda una exposición larga desnuda que el pre-registro no computa.

### 2.6 Datos y causalidad

- Huecos en el dato base: **0**; la regla causal de §2c no tiene efecto porque están las 5.385 marcas en las tres series.
- Red team causal: **PASS**, 9/9 pruebas (T1–T9) y **30 mutaciones de futuro con 0 discrepancias**.
- Fronteras UTC: 1.795/1.795/1.795; `allow_exact_matches=False`; entrada en la apertura siguiente al funding; primer cobro en t+8h; duplicados e intervalos ≠ 8 h abortan A3.

**El veredicto no es un artefacto de datos ni de causalidad.** Esa es la parte que hace creíble el NO-GO: el motor pasó el red team y aun así liquidó.

---

## 3. Qué muestra

### 3.1 El fallo vinculante es de margen, y está sobredeterminado

La liquidación intrabar ocurre el **2024-12-05**, once días antes de la liquidación de la marca. Pero el dato decisivo no es el intrabar: en la propia malla de 8 h la distancia mínima fue **0,5988 %**, más de ocho veces por debajo del 5 % exigido. Incluso en la medición más favorable (la malla de marcas), la posición estaba a menos de un 1 % de liquidación. **El NO-GO no depende del proxy intrabar.**

### 3.2 El neto positivo no es captura de carry

Descomposición del OOS sellado:

| Partida | USD |
|---|---:|
| Funding bruto | +6.224,83 |
| Spot | +31.507,43 |
| Perp | −31.513,32 |
| Costes | −75,00 |
| **Suma de partidas** | **6.143,94** |
| Déficit del wallet no cargado | +325,99 |
| **Neto reportado** | **6.469,93** |

`spot + perp = −5,8891` **es** el basis residual: no se suma otra vez como partida separada. La diferencia entre la suma y el neto reportado es exactamente el déficit del wallet (−325,99) que la convención del pre-registro escribe a cero y no carga al operador. Si se cargara, el neto económico sería **6.143,94**; la convención favorece el resultado en **325,99 USD (5,0 % del neto)**. El NO-GO no cambia, pero el número debe leerse con esa corrección.

Tras la liquidación intrabar el neto de 3.291,07 tampoco mide carry: el funding acumulado hasta la liquidación (5.947,34) estaba dentro del wallet y se pierde al escribirlo a cero. La equity final es la pata spot (49.925,00 + 3.291,07 = 53.216,07); el neto es la plusvalía del spot (≈28,25k) menos el wallet consumido (≈24,96k), no un cupón de funding. Leerlo como "el carry ganó 3.291 USD" es un error de atribución.

### 3.3 El DD de equity no mide el riesgo de esta estrategia

El DD de equity es 55,63 USD (0,11 % del capital) mientras el wallet perp se consume hasta −325,99 y la posición liquida. La razón es mecánica: spot y perp se mueven casi a la inversa, así que la curva de equity agregada es plana justo cuando el margen se agota. **E3 no discrimina**: pasa por DD y falla por la bandera de liquidación. Cualquier gate futuro debe medir **distancia a margen y path del wallet**, no solo el DD agregado.

### 3.4 La economía es fina incluso sin la liquidación

Con los supuestos base (r_op 4 %, r_y 3 %, 49.925,00 de equity inicial, 2,9569 años):

| Métrica | Valor | Anualizado |
|---|---:|---:|
| Neto sin coste de capital | 6.469,93 | 2.188,09 /año (4,38 %) |
| **Neto base tras coste de capital** | **5.730,71** | **1.938,09 /año (3,88 %)** |
| Funding neto sobre equity | 6.149,83 | 2.080,05 /año (4,17 %) |
| Do-nothing 4 % spot + 3 % wallet | 5.174,54 | 1.750,00 /año |
| **Exceso sobre el do-nothing** | **556,17** | **188,09 /año (0,376 % de 50.000)** |

El exceso sobre no hacer nada es **188 USD al año** con un evento de liquidación dentro de la muestra. Frente a una T-bill plana al 4 % sobre todo el capital (1.997 USD/año), el neto base queda **59 USD/año por debajo**. El coste de capital se lleva el **12,0 % del funding neto** (11,9 % del bruto) en el escenario base; no es el problema, el problema es que el carry bruto es pequeño respecto al capital que lo sostiene.

### 3.5 El coste de capital no cambia el veredicto

Consume el 12,0 % del carry en el escenario base y el 60,1 % en el de estrés, pero no invierte el signo en ningún escenario plausible: el break-even está en 8,32 %/8,57 % de spread. **No merece trabajo adicional de calibración de r_op/r_y**; el fallo vinculante sigue siendo el margen y, después, el tamaño del carry.

### 3.6 El riesgo es la subida del perp con el wallet consumido, no un crash

LUNA, FTX y agosto de 2024 **no** rompen el umbral con el wallet de esas fechas: en un crash el perp barato compensa. Lo que rompe es el tramo 2024-11-20..12-05, con el perp subiendo y el wallet ya consumido por el funding y el basis. El riesgo de cola del carry no es "que BTC caiga", es **"que BTC suba fuerte mientras el colateral está agotado"**. Ese es el escenario que hay que modelar en cualquier rediseño.

### 3.7 Los gates que pasan no son suficientes

E1/E2/E7/E8 pasan con un retorno anualizado de ~4 % sobre equity y un evento de liquidación. Pasar los gates actuales **no equivale a ser invertible**. El set de gates necesita un hurdle de retorno sobre capital comprometido y una medida de riesgo de margen (§5, R6), no solo "neto > 0".

### 3.8 El techo aritmético del 1× en isolated

No es solo que el margen falle: el retorno está acotado. Con 25.000 de nocional y 25.000 de spot, el funding neto (6.149,83) rinde 8,32 %/año sobre el nocional y **4,17 %/año sobre el capital comprometido** (49.925). Para alcanzar un hurdle del 8 %/año harían falta ≤ 25.998 de capital total, es decir, un wallet ≤ ~1.000 — precisamente el tamaño que liquida. **En isolated 1×, el hurdle del 8 % y la supervivencia son incompatibles.** Hay tres palancas y no son intercambiables: **denominador** (capital por nocional: F03, F10), **numerador** (carry por nocional: F05, F07, F14) y **perfil de pérdida** (F13, que no sube el retorno esperado, cambia la cola). Un arreglo de margen que solo añada capital mueve el denominador en la dirección equivocada.

---

## 4. Qué no muestra

- **Convención de wallet:** el déficit negativo no se carga; el neto reportado incluye 325,99 USD que un cargo real habría restado. Favorece al resultado, no lo invalida.
- **Custodia y stablecoin:** no modelados. Un freeze de retiradas, una quiebra de la venue o un depeg de USDT pueden costar el capital, no solo el margen; FTX entra en §2.5 como escenario de precio, no como riesgo de contraparte.
- **Proxy de precio:** el open de la vela de 8 h hace de mark price; no hay order book, fills ni mark price nativo.
- **Liquidación:** `P*` se calcula con el `high` de 8 h y una comisión supuesta del 0,5 %; no es el tick exacto ni el motor de liquidación del venue.
- **Margen:** solo isolated USD-M. Cross/portfolio margin y el spot como colateral son una sensibilidad fuera del pre-registro (85,96 % de seguridad mínima, 0 breaches en 5.385 marcas), **no** un modelo verificado contra reglas de venue.
- **Muestra:** un activo, una venue, una entrada y una salida, sin rebalanceo; el delta deriva con el basis.
- **Ventana:** el OOS sellado se truncó en la liquidación (3.241 de 5.385 marcas, 3 años de 5). E6 solo es evaluable como contrafactual.
- **Exclusiones:** 2021 y los 213 archivos externos quedan fuera por decisión de alcance; no son evidencia disponible.
- **Auditoría:** `third_party_audit=NOT_PERFORMED`. La verificación es independiente del constructor, no de terceros.
- **Sello:** el directorio sellado fue re-sellado externamente durante el análisis (18:34:47Z y 18:42:11Z; 17 → 22 entradas). Las copias ejecutadas coinciden con el freeze; las versiones vivas son simplificaciones cosméticas documentadas. Este registro no revierte ese cambio.

---

## 5. Criterios que reabren el caso

Un criterio se cumple solo con el artefacto indicado, con hash, y con el pre-registro declarado **antes** de mirar el resultado. Ninguno autoriza ejecución: el máximo que habilitan es un pre-registro nuevo.

### 5.1 Integridad (re-auditoría, no reapertura)

| ID | Condición | Efecto |
|---|---|---|
| **R1** | Hash de spot/perp/funding/manifiesto/freeze ≠ los de §2.1 | Veredicto → `INCONCLUSO`; re-medir antes de citar este registro |
| **R2** | PID ≠ 16016, listener ≠ `127.0.0.1:8765`, config ≠ `1b981d24…`, modo ≠ `paper`, `live_enabled=true` | Re-auditar aislamiento; no cambia el veredicto del carry, pero invalida la afirmación de no intervención |
| **R3** | El sidecar sellado cambia más allá de lo documentado en `CLOSURE_POST_RESEAL_20261205.json` | Revisión de integridad; los números de §2 siguen válidos solo si el núcleo congelado coincide |
| **R4** | La replay no reproduce 6.469,93 / 6.224,83, o los gates no reproducen E1–E8 | Veredicto → `INCONCLUSO`; reabrir medición, no promocionar |

### 5.2 Falsación y medición sobre la muestra sellada (no reabren)

Se miden sobre las mismas 5.385 marcas. Pueden **cerrar una rama o corregir una medición**, pero no confirman que el carry funcione: si pasan, el máximo que habilitan es un OOS nuevo pre-registrado (R12 en la misma venue o R9 en otra).

| ID | Condición | Umbral | Efecto |
|---|---|---|---|
| **R5 — margen isolated** | Política de margen con fórmula **ex-ante** (sin tuning por ventana): sin liquidación y distancia mínima ≥ 5 % | Capital comprometido declarado; 0 liquidaciones; ≥ 5 % en malla e intrabar | Si falla, cierra la rama isolated; si pasa, la deja viva pero sin confirmación |
| **R6 — denominador** | Con el capital de R5, neto ≥ **8 %/año** sobre capital comprometido (≥ 6 % en estrés 2×) y DD de margen ≤ 5 % | 8 %/año; 6 %/año estrés; DD de margen = máxima caída del wallet respecto a su máximo, en % del capital comprometido | En isolated cierra la rama; con F03/F10 (denominador) o F05/F07/F14 (numerador) puede habilitar un OOS |
| **R7 — portfolio margin** | Reglas de venue documentadas (ratios, colateral admisible, método de liquidación) y re-modelo con esas reglas: 59 meses sin liquidación y seguridad mínima ≥ 25 % | Reglas + 0 breaches + ≥ 25 % (umbral fijado por debajo del 85,96 % observado, para no ajustarlo a la muestra) | Habilita un OOS de portfolio margin; no confirma |
| **R8 — medición de liquidación** | Path de mark price 1 m (premiumIndex) reproducible: sin breach y distancia mínima ≥ 5 % | ≥ 5 % en 1 m | Corrige **solo** E4; el veredicto sigue NO-GO |
| **R10 — neutralidad** | Política de rebalanceo mantiene \|delta\| ≤ 2 % y el neto sobrevive 2× costes en 59 meses | \|delta\| ≤ 2 %; neto 2× > 0 | Corrige el rótulo "delta-neutral"; no reabre |

### 5.3 Confirmación con datos nuevos (reabren)

Solo estos pueden reabrir el veredicto, porque la muestra no se ha visto.

| ID | Condición | Umbral | Efecto |
|---|---|---|---|
| **R9 — validez externa** | Mismo diseño en otra venue (o 2021 como dataset separado) con pre-registro propio y pasada única: E1–E8 incluido margen | Mismos gates, muestra nueva | Reabre la generalización; un OOS nuevo solo lo autoriza el operador |
| **R11 — funding** | En ventana nueva, funding neto ≥ 8,5 %/año sobre nocional y ≥ 60 % de slots positivos | 8,5 %/año; 60 % | Reabre la tesis de carry en sí, no solo el margen |
| **R12 — ventana nueva, misma venue** | Mismo diseño congelado, ventana posterior a 2026-11, pre-registro y pasada única: E1–E8 incluido margen | Mismos gates; ≥ 12 meses (≥ 1.080 marcas) | Reabre la confirmación en la venue de operación; no autoriza desplegar |

### 5.4 Detalle de los dos criterios que más importan

**R6 — el denominador.** Un 8 %/año con 25.000 de nocional exige ≤ 26.000 de capital total (wallet ≤ ~1.000), incompatible con sobrevivir en isolated. R6 no se cumple añadiendo colateral: se cumple bajando el denominador (F03, portfolio margin que libera el wallet; F10, apalancar la pata spot) o subiendo el numerador (F05/F07/F14, más carry por nocional). F13 no cambia el retorno esperado: cambia la cola. Sin R6, R5 no basta: sobrevivir no es lo mismo que pagar el riesgo.

**R9/R12 — la confirmación.** Un OOS nuevo (misma venue u otra) o una ventana de funding nueva (R11) son las únicas evidencias que pueden reabrir el veredicto. R5–R8 y R10 solo ganan el derecho a pedirlo; ninguno lo sustituye, porque todos se miden sobre la ventana que ya definió el fallo.

### 5.5 Lo que NO reabre el caso

- Acortar la ventana o terminarla antes de 2024-12-05.
- Excluir la liquidación o tratar el writeoff del wallet como si no fuera pérdida.
- Presentar 6.469,93 sin la corrección de 325,99 del déficit no cargado.
- Bajar el shock de 5 % a 3 %, o mirar solo marcas cuando el fallo ya está en la malla (0,5988 %).
- El cross-margin de 85,96 % como rescate, sin reglas de venue verificadas (R7).
- La plusvalía del spot (+31.507) como prueba de que "el carry ganó".
- 2021 como "robustez": está fuera de alcance por decisión y sería un dataset nuevo (R9).
- Una variante nueva sin pre-registro: es exploración, no reapertura.
- Más capital sin hurdle de retorno: baja el retorno sobre capital.
- El 11,48 % total base sin anualizar (3,88 %/año); el 12,96 % sin coste anualiza a 4,38 %, no a 3,88 %.
- Releer las mismas 3.241 marcas con otros umbrales.
- El paso del tiempo o la preferencia estética por el carry.

---

## 6. Consecuencias

**A favor**

- Se evita asignar capital a una estructura que liquidó en la muestra y que, sin liquidar, añade ~188 USD/año sobre el do-nothing.
- El pre-registro de ejecución queda limpio en `DRAFT_UNSIGNED`; no se consume la pasada OOS que aún no se autorizó.
- Queda escrito qué mediría un rediseño y con qué denominador, antes de que exista el rediseño.

**En contra / coste asumido**

- Si el carry fuera real con otra estructura de margen, el coste de oportunidad es el carry no capturado; hoy ese número no está validado y no es cobrable.
- El OOS sellado está consumido y truncado: no se puede "repetir mejor" sobre la misma ventana.
- El directorio sellado tiene re-sellados externos; la trazabilidad depende de `CLOSURE_POST_RESEAL_20261205.json`, no de un sello intacto.

**Monitorización**

- Comprobación de hashes y de proceso en cada revisión, en solo lectura (§7). Sin API, sin reinicios, sin escrituras.
- Cualquier cambio de estado del 8765 activa R2; cualquier cambio de bytes de los insumos activa R1.

---

## 7. Verificación de vigencia (solo lectura)

```bash
sha256sum \
  reports/carry_full_pnl_20261205/SERIE_SPOT_8H_2022_2026.csv \
  reports/carry_full_pnl_20261205/SERIE_PERP_8H_2022_2026.csv \
  reports/carry_full_pnl_20261205/SERIE_BASIS_20261205.csv \
  reports/carry_step2_20261205/STEP2_ECONOMIC_VALIDITY_20261205.json \
  reports/carry_step2_20261205/REDTEAM_CAUSAL_20261205.json \
  reports/carry_full_pnl_20261205/RESULTADOS_CARRY_FULL_PNL_20261205.json
```

| Archivo | SHA-256 esperado |
|---|---|
| `SERIE_SPOT_8H_2022_2026.csv` | `b03b9a687f13468be8eaea5c57109887f14b98d4cad5f69550c3c696b587c796` |
| `SERIE_PERP_8H_2022_2026.csv` | `f68330a3aeda75fb98af2b2fe2e311b5a18f9d75b867978dcbbb1d5347fbb8e7` |
| `SERIE_BASIS_20261205.csv` | `cc46f750ae3cba2b8c729a20fd766068074575e23d244779cb50fc01f46c1590` |
| `STEP2_ECONOMIC_VALIDITY_20261205.json` | `5d16db78a05400c8ed9e3dc788b0b9f45b651cee64e4ca59a6aaacdf2d8f3b78` |
| `REDTEAM_CAUSAL_20261205.json` | `9401f5ed8827315207433df99af18fa4bea90b2bd3f1b3ce290efadbb44af357` |
| `RESULTADOS_CARRY_FULL_PNL_20261205.json` | `f5a8ba5924b4821063c17cc0edf051a9325d47235bab8f55023225421a2abc76` |

Estado del pre-registro:

```bash
python -c "import json;d=json.load(open('reports/carry_step2_20261205/PRE_REGISTRO_CARRY_EXECUTION_V1_DRAFT.json'));print(d['status'],d['execution_authorized'],d['oos_authorized_now'])"
```

Esperado: `DRAFT_UNSIGNED False False`.

Proceso, sin API y sin POST:

```bash
netstat -ano | grep ":8765"
```

Esperado: `TCP 127.0.0.1:8765 ... LISTENING 16016`.

Comprobación agregada de este registro y del ranking:

```bash
python scripts/check_carry_decision_state_20261205.py
```

Escribe solo `reports/carry_decision_20261205/STATE_CHECK_20261205.json`; no abre la DB, no llama a la API y no toca el proceso.

---

## 8. Registro de cambios del documento

| Fecha | Cambio | Estado |
|---|---|---|
| 2026-12-05 | Creación del registro `DR-CARRY-DN-2026-12-05-01`; NO-GO aceptado; criterios R1–R11 | ACEPTADO — VIGENTE |
| 2026-12-05 | Corrección de la identidad contable (déficit no cargado, 325,99), techo del 1× (§3.8) y separación entre falsación (R5–R8, R10) y confirmación (R9, R11) | ACEPTADO — VIGENTE |
| 2026-12-05 | Añadidos R12 (ventana nueva, misma venue), riesgo de custodia/stablecoin y separación de palancas denominador/numerador/cola | ACEPTADO — VIGENTE |

**Referencias:** `reports/carry_step2_20261205/INFORME_STEP2_20261205.md`; `STEP2_ECONOMIC_VALIDITY_20261205.json`; `REDTEAM_CAUSAL_20261205.json`; `reports/carry_scope_20261205/SCOPE_OFICIAL_CARRY_20261205.md`; `reports/carry_step2_20261205/CLOSURE_POST_RESEAL_20261205.json`; `docs/FOLLOWUPS_CARRY_DN_POST_NOGO_2026-12-05.md`.
