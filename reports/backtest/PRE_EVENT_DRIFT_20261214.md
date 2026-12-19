# Deriva previa a eventos macro (FOMC, CPI, NFP)

**Fecha:** 2026-12-14. **Pre-registro:** `var/pre_event_drift/PREREGISTRO_PRE_EVENT_DRIFT_20261214.md` · `65a82097c6c1bf9f6a18c0697ab89b3d0340b5fe1272fe851b5da850bedf9445`.  
**Datos:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv` · `871ca198d60f60f2a1bcde7e58a8a6d33d2cf95821887a681f609c6519b6ed87` · 312375 filas MNQ leídas; 154980 filas de 2026 no leídas.  
**Calendario:** `var/news_filter/news_calendar_2023_2026.csv` · `816707280c1872fb4f060c3d3fa1dd76419928aa80a5b499799aa1041c8aa477` · Forex Factory (páginas semanales) vía Internet Archive; construido en var/news_filter/.  
**Eventos:** `var/pre_event_drift/events_2023_2025.csv` · `791f428da7b5d793f313a7d12987a665bff06bac2a09bc98eed4d79e19ae7fc7`.  
**Ventana:** 2023-01-01 → 2025-12-31 · 3,0007 años · suelo de 40 operaciones por año = 120,03 operaciones por celda.  

## 1. Espacio de eventos, contado antes de medir

| Familia | Eventos | Eventos/año | Ops (3 instrumentos) | Ops/año | ¿Ventana previa observable? | ¿Llega al suelo? |
|---|---:|---:|---:|---:|---|---|
| FOMC_DECISION | 24 | 8,00 | 72 | 23,99 | sí | no |
| CPI | 36 | 12,00 | 108 | 35,99 | no a 08:30 | no |
| NFP | 34 | 11,33 | 102 | 33,99 | no a 08:30 | no |

Por año: 2023 {"NFP": 12, "CPI": 12, "FOMC_DECISION": 8} · 2024 {"NFP": 12, "CPI": 12, "FOMC_DECISION": 8} · 2025 {"NFP": 10, "CPI": 12, "FOMC_DECISION": 8}.  

Las 24 fechas FOMC coinciden exactamente con la lista oficial de la Reserva Federal. Defectos del calendario declarados en el pre-registro: una fila CPI sin hora (2025-11-13), 10 NFP en 2025 por el hueco de archivo del 2025-03-02 y por la interrupción de BLS.  

## 2. Celdas y muestra

| Celda | Eventos | Ops | Ops/año | Mínimo | Muestra | Veredicto |
|---|---:|---:|---:|---:|---|---|
| **DECISIÓN — Larga FOMC** | 24 | 72 | 23,99 | 120,03 | no | **archivada sin P&L: falta de muestra** |
| **DECISIÓN — Corta FOMC** | 24 | 72 | 23,99 | 120,03 | no | **archivada sin P&L: falta de muestra** |
| Larga FOMC MNQ | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |
| Larga FOMC NQ | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |
| Larga FOMC ES | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |
| Corta FOMC MNQ | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |
| Corta FOMC NQ | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |
| Corta FOMC ES | 24 | 24 | 8,00 | 120,03 | no | archivada sin P&L: falta de muestra |

**No hay columna de P&L.** Ninguna celda llega al suelo: 8 decisiones FOMC por año dan 24 operaciones por año con los tres instrumentos, y el mínimo es 40. El estudio cumple la regla de archivo del pre-registro: se informa el conteo y no se calcula retorno, PF, DD ni acierto. Puertas: no se aplican, porque la celda de decisión no llega al suelo de muestra.  

## 3. Por qué CPI y NFP no entran

El CSV trae velas de 09:00 a 15:59 ET y 0 velas entre las 16:00 y las 09:00. Los anuncios CPI y NFP salen a las 08:30: no hay precio a esa hora. El último precio antes del anuncio es el cierre de las 16:00 del día anterior, que es el mismo precio de entrada, así que una operación previa al evento tendría longitud cero. Salir a las 09:00 metería 30 minutos de reacción posterior: es la variante V1, otra hipótesis, y no se mide aquí.  

Aun con el defecto de observación, el conteo de las dos familias tampoco llega solo: CPI 36 eventos en 3 años = 36 operaciones por año con tres instrumentos; NFP 34 = 34 por año. La única forma de pasar el suelo es agrupar las tres familias (94 eventos = 94 operaciones por año), y eso obliga a meter la reacción posterior en dos de cada tres eventos.  

## 4. Ventana principal congelada

Evento: decisión FOMC, 14:00 ET, 24 fechas oficiales. Entrada: close de la vela 15:59 de la sesión anterior. Salida: close de la vela 13:59 del día del evento (precio a las 14:00:00). Un contrato por operación, instrumentos MNQ, NQ, ES, 1R = 500 USD sobre 25.000 USD declarados.  

Comprobación estructural de las 24 ventanas: todas son sesión del CSV, tienen la vela 13:59 y el cierre 15:59 de la sesión anterior, y ninguna cae en cierre corto. Ventanas que cruzan un cambio de contrato (roll): 0. Son conteos, no P&L.  

## 5. Reproducir y verificar

```bash
python var/pre_event_drift/build_events.py
python var/pre_event_drift/count_space.py
python var/pre_event_drift/verify_space.py
sha256sum -c var/pre_event_drift/SHA256SUMS_PRE_EVENT_DRIFT.txt
```

**Verificador:** discrepancia máxima 0.0000; recálculo de eventos, sesiones y suelo desde el calendario y el CSV; sin libro de P&L, como exige el archivo; 94 eventos recontados; resultado OK.

## 6. Límites

- 24 decisiones en 3 años es el techo de FOMC. Con el suelo de 40/año, esta hipótesis no se puede medir con estos datos ni con estos tres instrumentos. No se bajó el suelo ni se alargó la ventana.
- El calendario CPI/NFP viene de un archivo público con huecos declarados; FOMC está completo y verificado contra la Fed.
- No se calculó P&L: no hay libro de operaciones, ni PF, ni DD, ni acierto. Tampoco hay veredicto de edge.
- Estudio retrospectivo; no es forward ni holdout nuevo. No se abrió 2026.

## Conclusión

No hay muestra: 8 decisiones FOMC por año dan 24 operaciones por año con los tres instrumentos, por debajo del suelo de 40; archivada sin P&L.
