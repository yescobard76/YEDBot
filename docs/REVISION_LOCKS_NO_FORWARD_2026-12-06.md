# Revisión de los 6 locks que no son forward — 2026-12-06

**Pregunta:** de los 28 locks de `docs/` y `reports/`, 22 eran pre-registros forward y quedaron archivados el 2026-12-06. ¿Los **6 restantes** siguen vigentes o también se archivan?

**Respuesta corta:** **3 siguen vigentes** como especificaciones de referencia —protocolo de backtest, modelo de ejecución v2 y modelo de costes 1x/2x— y **3 se archivan** como planes cerrados o dormidos: E-ATR-1, la continuación selectiva 2024 y las puertas 1 y 2. **No se mueve ningún original:** `research/` y `tests/` cargan esos locks por ruta (`docs/experimento_stop_atr.lock.json`, `docs/hipotesis_continuacion_selectiva.lock.json`); el archivo es una copia con hashes en `archive/locks_revision_20261206/`.

**Alcance:** lectura y copia. No se tocó el 8765, ni su config, ni la DB, ni v3, ni el holdout, ni ninguna tarea programada. No se borró nada.

---

## 0. Veredicto de los 6

| Lock | Tipo | Estado real | Evidencia | Veredicto |
|---|---|---|---|---|
| `docs/protocolo_backtest.lock.json` | Protocolo metodológico v1.2 | Congelado 2026-11-20; autoridad de settings del baseline | Es la fuente de `C_base` (5/200/150/12, TP3, `next_open`) y de las ventanas W1–W6/H1; 4 de 28 locks lo citan por ruta (5 por hash) y 34 JSON lo referencian | **Vigente** |
| `reports/autoloop/modelo_ejecucion_v2_20261128.lock.json` | Especificación de ejecución | `specified_not_executed`, `can_execute=false` | Define `next_open`, límite pasivo, marketable IOC, market cap, ledger de no-fills y descomposición; es la referencia de `COST-1X2X` y de los análisis de fills | **Vigente como spec** (no ejecutable) |
| `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` | Modelo de costes | `frozen` 2026-11-29 | Fees 0,62/1,24 por lado; MOC 1/2 ticks; `qty_2x = qty_1x`; `next_open`; usado en la valoración y el estudio 8765 | **Vigente** |
| `docs/experimento_stop_atr.lock.json` | Pre-registro de estrategia E-ATR-1 | `pre_registered_not_executed`, `can_execute=false` | v1.4 del 2026-11-21; muestra externa `pending`; sin corrida, CSV ni métricas; el propio lock bloquea la ejecución | **Archivar inactivo** |
| `docs/hipotesis_continuacion_selectiva.lock.json` | Pre-registro de hipótesis | `pre_registered_not_executed` | v1.1 del 2026-11-21; no se ha inspeccionado ninguna barra 2024; la muestra 2024 no existe en el workspace; la opción hermana se retiró tras W1–W6 (PF 0,91, −1.854,62 netos) | **Archivar inactivo** |
| `docs/pre_registro_puertas_1_2_20261204.lock.json` | Pre-registro de gates | Lock: `pre_registered_not_executed`; ejecución: Puerta 1 PASS y Puerta 2 ejecutada 2026-12-06 sin PASS, `can_execute=false` | Puerta 1: 38/38 firmas, +661,44, PF 1,13, DD 1.967,82; Puerta 2: MBP1, 65/65 fills, neto ejecutable 2.224,24 < 4.406,18, decisión `NO_CHANGE`; su familia 0,33/5.002 fue rechazada por el memo de potencia | **Archivar cerrado** |

**Regla aplicada:** un lock se queda si hoy **gobierna** una comparación o un modelo que se usa; se archiva si es un plan que **no se ejecutó y no tiene fase 0**, o si su objetivo quedó cerrado por una decisión posterior.

---

## 1. Los 3 que se archivan

### 1.1 E-ATR-1 — stop normalizado por ATR

- **Lock:** `docs/experimento_stop_atr.lock.json` · **Protocolo:** `docs/EXPERIMENTO_STOP_ATR.md`.
- **Estado:** pre-registrado el 2026-11-21 (v1.4), **no ejecutado**. `execution_gate.can_execute=false`; `sample.status=pending`; sin `start`, `end`, `source` ni contratos.
- **Por qué no está vigente:** no hay muestra externa nueva, no hay lock de ejecución y no hay ninguna corrida ni resultado. `research/stop_atr.py` solo carga y verifica el lock; `assert_execution_blocked()` siempre falla. No es una mejora en curso; es un plano.
- **Qué haría falta para reabrirlo:** muestra externa nueva (≥60 sesiones, fuera de W1–W6 y del holdout), lock de ejecución con procedencia de código verificada y autorización explícita. El lock actual no se edita: se crea uno nuevo.

### 1.2 Continuación selectiva 2024

- **Lock:** `docs/hipotesis_continuacion_selectiva.lock.json` · **Protocolo:** `docs/HIPOTESIS_CONTINUACION_SELECTIVA.md`.
- **Estado:** pre-registrado el 2026-11-21 (v1.1), **no ejecutado**. «No se ha inspeccionado ninguna barra 2024».
- **Por qué no está vigente:** la muestra 2024 no está en el workspace (`data/real/` contiene 2025–2026, `pilot_10_sesiones` y el raw; no hay `validation_2024/` ni contratos H24/M24/U24/Z24). La opción hermana —continuación sin retesteo— se ejecutó en W1–W6 y se **retiró**: 147 ops, PF 0,91, −1.854,62 netos (−2.516,06 frente al baseline), DD 3.290,20 (`reports/backtest/CONTINUACION_TENDENCIAL.md`). Sin muestra 2024 no hay experimento; con la muestra usada no hay independencia.
- **Qué haría falta para reabrirlo:** una pre-registración nueva con otra muestra y otro lock. El lock v1.1 no se reutiliza.

### 1.3 Puertas 1 y 2

- **Lock:** `docs/pre_registro_puertas_1_2_20261204.lock.json` · **Protocolo:** `docs/PRE_REGISTRO_PUERTAS_1_2_2026-12-04.md`.
- **Estado del lock:** `pre_registered_not_executed`, `can_execute=false`. **Ejecución posterior documentada fuera del lock:** Puerta 1 **PASS**; Puerta 2 **ejecutada el 2026-12-06** y **sin PASS**.
- **Puerta 1 (diagnóstico):** `C_base` reproduce 38/38 firmas, +661,44 USD, PF 1,13, DD 1.967,82; `L_base` 72 ops, +1.481,62. Informe: `reports/rentabilidad_8765_vs_original_20261204/`.
- **Puerta 2 (auditoría tick/quote, MBP1):** 72 ventanas descargadas; 65 operaciones auditadas con **65/65 fills reales**, neto ejecutable **2.224,24 USD** con límite en la señal, PF 1,2729, DD 1.531,36; los 7 no-fills de 1m fueron refutados por tick pero se mantienen fuera del neto base. El umbral de la Puerta 2 era **≥4.406,18**; no se alcanza → **FAIL por neto**, decisión `NO_CHANGE`, M1–M4 no promovidos. Evidencia: `var/bot8765_dd_study/gate2_v3prep_20261206/` (3,97 GB en las 65 ventanas base; 4,45 GB con las 72 descargadas; al archivo solo van cierre, informes y JSON).
- **Por qué se archiva:** la puerta se ejecutó y **no pasó**; su familia 0,33/5.002 fue rechazada por el memo de potencia y archivada el 2026-12-06. La puerta queda cerrada, no pendiente.
- **Qué se conserva:** el PASS de la Puerta 1 y el cierre/audit de la Puerta 2 se copian al archivo. Reabrir exige un gate nuevo atado a un candidato vivo, no este plan.

---

## 2. Los 3 que se quedan

### 2.1 Protocolo de backtest v1.2

- **Lock:** `docs/protocolo_backtest.lock.json` · **Protocolo:** `docs/PROTOCOLO_BACKTEST.md`.
- **Por qué:** no es un experimento a ejecutar; es la **autoridad de settings** del baseline original (5/200/150/12, TP3, `or_mid`/`close`, `next_open`), las ventanas W1–W6, el holdout H1 y los criterios de aceptación. `C_base` se construye desde su bloque `settings`; **4 de los 28 locks lo citan por ruta** (5 por hash) y **34 JSON de `docs/`+`reports/` lo referencian**. Archivarlo dejaría sin fuente al baseline que sostiene la valoración del 8765.

### 2.2 Modelo de ejecución v2

- **Lock:** `reports/autoloop/modelo_ejecucion_v2_20261128.lock.json` · **Spec:** `reports/autoloop/MODELO_EJECUCION_V2_20261128.md`.
- **Por qué:** define los cuatro modelos de fill, el ledger único de fills/no-fills y la descomposición precio/salida/selección; `next_open` es el benchmark y `COST-1X2X` lo cita como fill primario. **No** es un gate de promoción ni está ejecutado (`specified_not_executed`, fase 0 no iniciada): se conserva como **especificación de referencia**, no como plan autorizado.

### 2.3 Modelo de costes 1x/2x

- **Lock:** `reports/calibracion_costes_20261129/COST-1X2X-20261129.lock.json` · **Acta:** `reports/calibracion_costes_20261129/FREEZE_COST_1X2X_20261129.md`.
- **Por qué:** está **congelado y adoptado**: 0,62/1,24 USD por lado, MOC 1/2 ticks, `qty_2x = qty_1x`, `next_open`, con la excepción histórica T documentada. Es el coste con el que se miden la viva y la original; retirarlo invalidaría la comparación de rentabilidad.

---

## 3. Qué se archivó y cómo

- **Carpeta:** `archive/locks_revision_20261206/`.
- **Contenido:** los 3 locks archivados con rutas preservadas, sus 3 protocolos, el informe y los resultados de la Puerta 1, el cierre y el audit de la Puerta 2, y esta revisión. `MANIFEST.json` registra los **6** veredictos (incluidos los 3 que se quedan, con su hash) y `SHA256SUMS` cubre la copia.
- **Originales:** intactos en `docs/` y `reports/`. No se mueven porque `research/stop_atr.py`, `research/continuacion_selectiva.py` y sus tests los cargan por ruta; moverlos rompería la suite.
- **Git:** `archive/` está en `.gitignore`; un `git add -A` ya no incorpora los ~156 MB de evidencia.

## 4. Lo que NO cambia

- El 8765 sigue con PID 16016 y config `1b981d24…`; no se consultó ni se modificó.
- No se tocaron config, DB, `data/`, v3, el holdout ni las tareas `YEDBot-8765`, `YEDBot-8766`, `YEDBot-8766-Watchdog`.
- No se borró ni se movió ningún lock, protocolo o resultado.
