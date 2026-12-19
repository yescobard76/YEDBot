# Preflight 2× — captura forward post-742 `retr30`

**ID:** `PREFLIGHT-2X-POST742-20261130`  
**Fecha:** 2026-11-30  
**Hipótesis:** `H-FWD-RETR30-02`  
**Muestra:** `POST_742`  
**Estado:** `not_run`  
**Resultado:** `NO_GO`  
**`can_execute`:** `false`  
**`execution_authorized`:** `false`

> Este documento define **qué debe verificarse** para que el 2× sea aceptable
> como robustez de costes. No ejecuta el preflight, no crea la ventana, no
> captura datos, no ejecuta forward/replay/backtest/paper y no toca el 8765.
> No modifica `COST-1X2X`, el lock `retr30` ni ningún pre-registro.
>
> **No se ha ejecutado ninguna comprobación de este documento.** El modelo
> está congelado; la validación sigue `designed_not_executed`.

---

## 0. Respuesta corta

El 2× **no es una segunda estrategia, ni una segunda muestra, ni una segunda
prueba de significación**. Es el mismo L/R, el mismo feed, las mismas señales
y la misma qty, con comisión y slippage duplicados. Su función es comprobar
que `Δnet(R − L) > 0` y que el DD de R sigue por debajo de 2.000 USD cuando
el coste es adverso.

El preflight tiene dos etapas que no deben confundirse:

| Etapa | Cuándo | Qué valida | Estado |
|---|---|---|---|
| **P2X-A — estático** | antes de T0 | hashes, modelo de coste, identidades 1×/2×, qty, no-fills sintéticos, aislamiento | `not_run` |
| **P2X-B — final** | al cerrar 1.287 sesiones | paridad de feed, contabilidad real, completitud, `Δnet_2x`, DD, gates | `not_run` |

P2X-A no puede demostrar nada sobre la rentabilidad futura. P2X-B no puede
ejecutarse antes de que exista la muestra. Ninguna de las dos autoriza
promoción ni LIVE.

### 0.1 Muestra y ventana de referencia

| Elemento | Valor |
|---|---|
| `window_id` | `RETR30-2029-12-03-A` |
| Warm-up excluido | `2029-12-03` → `2029-12-14` |
| Inicio evaluable | `2029-12-17` |
| Sesiones | 1.287, fin por conteo |
| Feed | `data/forward/RETR30-2029-12-03-A/capture/bars_forward.csv` |
| Estado de la ventana | **`WINDOW_ABSENT`**; no se crea aquí |

---

## 1. Inputs congelados

| Elemento | Ruta | SHA-256 / estado |
|---|---|---|
| Lock `retr30` | `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` | `75607effe99e64bf4ff0142deb8fb2a316ef94204b15edf45a659c9fa6b06d97`; `can_execute=false` |
| Coste `COST-1X2X` | `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | `5eec28a3d36bfb8139166b047bfe4558e6573337555adb6b78d7c04bfad15a7f`; `frozen` |
| Sidecar del coste | `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.sha256` | `9bcb1df39c25b7f38a274734be2fd5137e21d77b49ec65b5ccc083f30e894a69` |
| Fase 0 | `reports/fase0_retr30_20261130/FASE0_RETR30.json` | `19977cf584a8cff473b81479365c890290a5cc7e9bf6db5e55902c310f0a5619` |
| Snapshot fase 0 | `reports/fase0_retr30_20261130/FASE0_RETR30_SNAPSHOT.json` | `198e61c95b728db4a15f259dce6ba6c1d7b2eb89e523d18d7fc589e8e338ae69` |
| Registro `POST_742` | `reports/decision_medicion_ledger_20261130/sample_allocation_registry_20261130.json` | `9989d1a34bb21a569efeaf126a1531f0ee4737f47050b202b64b3378a678f819`; `UNCLAIMED` |
| Claim | `reports/reclamacion_post742_20261130/claim_post742_retr30_20261130.json` | `79424592cf149c01b8047fde1898010f0ec8cbc81a7f11df612729533e7b8483`; `proposed_not_effective` |
| Config viva 8765 | `profiles/live_8765/config.json` | `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`; no usada |

### 1.1 Qué dice `COST-1X2X`

El lock de coste está `frozen`, pero su alcance es solo especificación:

- `decision.scope`:
  `model_specification_only; not fill validation and not live authorization`
- `decision.validation`: `designed_not_executed`
- `live_authorization`: `false`
- comisiones: 1× `0,62` / 2× `1,24` USD por contrato y lado
- slippage: 1× 1 tick / 2× 2 ticks en entrada, stop y TP
- qty: `qty_2x = qty_1x`; sin resizing
- fill: `next_open`
- MOC: `1x=1`, `2x=2`, `legacy=0` en la decisión del lock de coste
- excepción T `2025-09-03-long-1756909800`: qty 2→1, documentada y no
  normalizada

### 1.2 Qué dice el lock `retr30`

El lock de la hipótesis fija el **modelo primario**:

| Concepto | 1× | 2× |
|---|---:|---:|
| Comisión por contrato/lado | 0,62 USD | 1,24 USD |
| Slippage | 1 tick | 2 ticks |
| MOC | **0** | **0** |
| Qty | `qty_1x` | `qty_2x = qty_1x` |
| Señales | mismas | mismas |
| Feed | mismo | mismo |
| Ejecución | `next_open` | `next_open` |

El lock dice expresamente que la sensibilidad MOC 1/2 de `COST-1X2X` se
reporta aparte y **no se usa como gate**.

### 1.3 Divergencia controlada y precedencia

Hay una diferencia real entre los dos documentos:

- `COST-1X2X` congela MOC 1/2 dentro de su decisión;
- el lock `retr30` fija MOC 0 como base primaria y MOC 1/2 como sensibilidad.

La precedencia para este preflight es explícita y no se elige después de ver
resultados:

1. **Comisión y slippage:** se usan 0,62/1,24 y 1/2 ticks, que coinciden en
   ambos documentos.
2. **Qty:** `qty_2x = qty_1x`; no se redimensiona el 2× por el stop más
   lejano.
3. **MOC primario:** 0, según el lock `retr30`.
4. **MOC 1/2:** solo sensibilidad descriptiva; se calcula si se solicita, se
   etiqueta como fuera del gate y no puede convertir un `DESCARTA` en
   `PASA_A_CONFIRMATORIO`.
5. **Cualquier cambio de esta precedencia** requiere una enmienda explícita
   del lock `retr30` antes de ver los resultados, no un ajuste del preflight.

El preflight debe **fallar** si detecta que el motor aplica MOC 1/2 al gate
primario, o si aplica MOC 0 cuando se está reportando la sensibilidad MOC 1/2
sin etiquetarla.

---

## 2. Identidades que deben cumplirse

Para cada señal y cada lado ejecutado, con la misma qty:

```text
qty_2x            = qty_1x
fee_2x(qty)       = 2 × fee_1x(qty)
slip_2x_ticks     = 2 × slip_1x_ticks
slip_2x_usd       = 2 × slip_1x_usd        # mismo tick value
moc_primary_1x    = 0 ticks
moc_primary_2x    = 0 ticks
moc_sensitivity   = 1×/2× aparte, nunca en el gate
```

La comisión no se duplica por “contrato extra”: se duplica porque el régimen
2× tiene comisión por lado de 1,24 en lugar de 0,62. La qty no cambia. El
precio de entrada y el stop no cambian por el régimen; solo el coste.

Identidades de contabilidad:

```text
signals_2x = fills_2x + no_fills_2x
no_fills_imputed_2x = 0
no_fills_converted_2x = 0
orphan_signal_ids_2x = 0
duplicate_signal_ids_2x = 0
net(session_without_fill, 2x) = 0
```

No se exige que los IDs de no-fill de 1× y 2× coincidan: la señal es la misma,
pero la contabilidad se reporta por régimen. Sí se exige que **todos** los IDs
de cada régimen estén conciliados exactamente una vez.

---

## 3. P2X-A — preflight estático, antes de T0

No usa datos forward. Es una verificación de modelo, código y fixtures
sintéticos. Puede implementarse como tests y un verificador read-only; **no
existe todavía**.

### 3.1 Checks

| ID | Check | Criterio | Estado |
|---|---|---|---|
| `P2X-A01` | Integridad del lock de coste | SHA-256 y sidecar coinciden; `status=frozen`; `validation=designed_not_executed`; `live_authorization=false` | `not_run` |
| `P2X-A02` | Integridad del lock `retr30` | SHA-256 coincide; `can_execute=false`; costes 0,62/1,24, 1/2 ticks, MOC 0, qty igual | `not_run` |
| `P2X-A03` | Fees 1×/2× | para qty y lados del fixture, `fee_2x = 2 × fee_1x`; sin exchange/clearing/regulatoria añadida | `not_run` |
| `P2X-A04` | Slippage 1×/2× | entrada, stop y TP duplican ticks y USD; mismo tick value; sin slippage extra | `not_run` |
| `P2X-A05` | Qty | `qty_2x = qty_1x` en todas las señales del fixture; 0 resizing; excepción T documentada, no normalizada | `not_run` |
| `P2X-A06` | MOC | gate primario 0/0; MOC 1/2 calculado solo como sensibilidad etiquetada; no altera el gate | `not_run` |
| `P2X-A07` | No-fills sintéticos | IDs completos; 0 imputados; 0 convertidos; 0 huérfanos; 0 duplicados; neto 0 si no hay fill | `not_run` |
| `P2X-A08` | Fórmula de neto | para un fixture long y uno short, el neto 1× y 2× coincide con el cálculo independiente al centavo | `not_run` |
| `P2X-A09` | Determinismo | dos ejecuciones del fixture producen el mismo JSON y los mismos hashes; sin red, sin reloj variable, sin DB | `not_run` |
| `P2X-A10` | Aislamiento | no lee 8765, no abre DB, no crea ventana/feed, no ejecuta forward; `can_execute` sigue `false` | `not_run` |

### 3.2 Fixtures mínimos

El fixture estático debe incluir, como mínimo:

1. long con fill, stop y TP;
2. short con fill, stop y TP;
3. señal sin fill (no-fill), que no se convierte en trade;
4. sesión sin ningún fill, con `net=0`;
5. qty > 1 para comprobar que la comisión escala por contrato y la qty no
   cambia entre regímenes;
6. un caso con MOC 0 en el gate y MOC 1/2 solo en la sensibilidad.

No se usan datos de 742, H1, W1–W6, 2024 ni burn-in. No se usa el ledger
histórico como si fuera forward.

### 3.3 Salida de P2X-A

Debe producir un JSON verificable con:

```json
{
  "schema": "retr30-post742-preflight-2x-v1",
  "stage": "P2X-A",
  "status": "not_run",
  "created_at": null,
  "can_execute": false,
  "input_hashes": {},
  "checks": [],
  "blocking": [],
  "result": "NO_GO"
}
```

`P2X-A` solo puede pasar a `status="pass"` si los diez checks están en
`pass`. Un `pass` de P2X-A **no** autoriza T0: sigue haciendo falta P6, el
código de captura y la autorización.

---

## 4. P2X-B — preflight final, después de la captura

No se ejecuta hasta que existan 1.287 sesiones selladas. Usa el feed
congelado y los trades/equity de L y R. No es una nueva captura.

### 4.1 Checks

| ID | Check | Criterio | Estado |
|---|---|---|---|
| `P2X-B01` | Feed único | L, R y 2× usan el mismo `bars_forward.csv`; mismo SHA-256; 0 feeds alternativos | `not_run` |
| `P2X-B02` | Paridad de barras | mismas sesiones, timestamps, contratos y expiraciones; sin barras futuras; sin backfill | `not_run` |
| `P2X-B03` | Paridad de señales | mismos IDs de señal y mismos entry/stop/TP; el 2× no añade filtros ni señales | `not_run` |
| `P2X-B04` | Qty | `qty_2x = qty_1x` en el 100 % de los fills; 0 resizing; excepciones documentadas | `not_run` |
| `P2X-B05` | Fees/slippage reales | coste aplicado por trade coincide con 1,24/lado y 2 ticks; 0 coste 1× filtrado al 2× | `not_run` |
| `P2X-B06` | No-fills | 100 % de IDs conciliados por régimen; 0 imputados/convertidos/huérfanos/duplicados | `not_run` |
| `P2X-B07` | Completitud | 1.287 sesiones elegibles; 2× completo en todas; 0 sesiones imputadas | `not_run` |
| `P2X-B08` | `Δnet_2x` | `net(R,2x) − net(L,2x) > 0` | `not_run` |
| `P2X-B09` | DD R 1×/2× | `DD(R,1x) < 2.000` y `DD(R,2x) < 2.000`, estrictos | `not_run` |
| `P2X-B10` | p 2× | se reporta como descriptivo; **no** es gate; no se usa para rescatar H1 | `not_run` |
| `P2X-B11` | Integridad global | manifiesto, hashes, cadena de sesiones y sello final verifican | `not_run` |
| `P2X-B12` | Aislamiento | no 8765, no promoción, no LIVE, no análisis múltiple | `not_run` |

### 4.2 Regla de parada

Si `DD(R,1x) ≥ 2.000` o `DD(R,2x) ≥ 2.000` con datos completos, se detiene la
captura por seguridad. No se declara éxito, no se cambia el tamaño muestral y
no se busca otra ventana.

Si falta una sesión, un trade o un no-fill, el estado es `INCONCLUSO`; no se
rellena, no se imputa y no se convierte en `DESCARTA`.

---

## 5. Contrato de salida y estados

### 5.1 JSON de resultado

El verificador debe emitir un único objeto con, al menos:

```json
{
  "schema": "retr30-post742-preflight-2x-v1",
  "stage": "P2X-A | P2X-B",
  "status": "not_run | pass | fail | inconclusive",
  "created_at": "ISO-8601 o null",
  "can_execute": false,
  "execution_authorized": false,
  "input_hashes": {
    "retr30_lock": "...",
    "cost_lock": "...",
    "phase0_manifest": "...",
    "sample_registry": "...",
    "claim": "...",
    "feed": "..."
  },
  "model": {
    "fees_1x": 0.62,
    "fees_2x": 1.24,
    "slip_ticks_1x": 1,
    "slip_ticks_2x": 2,
    "moc_primary": 0,
    "qty_rule": "qty_2x = qty_1x"
  },
  "totals": {},
  "checks": [],
  "blocking": [],
  "result": "NO_GO | GO_PREFLIGHT_ONLY"
}
```

`GO_PREFLIGHT_ONLY` no significa `GO` de ejecución. Aunque P2X-A y P2X-B
pasen, el forward sigue necesitando P6, claim efectivo, lock one-shot y
autorización explícita.

### 5.2 Semántica

| Estado | Significado | Acción |
|---|---|---|
| `not_run` | no se ejecutó | no se alega validación |
| `pass` | todos los checks exigidos pasan | solo habilita la siguiente etapa; no ejecuta |
| `fail` | una identidad, coste, feed o gate falla | se detiene; no se rescata con MOC ni subgrupos |
| `inconclusive` | faltan datos, sesiones, 2× o contabilidad | no se adopta; no se amplía la muestra |

Precedencia: `fail > inconclusive > pass`.

### 5.3 Reglas de no-manipulación

- No se cambia el umbral de DD, el 2×, la qty, el feed ni la semilla después
  de ver resultados.
- No se usa MOC 1/2 para convertir un fallo primario en éxito.
- No se usa el p del 2× como segundo intento de significación.
- No se eliminan trades, no-fills ni sesiones para “cuadrar”.
- No se analiza eficacia antes del cierre; solo se vigila el DD de seguridad.
- No se reutiliza la muestra para otro lock.

---

## 6. Go/No-Go del preflight

| Condición | Estado hoy | Efecto |
|---|---|---|
| `COST-1X2X` íntegro y frozen | **sí** (hash verificado) | habilita P2X-A, no lo aprueba |
| Modelo 1×/2× definido | **sí** (documentado) | habilita implementar checks |
| Precedencia MOC resuelta | **sí** (MOC 0 primario; 1/2 sensibilidad) | debe probarse en P2X-A |
| P2X-A implementado | **no** | **NO-GO** |
| P2X-A ejecutado y `pass` | **no** (`not_run`) | **NO-GO** |
| P6 / claim efectivo | **no** | **NO-GO** |
| Captura con 1.287 sesiones | **no** (no existe ventana) | **NO-GO** para P2X-B |
| P2X-B ejecutado y `pass` | **no** (`not_run`) | **NO-GO** |
| Lock one-shot | **no** | **NO-GO** |
| Autorización explícita | **no** | **NO-GO** |

**Resultado: `NO_GO`.** El preflight 2× no está verificado; sólo está
diseñado. No se puede declarar que el 2× “aguanta” ni que el forward está
listo.

---

## 7. Bloqueos actuales del preflight

1. **No existe el runner P2X-A.** No hay script ni tests que calculen las
   identidades con un fixture estático y emitan el JSON de §5.
2. **No existe el runner P2X-B.** No hay captura, no hay 1.287 sesiones y no
   hay trades 2× que verificar.
3. **P6 abierto.** `POST_742` sigue `UNCLAIMED`; el preflight no puede
   convertir una propuesta en claim.
4. **Código de captura no listo.** `server/forward/capture.py` rechaza
   `2029-12-17`, no soporta fin por conteo y no resuelve el feed canónico.
   Sin captura no hay P2X-B.
5. **Modelo de coste no validado.** `COST-1X2X` está `frozen`, pero su
   `validation=designed_not_executed`; congelar no es verificar.
6. **Divergencia MOC.** La decisión de `COST-1X2X` incluye MOC 1/2 y el lock
   `retr30` fija MOC 0 primario. El preflight debe probar la precedencia; no
   puede ignorarla.
7. **Lock one-shot ausente.** No hay artefacto que ligue versión de código,
   perfiles, feed, coste y semilla antes de capturar.

---

## 8. Integridad de este acto

- No se ejecutó P2X-A ni P2X-B.
- No se creó ventana, feed, CSV, DB, perfil lanzable ni `analysis.json`.
- No se ejecutó forward, replay, backtest ni paper.
- No se consultó el 8765 por HTTP, no se abrió su DB y no se modificó su
  configuración; su SHA-256 sigue
  `1b981d247b6ca6e828a73782ce016fcfd78a4332bcc932b89e5a17c7d945f81c`.
- No se modificó `COST-1X2X`, el lock `retr30`, el registro de muestra ni el
  claim.
- No hay commit ni push; `HEAD` sigue en `58beff9`.
- Los únicos archivos nuevos de este acto están en
  `reports/plan_captura_post742_20261130/`.

---

## 9. Trazabilidad

| Elemento | Fuente |
|---|---|
| Coste 1×/2×, qty y MOC | `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json`; `reports/pre_registro_retr30_20261130/pre_registro_retr30_20261130.lock.json` §5 |
| Divergencia MOC 1/2 vs 0 | `COST-1X2X` `decision.moc`; lock `retr30` `costs.moc_slippage_ticks=0` y `moc_note` |
| 1.287 sesiones y bloques | `reports/decision_medicion_ledger_20261130/sample_allocation_registry_20261130.json`, `POST_742` |
| Inicio `2029-12-17`, warm-up | mismo registro; lock `retr30` §4 |
| Gates 2× | lock `retr30` §7.1 |
| No-fills 100 % / 0 imputados | lock `retr30` §6.4 |
| Fase 0 L/R | `reports/fase0_retr30_20261130/FASE0_RETR30.md`; perfiles L/R |
| Plan de captura | `reports/plan_captura_post742_20261130/PLAN_CAPTURA_POST742_20261130.md` |

**Estado final:** `not_run`; `result=NO_GO`; `can_execute=false`;
`execution_authorized=false`.
