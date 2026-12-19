# Veredicto — línea ORB en MNQ

**Fecha:** 2026-12-14.  
**Estado:** **LÍNEA CERRADA CON LA ENTRADA EJECUTABLE**. No hay promoción a
live, no se prueban más filtros y no se rescata la muestra. Lo único vivo es la
compuerta forward del test en `paper`, ya **APLICADA**: fill `next_open` y guard
de sesión, con config `bb8d…`.

## 1. Verdad final

- Las **244** operaciones del test vivo, con `next_open`, dejan **−637,72 USD**
  y **PF R 0,9820**. El **+14.621,78 USD** que registraba el papel era el efecto
  de entrar en el precio de la señal, no un edge.
- El baseline de **297** operaciones deja **PF R 0,9693** y **−881,44 USD**.
- **Ningún filtro** —hora, volatilidad, bloqueos, instrumento, riesgo fijo o
  salidas— pasa la puerta de **PF 1,335** con muestra suficiente.
- El filtro 13:00–15:00 ET tiene 69 operaciones y PF 1,3816, pero son 19,9
  operaciones/año, 2024 negativo y no tiene forward. **No se aprueba.**

La familia de filtros sobre esta muestra está agotada. Seguir probando es
overfitting, no research.

## 2. Lo único vivo: compuerta forward

El test vivo se puntúa **sin filtros**: ni hora, ni volatilidad, ni bloqueos.

- **Corte efectivo:** `2026-12-14T03:50:00Z` (sello `02:10:00Z`; el reinicio
  real fue a las `03:50:45Z`).
- **Mínimo:** 40 operaciones nuevas.
- **PASS:** PF neto USD **≥1,335** y PF con costes dobles **≥1,10**.
- **CLOSE:** PF neto USD **≤1,00** con 40 o más.
- **WATCH:** entre 1,00 y 1,335, o sin pasar costes dobles; no se aprueba.
- **Una sola mirada:** `2027-06-14T23:59:59Z`. Al ritmo actual, **8,3
  operaciones/mes**; se esperan **49,8**.
- Si hay menos de 40, **NO CONCLUYENTE**; no se prorroga con la misma muestra.

El preregistro sellado está en `var/forward_vivo/preregistro.json`; su SHA está
en `var/forward_vivo/preregistro.sha256`. La activación está en
`var/forward_vivo/activacion.json`. El monitor es
`var/forward_vivo/monitor_forward.py`. El panel de solo lectura es
`python var/forward_vivo/panel_readonly.py` en `http://127.0.0.1:8779/`; sus
botones Iniciar, Pausar y Detener están deshabilitados y no hacen peticiones.

El replay descarta por id las señales ya operadas y solo puede producir
operaciones nuevas en el tramo del CSV que nunca se operó: del `2025-12-25` al
`2026-06-30`, unas 50 esperadas. Es dato histórico no usado en la línea, no
mercado en vivo. A 8x tarda unas 10-12 horas de reloj en llegar ahí; hasta
entonces el monitor marca 0/40 y ROJO por "sin operaciones nuevas". La compuerta
no cambia: una sola mirada, el `2027-06-14T23:59:59Z`, y no se puntúa antes.

## 3. Qué se cierra

- El ajuste de filtros sobre las 244/297: **cerrado**.
- La promoción a live: **cerrada**.
- La idea de que el papel positivo era edge: **cerrada**.
- El holdout 2026-07: **intacto**.

## 4. Qué haría falta para reabrir

Solo **datos nuevos** o una **idea distinta**, con un preregistro nuevo.
Nunca otra vuelta sobre esta muestra ni un rescate de un filtro que ya falló.
