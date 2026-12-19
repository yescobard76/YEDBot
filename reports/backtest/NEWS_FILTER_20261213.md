# Filtro de noticias macro de EE.UU. — 2026-12-13

**Pre-registro:** `var/news_filter/PREREGISTRO_NEWS_FILTER_20261213.md` (`80daec37c1d1211a635cce1e65159fc5447f7602fc3e01a0ff739f883bc04d04`)  
**Calendario:** `var/news_filter/news_calendar_2023_2026.csv` (`816707280c1872fb4f060c3d3fa1dd76419928aa80a5b499799aa1041c8aa477`)  
**Cohorte:** `var/tp2_vs_tp3/trades_por_brazo.csv` (`5edd272ad7f33bcb9f2cdbaf59714d626a5a43c2f9562362c343263c56b388d6`), brazo `tp2` (perfil vivo, TP2,0), 298 operaciones del 2023-01-10 al 2026-06-30.  
**Ventana de cuarentena:** 15 min antes y 30 min después de un evento USD de impacto alto con hora entre 09:30 y 15:55 ET. El instante que se compara es la entrada.  
**Sin look-ahead:** el calendario se conoce antes de la sesión. No se usa para nada más.  
**Sin ajuste posterior:** el umbral, la ventana y la regla de decisión están en el pre-registro.  
**Calendario:** 1201 filas USD de impacto alto o crítico, 180 de 183 semanas descargadas de las páginas públicas de Forex Factory.  
**Datos de barras:** `data/real/bars_mnq_nq_es_1m_2023_2026.csv`. El archivo `bars_mnq_nq_es_1m_2023_2024.csv` termina el 2025-01-08, así que no cubre el rango pedido hasta 2026-06-30; se usó el CSV que sí lo cubre.  

## 0. Huecos del calendario

Semanas sin copia en Internet Archive (no se rellenó nada a ojo):

| Semana (domingo) | Meses afectados |
|---|---|
| 2024-12-29 | 2024-12, 2025-01 |
| 2025-03-02 | 2025-03 |
| 2026-01-04 | 2026-01 |

Esos huecos quitan del calendario las noticias de esos días. Se declaran para que el lector sepa qué parte de la muestra no tiene dato de noticias.

## 1. Eventos críticos por año

| Año | CPI | NFP | FOMC decisión | FOMC acta | PCE | Powell (comparecencia) |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 12 | 12 | 8 | 8 | 12 | 4 |
| 2024 | 12 | 12 | 8 | 8 | 12 | 4 |
| 2025 | 12 | 10 | 8 | 9 | 10 | 4 |
| 2026 | 6 | 5 | 4 | 3 | 7 | 0 |

Un release cuenta una vez por día aunque FF publique varias filas (m/m, y/y, core).  

## 2. Cambios de horario (control de conversión)

| Fecha ET | Antes | Después |
|---|---|---|
| 2023-03-12 | EST | EDT |
| 2023-11-05 | EDT | EST |
| 2024-03-10 | EST | EDT |
| 2024-11-03 | EDT | EST |
| 2025-03-09 | EST | EDT |
| 2025-11-02 | EDT | EST |
| 2026-03-08 | EST | EDT |
| 2026-11-01 | EDT | EST |

Filas con hora entre CPI, NFP, PCE y FOMC: **290 de 290** en su hora oficial. FOMC (decisión y acta): **84 de 84** a las 14:00 ET. PCE a las 10:00 ET (horario oficial del BEA): ['2024-11-27', '2025-04-30', '2025-12-05', '2026-01-22']. Filas críticas que FF publica como `Tentative`, sin hora: **3** (2025-11-13 CPI m/m, 2025-11-13 CPI y/y, 2025-11-13 Core CPI m/m).  
Horas UTC de CPI observadas: ['12:30', '13:30'] (12:30 en EDT, 13:30 en EST).  
Resultado del control: **OK**.  

## 3. Operaciones por grupo

| Grupo | Ops | Ganadoras | PF neto USD | PF neto R | Neto USD | Neto R | DD máx R | R medio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Días con evento crítico | 72 | 27 | 0,9240 | 0,8972 | -1.546,30 | -4,7105 | 9,8870 | -0,0654 |
| Resto de días | 226 | 94 | 1,0610 | 0,9961 | 3.187,60 | -0,4757 | 16,2130 | -0,0021 |
| Dentro de cuarentena | 9 | 5 | 1,8910 | 2,1415 | 1.856,84 | 4,6810 | 3,0654 | 0,5201 |
| Fuera de cuarentena | 289 | 116 | 0,9969 | 0,9404 | -215,54 | -9,8671 | 20,1323 | -0,0341 |
| Baseline completo | 298 | 121 | 1,0226 | 0,9694 | 1.641,30 | -5,1861 | 20,9885 | -0,0174 |

## 4. Muestra que se pierde con cada variante

| Variante | Operaciones perdidas | Fracción de la muestra | Operaciones que quedan |
|---|---:|---:|---:|
| Bloqueo del día crítico | 72 | 24,16 % | 226 |
| Solo cuarentena (15/30 min) | 9 | 3,02 % | 289 |
| Ambas juntas | 75 | 25,17 % | 223 |

Coste de muestra por encima del 15 %: **sí**.  

## 5. Conclusión

Los días macro son **peores** que el resto: PF neto USD 0,9240 vs 1,0610, R medio -0,0654 vs -0,0021.  
El filtro se lleva **24,16 %** de las operaciones (bloqueo de día 72; cuarentena 9). Recomendación: **no activar: los días macro son peores y el filtro solo cuesta muestra**.  

## 6. Límites

- El cohorte TP2 se generó con el perfil vivo y se auditó en `var/tp2_vs_tp3/`. Aquí no se regeneran señales: se filtran operaciones ya existentes. Un bloqueo real de día o de ventana podría cambiar entradas posteriores.
- El calendario cubre solo lo que publica Forex Factory para USD. Un evento no listado no existe para este filtro.
- Las filas sin hora exacta (All Day, Tentative) se conservan, pero no generan ventana de cuarentena.
- Backtest retrospectivo sobre el tramo de desarrollo. No es forward, ni holdout, ni LIVE.
- No se tocó el motor, la configuración, la base viva, el puerto 8765 ni el tramo 2026-07 en adelante. No hay commits.

## 7. Reproducir

```bash
python var/news_filter/fetch_ff_calendar.py "" 5
python var/news_filter/build_calendar.py
python var/news_filter/measure_news_split.py
python var/news_filter/verify_news_filter.py
python -m pytest tests/test_news_filter_20261213.py -q
sha256sum -c var/news_filter/SHA256SUMS_NEWS_FILTER.txt
```
