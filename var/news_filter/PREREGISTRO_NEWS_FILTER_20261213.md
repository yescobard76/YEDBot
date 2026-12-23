# Pre-registro — días de noticia macro de EE.UU. sobre el perfil ORB actual

**Fecha:** 2026-12-13 (UTC)
**Estado:** sellado antes de la primera medición. No se reajusta después.
**Familia:** esta prueba cuenta como **1 de los 3 intentos** de la familia de filtros de noticias.
**Perfil:** `profiles/live_8765/config.json` (perfil vivo, salida TP2,0). No se modifica.
**Cohorte de operaciones:** `var/tp2_vs_tp3/trades_por_brazo.csv`, brazo `tp2`.
**SHA-256 del cohorte:** `5edd272ad7f33bcb9f2cdbaf59714d626a5a43c2f9562362c343263c56b388d6`
**Dataset de barras:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv`
**SHA-256 del dataset:** `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87`
**Calendario de noticias:** `var/news_filter/news_calendar_2023_2026.csv`
**SHA-256 del calendario:** `816707280c1872fb4f060c3d3fa1dd76419928aa80a5b499799aa1041c8aa477`
**Manifiesto del calendario:** `var/news_filter/calendar_manifest.json` (`1201` filas)
**Semanas sin descarga:** 2024-12-29 (gap), 2025-03-02 (gap), 2026-01-04 (gap)
**Fuera de alcance:** 2026-07-01 en adelante (OOS sellado), H1, LIVE, forward, base viva, motor en vivo y puerto 8765. No hay commits.

## 1. Pregunta

¿Los días con noticia macro crítica de EE.UU. son mejores, peores o iguales que el resto de días para la estrategia ORB actual, y cuánta muestra se lleva un filtro de noticias?

## 2. Calendario: reglas fijadas antes de medir

- Fuente: páginas públicas del calendario de Forex Factory (vista semanal) leídas desde las copias de Internet Archive. La web directa de Forex Factory responde HTTP 403 (Cloudflare); no se usó ninguna clave ni servicio de pago.
- Solo moneda **USD**.
- Se guardan los eventos de impacto **alto** y, además, **todos** los críticos aunque FF los marque con otro impacto.
- Críticos: **CPI y Core CPI**, **NFP** (`Non-Farm Employment Change`), **FOMC** (decisión `Federal Funds Rate`/`FOMC Statement` y acta `FOMC Meeting Minutes`), **PCE y Core PCE**, y **comparecencia de Powell** (`Fed Chair Powell Testifies`). Los discursos de Powell que no son comparecencia se guardan como `POWELL_SPEECH` y no bloquean día.
- Un release cuenta una vez por día y categoría aunque FF publique varias filas (m/m, y/y, core).
- Hora: la página declara America/New_York. Se guarda el instante en UTC, la hora ET con su zona efectiva (EST/EDT) y la hora de Chicago.
- Control obligatorio: CPI, NFP y PCE a las 08:30 ET; FOMC a las 14:00 ET. Si una fila crítica cae a otra hora, la construcción falla. Si un CPI sale a las 08:30 ET en marzo y a las 09:30 ET en enero, la conversión está mal y no se mide.
- Filas sin hora exacta (`All Day`, `Tentative`): se conservan con hora vacía y **no** generan ventana de cuarentena.
- Sin datos inventados: una semana que no se pudo descargar queda como hueco con su fecha exacta en el manifiesto.

## 3. Reglas de la prueba (fijadas, no se tocan tras ver números)

- **Ventana de cuarentena:** desde **15 minutos antes** hasta **30 minutos después** de un evento USD de **impacto alto** con hora entre **09:30 y 15:55 ET**.
- **Día bloqueado:** día de sesión con **al menos un evento crítico**.
- **Instante comparado:** `entry_ts` de la operación (el fill). Es la hora a la que el filtro actuaría.
- **Coste de muestra máximo para proponer activación:** **15 %** de las operaciones.
- **Regla de decisión:** los días macro son *mejores* si su PF neto USD **y** su R medio son mayores que los del resto; *peores* si ambos son menores; en cualquier otro caso, *iguales*.
- Prohibido elegir el umbral, la ventana o la regla después de ver los números. Esta prueba no se repite.

## 4. Grupos y métricas

Grupos sobre las 298 operaciones del cohorte:

1. `critical_day`: operaciones de días con evento crítico.
2. `rest_day`: operaciones del resto de días.
3. `quarantine`: operaciones cuya entrada cae dentro de alguna ventana de cuarentena.
4. `outside_quarantine`: el resto.
5. `baseline`: las 298.

Por grupo: operaciones, ganadoras, PF neto en USD, PF neto en R, neto USD, neto R, DD máxima en R y R medio.

Variantes y muestra perdida:

- **Bloqueo de día crítico:** se pierden las operaciones de `critical_day`.
- **Solo cuarentena:** se pierden las de `quarantine`.
- **Ambas:** unión de las dos.
- Se reporta el número y la fracción sobre 298.

## 5. Conclusión exigida

Dos líneas: (a) si los días macro son mejores, peores o iguales; (b) cuánta muestra se lleva el filtro. Si el filtro se lleva más del 15 %, se reporta como coste de muestra y **no se propone activar**.

## 6. Reproducibilidad

- Raspador: `var/news_filter/fetch_ff_calendar.py`
- Constructor: `var/news_filter/build_calendar.py`
- Medidor: `var/news_filter/measure_news_split.py`
- Verificador independiente: `var/news_filter/verify_news_filter.py`
- Tests: `tests/test_news_filter_20261213.py`
- Informe: `reports/backtest/NEWS_FILTER_20261213.md`
- Módulo del filtro (apagado): `server/news_filter.py` (`NEWS_FILTER_ENABLED=False`)

Una sola pasada. Sin reajuste de datos, costes, ventana ni cohorte. No se mira 2026-07 en adelante.
