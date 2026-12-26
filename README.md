# YEDTradingBot — Terminal MNQ · ORB + SMT

Bot de trading algorítmico para **Micro E-mini Nasdaq 100 (MNQ)**.
Usa **ORB** (ruptura del rango de apertura) y **SMT** (divergencia entre NQ y ES).
Incluye motor propio, gestión de riesgo, ejecución paper, SQLite, backtesting y un
dashboard web en tiempo real.

> **Aviso de honestidad**
>
> - El proyecto no incluye datos reales: trae un **replay simulado** porque no hay
>   credenciales de datos contratadas. Los datos simulados están marcados en toda la
>   interfaz y **no son el mercado real**.
> - El modo **LIVE está bloqueado**. No hay conexión a broker ni envío de órdenes reales.
> - Ningún resultado de este repositorio demuestra que la estrategia sea rentable.

## Arranque rápido

Requisitos: **Python 3.11+** (probado en 3.12). Node 20+ solo si vas a recompilar la
interfaz.

```bash
python -m pip install -r requirements.txt
python run.py
```

Se abre `http://127.0.0.1:8765`. En Windows también puedes usar `start.bat` (crea `.venv`,
instala las dependencias y arranca).

El motor arranca **detenido**. La configuración inicial (`data/config.json`) apunta a un
CSV histórico en `data/bars.csv` que **no viene en el repo**. Tienes dos opciones:

- **Demo con datos simulados:** arranca con `YED_ALLOW_SIMULATED=1` (PowerShell:
  `$env:YED_ALLOW_SIMULATED="1"; python run.py`), ve a **Configuración → Avanzado**,
  elige `Replay simulado (demo)` y guarda. Luego pulsa **Empezar**.
- **Historia real:** consigue un CSV de MNQ, NQ y ES, valídalo
  (`python -m server.market.csv_data ruta.csv` o **Configuración → Avanzado → Validar CSV**)
  y cárgalo. Formato y reglas en [docs/PROVEEDORES.md](docs/PROVEEDORES.md).

Sin CSV ni `YED_ALLOW_SIMULATED=1`, el motor rechaza el arranque. No se inventan datos.

La configuración inicial (`data/config.json`) usa **5% de riesgo por operación** con tope
de 10 contratos. Mira [docs/RIESGO_5PCT.md](docs/RIESGO_5PCT.md) para los números y el
riesgo que implica.

Guía paso a paso para principiantes: [docs/GUIA_RAPIDA.md](docs/GUIA_RAPIDA.md).

## Qué ves

La interfaz tiene dos vistas. Cambias entre **Básico** y **Avanzado** en la barra lateral.

**Básico** (por defecto): 3 pantallas simples.

- **Inicio:** tarjeta **Primeros pasos** (3 pasos para empezar, con botón **Ocultar**),
  estado del bot, tarjeta **Sesión** (si el mercado está abierto o cerrado con datos en
  vivo, o el tipo de datos con replay/CSV; muestra la hora ET y el horario 09:00–16:00 ET
  y se actualiza cada 30 s), dinero, resultado de hoy, tarjeta **Prueba en papel**,
  posición abierta, últimas operaciones, curva de la cuenta y botones Empezar / Pausar /
  Detener.
- **Operaciones:** posición abierta, números de la operación, tarjeta **Broker**, tarjeta
  **Calculadora de posición** (capital, riesgo % y stop → contratos MNQ para operar a mano),
  tarjeta **Alertas de precio** y últimas operaciones cerradas.
- **Historial:** operaciones cerradas agrupadas por mes, con botón **Ver más operaciones**.

**Avanzado:** añade 9 pantallas más (12 en total).

- **Inicio:** resumen completo con el gráfico de 15 min, métricas históricas, posiciones,
  historial reciente y **Sesión y riesgo**.
- **Gráfico:** velas 1/5/15/30 min, Opening Range, VWAP, ATR, marcadores de señal, SL/TP
  y comparación NQ vs ES. La barra de lectura muestra la vela bajo el cursor (o la última)
  con apertura, máximo, mínimo, cierre y volumen. Con el foco en el gráfico: `←`/`→` mueven
  el cursor, `Home`/`End` van a la primera o última vela, `+`/`−` hacen zoom y `Esc` quita
  el cursor. El botón **Ir a la última vela** vuelve a la vela más reciente.
- **Repetición:** repasa tus operaciones en papel una por una sobre el gráfico. Muestra
  entrada, salida, stop y objetivo, los datos de la operación y una lista para saltar a
  cualquiera. Con `←`/`→` cambias de operación; **Reproducir** avanza sola cada 2,5 s y
  **Pausar** la detiene.
- **Operaciones:** controles completos, riesgo actual, límites de sesión, órdenes,
  posiciones, parada de emergencia y operaciones cerradas de hoy.
- **Historial:** filtros, resumen semanal, diario por operación, **Exportar CSV** y
  **Exportar informe**.
- **Diario:** notas y etiquetas de tus operaciones cerradas, de la más nueva a la más
  vieja. Filtra por etiqueta o busca en las notas. Cada etiqueta muestra operaciones,
  aciertos, P&L neto, profit factor y R medio. Cada operación admite hasta 5 etiquetas
  cortas (por ejemplo fomo, news, reentry, plan).
- **Calendario:** resultados por día en una cuadrícula de mes (lunes a domingo). Cada día
  con operaciones muestra su P&L neto y cuántas operaciones cerró; los días sin
  operaciones quedan vacíos. Flechas para cambiar de mes, botón **Hoy**, total de cada
  semana a la derecha y un resumen con total, mejor día, peor día, días verdes, días
  rojos y días con operaciones. Al hacer clic en un día ves sus operaciones (hora, lado,
  P&L y R) y un botón para abrirlas en **Repetición**.
- **Reporte:** vista para imprimir o guardar en PDF. Elige **Este mes**, **Mes pasado**,
  **Últimos 3 meses** o **Todo**; arriba ves las métricas del periodo, luego la curva de
  equity y la tabla de operaciones. **Imprimir / PDF** abre la impresión del navegador y
  **Descargar CSV** baja las operaciones del periodo.
- **Estadísticas:** aciertos (win rate), profit factor, expectativa, drawdown, Sharpe,
  Sortino, rachas, curvas, backtesting y **Monte Carlo**. En la pestaña **Por mes** hay un
  **Calendario de resultados** con el P&L de cada día, el resumen del mes (total,
  operaciones, aciertos, mejor y peor día) y flechas para cambiar de mes más el botón
  **Hoy**. Debajo de las pestañas está la tarjeta **Monte Carlo** para simular riesgo con
  tus operaciones cerradas. Más abajo está la **analítica de honestidad**: **Prueba en
  papel** (40 operaciones cerradas y profit factor mayor que 1.335), **Costos y
  comparación con el mercado**, **Calidad de las salidas** y **Riesgo de ruina y Kelly**.
- **Configuración:** estrategia, riesgo, horarios, instrumentos, proveedor de datos y LIVE.
  En la pestaña **Avanzado** están **Broker**, **Notificaciones**, **Salud del sistema**,
  **Copia de seguridad** y **Apariencia** (tema e idioma). Arriba hay un buscador
  **Buscar ajuste…** que filtra por sección, campo o ayuda en todas las pestañas; al
  guardar se envía toda la configuración. En la pestaña **Estrategia** está el interruptor
  **Retesteo 33% (experimental)**, apagado por defecto: activa `or_retracement` con 0,33
  como candidato de investigación; ver
  [docs/PRE_REGISTRO_H_RETR33_2026-12-24.md](docs/PRE_REGISTRO_H_RETR33_2026-12-24.md).
- **Consola:** eventos en tiempo real con filtros por nivel, categoría y búsqueda.
- **Ayuda:** guía rápida con pasos, glosario, preguntas frecuentes, atajos de teclado y
  buscador. También se abre desde el enlace **¿Dudas? Abre la Ayuda** del pie de Básico.

Cada control llama a un endpoint real del motor. No hay botones decorativos.

## Capturas

Así se ve el dashboard con el **replay del CSV histórico** en modo paper (72 operaciones,
riesgo 5% por operación, tope de 10 contratos). No se envía dinero real.

| Inicio · oscuro | Inicio · claro |
|:---:|:---:|
| [![Inicio en tema oscuro](docs/screenshots/inicio-oscuro.png)](docs/screenshots/inicio-oscuro.png) | [![Inicio en tema claro](docs/screenshots/inicio-claro.png)](docs/screenshots/inicio-claro.png) |
| **Operaciones · Básico** | **Gráfico** |
| [![Operaciones en modo Básico](docs/screenshots/operaciones.png)](docs/screenshots/operaciones.png) | [![Gráfico de velas MNQ](docs/screenshots/grafico.png)](docs/screenshots/grafico.png) |
| **Estadísticas · Prueba en papel** | **Configuración · Retesteo 33% (experimental)** |
| [![Prueba en papel en Estadísticas](docs/screenshots/estadisticas.png)](docs/screenshots/estadisticas.png) | [![Retesteo 33% en Configuración](docs/screenshots/configuracion.png)](docs/screenshots/configuracion.png) |
| **Ayuda** | **En el móvil (390 px)** |
| [![Ayuda](docs/screenshots/ayuda.png)](docs/screenshots/ayuda.png) | <a href="docs/screenshots/movil-inicio.png"><img src="docs/screenshots/movil-inicio.png" width="150" alt="Inicio en el móvil"></a> <a href="docs/screenshots/movil-grafico.png"><img src="docs/screenshots/movil-grafico.png" width="150" alt="Gráfico en el móvil"></a> |

## Alertas de operaciones

En la barra superior hay un botón **Alertas** (la campana). Empieza apagado.

Si lo enciendes, la terminal te avisa cuando el bot abre o cierra una operación, cuando
toca el stop o el objetivo, cuando se activa la parada de emergencia o cuando hay un
error del motor:

- Un aviso en pantalla (abajo a la derecha).
- Una notificación del navegador, si das permiso (solo lo pide la primera vez que
  enciendes las alertas).
- Un sonido corto.

La preferencia se guarda en el navegador. Funciona igual en modo Básico y en modo
Avanzado. Solo avisa de cambios nuevos: al abrir la página no repite alertas viejas.

### Alertas de precio

En **Gráfico** (modo Avanzado) y en **Operaciones** (modo Básico) hay una tarjeta
**Alertas de precio**. Elige **Sube** o **Baja**, escribe el precio y una nota opcional,
y pulsa **Agregar alerta**. Cuando el NQ llega al nivel, salta el aviso (en pantalla,
notificación y sonido) y la alerta queda marcada como **Tocada**; puedes **Reactivarla**
o eliminarla. Se guardan en el navegador.

También hay alertas externas por Telegram o ntfy desde el servidor. Se configuran en
**Configuración → Avanzado → Notificaciones** (con botón **Probar**) o con las variables
`TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` o `NTFY_URL`. Más detalle en
[docs/NOTIFICACIONES.md](docs/NOTIFICACIONES.md).

## Informe en HTML, CSV y diario

En **Estadísticas** e **Historial** (modo Avanzado) el botón **Exportar informe** descarga
un archivo `.html` con el rango de fechas, la configuración, las métricas, la curva de
equity y la lista de operaciones. El archivo es autocontenido (CSS y gráfico incluidos) y
se puede imprimir o guardar como PDF desde el navegador. Más detalle en
[docs/INFORME.md](docs/INFORME.md).

En **Reporte** (modo Avanzado, tecla `R`) la misma información se ve en pantalla, lista
para imprimir o guardar en PDF. Tiene selector de periodo (**Este mes**, **Mes pasado**,
**Últimos 3 meses** y **Todo**), métricas, curva de equity, tabla de operaciones y botón
**Descargar CSV**.

En **Historial** (modo Avanzado) el botón **Exportar CSV** descarga las operaciones
filtradas en un CSV separado por `;` y con BOM para Excel. Incluye las notas, etiquetas y
captura del diario.

Cada operación cerrada tiene un **Diario**: notas, etiquetas y una captura (ruta o URL).
Se abre desde la columna **Diario** de la tabla y se guarda en la base local. Arriba de la
tabla, **Historial** muestra un **Resumen semanal** con expectativa, aciertos, profit
factor, drawdown e histograma de R.

## Monte Carlo

En **Estadísticas** (modo Avanzado) la tarjeta **Monte Carlo** mezcla tus operaciones
cerradas al azar en bloques de 20 sesiones y simula muchos caminos posibles.

- Ajusta el riesgo por operación, la pérdida máxima, el objetivo de ganancia, las sesiones
  del horizonte y el número de simulaciones (máximo 20 000).
- Pulsa **Simular** para ver la probabilidad de tocar la pérdida máxima, la de llegar al
  objetivo, la de quedarse en medio, el drawdown máximo esperado (y su P95), el PnL final
  esperado y las operaciones medias.
- Necesita al menos 5 sesiones con operaciones cerradas. Si hay menos, avisa con un mensaje
  claro.
- Es una estimación, no una promesa: mezcla tus resultados reales, no predice el mercado.

La API es `POST /api/stats/montecarlo`. Detalle en [docs/BACKTEST.md](docs/BACKTEST.md#6-monte-carlo).

## Analítica de honestidad

En **Inicio** (modo Básico) y en **Estadísticas** (modo Avanzado) hay tarjetas que dicen
si la ganancia es de verdad o es suerte. Todo sale de las operaciones cerradas guardadas
en la base local. No lee velas futuras, no inventa datos y no cambia la configuración.

- **Prueba en papel:** meta de **40 operaciones cerradas** y **profit factor mayor que
  1.335**. Muestra operaciones, aciertos, media R, neto, profit factor, t estadístico,
  operaciones que faltan para t = 2.0, profit factor sin la mejor operación y sin las 3
  mejores, rachas, caída máxima, días de espera, factor de recuperación y duración media.
  Botón **Copiar resumen**. **Pasado no prueba que la estrategia gane**: mira el t y las
  operaciones que faltan.
- **Costos y comparación con el mercado:** neto antes de comisiones, comisiones, comisión
  de equilibrio, escenarios de comisión (1×, 1.5×, 2×, 3×), escenarios de deslizamiento
  (1, 5 y 10 bps por lado) y el bot contra comprar y esperar MNQ.
- **Calidad de las salidas:** MFE medio, MAE medio, R realizado medio, R que quedó en la
  mesa, captura de las ganadoras, devolución media, ganadoras que estuvieron en rojo y
  stops que estuvieron +0.5R antes.
- **Riesgo de ruina y Kelly:** Kelly completo, medio Kelly, cuarto de Kelly, riesgo actual
  y tabla de ruina para 0.25%, 0.5%, 1%, 2% y 5% (500 simulaciones, 100 operaciones). Es
  un mapa de estrés, no una promesa.

Las APIs son `GET /api/paper-goal` y `GET /api/stats/analytics`. Detalle en
[docs/ANALITICA.md](docs/ANALITICA.md).

## Laboratorio

La tarjeta **Laboratorio** pide ideas al modelo gratis y las prueba con el gate en W1-W6.
El agente no calcula números, no toca código, riesgo ni ejecución, no abre el holdout y
no hace merge.

- `POST /api/lab/run` arranca el agente en segundo plano y responde al instante con
  `status: "running"` y un `job_id`. Si ya hay un job corriendo, devuelve el mismo.
- `GET /api/lab/run/status?job_id=...` devuelve `status` (`running`, `done` o `error`) y
  los mismos campos de la respuesta anterior (`ok`, `message`, `ideas_added`, `ideas`,
  `dropped`, `model`, `last_run`, `last_attempt`, `llm`). Si el modelo gratis está
  ocupado, `code` es `rate_limited` y `retry_after` trae la espera en segundos; un
  timeout trae `code: "timeout"`; otros fallos traen `code: "unavailable"`.
- El frontend hace polling cada 2 s (máximo 3 min), muestra «La IA está pensando…» y,
  si hay límite, un aviso con cuenta regresiva y el botón deshabilitado. Así el túnel
  del teléfono no corta la petición a los 100 s.
- Un cliente viejo que llame a `POST /api/lab/run` sigue recibiendo los campos de
  siempre (`ok: true`, `ideas_added: 0`, `ideas: []`, `last_run`, `last_attempt`, `llm`)
  y no se rompe; el resultado llega al consultar `GET /api/lab/run/status`.

## Riesgo 5% y Retesteo 33%

- La configuración inicial (`data/config.json`) usa **5% de riesgo por operación** con
  tope de **10 contratos**. Números y riesgos en [docs/RIESGO_5PCT.md](docs/RIESGO_5PCT.md).
- En **Configuración → Estrategia** está el interruptor **Retesteo 33% (experimental)**,
  apagado por defecto. Activa `or_retracement` con 0,33 como candidato de investigación.
  No cambia la config viva y no autoriza corridas: ver
  [docs/PRE_REGISTRO_H_RETR33_2026-12-24.md](docs/PRE_REGISTRO_H_RETR33_2026-12-24.md)
  y su lock [docs/pre_registro_h_retr33_20261224.lock.json](docs/pre_registro_h_retr33_20261224.lock.json).
- La investigación que motiva los cambios está en
  [docs/INVESTIGACION_RENTABILIDAD_2026-12-24.md](docs/INVESTIGACION_RENTABILIDAD_2026-12-24.md).
  Nada de esto demuestra que la estrategia sea rentable.

## Modos

| Modo | Estado | Qué hace |
|---|---|---|
| **Backtest** | Disponible | Simula la estrategia sobre datos simulados o un CSV validado. Incluye comisiones y slippage. |
| **Paper trading** | Disponible | Ejecución simulada sobre CSV histórico validado. Rechaza el generador sintético salvo `YED_ALLOW_SIMULATED=1`. |
| **Live trading** | **Bloqueado** | Pide broker, `live_enabled`, confirmación `HABILITAR LIVE` y un adaptador real. Solo hay un esqueleto en `server/broker.py`. El motor rechaza el arranque. |

El motor nunca activa LIVE solo ni envía órdenes a un broker.

## Broker simulado

En **Operaciones** (modo Básico) o **Configuración → Avanzado** hay una tarjeta **Broker**
para conectar un broker simulado en memoria. Muestra el estado, el resultado de la
reconciliación (posiciones, órdenes y diferencias) y permite desconectarlo. No envía
órdenes reales ni usa credenciales. Los brokers reales siguen bloqueados y LIVE no arranca.
Más detalle en [docs/BROKER_SIMULADO.md](docs/BROKER_SIMULADO.md).

## Tema claro y oscuro

En la barra superior hay un selector con tres opciones: **Auto**, **Claro** y **Oscuro**.
También está en **Configuración → Avanzado → Apariencia**.

- **Oscuro** es el tema de siempre y viene por defecto.
- **Claro** usa fondo claro, pensado para pantallas con mucha luz.
- **Auto** sigue el tema de tu computadora o teléfono.

El cambio se guarda en el navegador y se aplica al instante en todas las pantallas,
incluido el modo Básico. Si tu sistema pide menos movimiento, las animaciones se apagan.

## Idioma

En la barra superior hay un selector **ES / EN** para cambiar el idioma de la interfaz.
También está en **Configuración → Avanzado → Apariencia**, en la pantalla de entrada y
dentro del menú lateral en el teléfono.

- **ES** es el idioma de siempre y viene por defecto.
- **EN** traduce las 12 pantallas (incluida Ayuda), el modo Básico, los títulos de los
  avisos y el informe HTML.

El cambio se guarda en el navegador (`yed.ui.lang`) y se aplica al instante. En **EN**, los mensajes dinámicos del motor y del servidor (eventos, avisos, errores, fases y motivos) se traducen al inglés; si falta una traducción, se muestra el texto original en español.

## Atajos de teclado

En modo **Avanzado**, las teclas `1` a `9`, `0`, `C` y `R` abren Inicio, Gráfico,
Repetición, Operaciones, Historial, Diario, Calendario, Estadísticas, Configuración,
Consola, Ayuda y Reporte (`0` es Ayuda, `C` es Calendario y `R` es Reporte). En modo **Básico**, `1` abre Inicio, `2` Operaciones
y `3` Historial. La barra lateral muestra la tecla de cada página.

`Ctrl+K` (o `⌘K` en Mac) abre la paleta de comandos: escribe para buscar una página o
una acción (Empezar, Pausar, Reanudar, Detener, cambiar de modo, tema, idioma, atajos y,
en Básico, Abrir Ayuda). Con `↑`/`↓` mueves la selección, `Enter` ejecuta y `Esc` cierra.
También se abre con el botón **Buscar** de la barra superior.

La tecla `?` abre o cierra la ventana de atajos y `Esc` la cierra. En el gráfico, con el
foco puesto en él: `←`/`→` mueven el cursor una vela, `Home`/`End` van a la primera o
última vela, `+`/`−` hacen zoom y `Esc` quita el cursor. Los atajos no se activan
mientras escribes en un campo.

## En el teléfono

En pantallas de hasta 768 px la barra lateral se convierte en un menú lateral (drawer).
Se abre con el botón **☰** de la barra superior y se cierra tocando fuera, con la **X**,
con `Esc` o al elegir una pantalla o cambiar de modo. Dentro del menú están también el
tema y el idioma.

Las tablas se deslizan dentro de su tarjeta; la página no se mueve de lado. Los controles
táctiles (botones, campos y pestañas) miden al menos 44 px de alto. Los tests e2e revisan
el menú, la falta de scroll horizontal y los controles táctiles a 390 px y 768 px. Para
abrirlo desde el teléfono con login y HTTPS, mira [docs/REMOTE.md](docs/REMOTE.md).

## Aviso legal en pantalla

Todas las pantallas (modo Básico y Avanzado) muestran abajo un aviso legal corto en
español o inglés, según el idioma elegido. El enlace **Aviso legal completo** abre [docs/LEGAL.md](docs/LEGAL.md) en
GitHub. El texto dice que YEDBot es software, no un asesor financiero, que operar futuros
puede hacerte perder mucho dinero y que los resultados simulados no son reales.

## Accesibilidad

El dashboard se revisó con axe-core (WCAG 2.2 AA) en las 12 pantallas de Avanzado y las
3 de Básico, con tema claro y oscuro.

- Los botones, iconos y controles tienen nombre para lectores de pantalla.
- El foco del teclado se ve siempre y el enlace **Saltar al contenido** lleva directo al panel.
- Las ventanas (atajos, confirmaciones) atrapan el foco y se cierran con `Esc`.
- Los textos y botones cumplen contraste 4.5:1 en los dos temas.

El test automático está en `e2e/test_accessibility.py` y falla si aparece una violación
grave o crítica de axe-core. Corre con el resto de los tests e2e:

```bash
python -m pytest e2e -q
```

## Cómo se para

- **El bot:** botón **Detener** en Inicio (modo básico) o el icono de stop en la barra
  superior.
- **El servidor:** `Ctrl+C` en la terminal donde corre `python run.py`.

## Actualización automática

La app revisa si hay una versión nueva en GitHub (`origin/main`) y lo muestra en una
franja arriba del panel: **Nueva versión disponible · N cambios**. Al pulsar la franja
se ven los commits nuevos y el botón **Actualizar**.

- La consulta se guarda 10 minutos para no molestar a GitHub.
- **Actualizar** ejecuta `git pull --ff-only`. Si el motor está activo o hay una posición
  abierta, se rechaza con un aviso claro.
- Si hay cambios locales sin guardar o la copia no está en `main`, tampoco se actualiza.
- Después de actualizar, cierra y vuelve a abrir la app (`python run.py`).

También funciona sin interfaz:

```bash
python -m server.update --check   # ver si hay versión nueva
python -m server.update --apply   # aplicar con git pull --ff-only
```

La API expone `GET /api/update/status` (solo lectura, con `?refresh=true` para ignorar la
caché) y `POST /api/update/apply` (devuelve 409 con el motivo si no se puede aplicar).

El estado general (versión, motor, datos, disco y actualización) se ve en
**Configuración → Avanzado → Salud del sistema** y en `GET /api/system/status`.

## Copia de seguridad

En **Configuración → Avanzado → Copia de seguridad** puedes guardar y restaurar tu
configuración:

- **Descargar copia** baja un ZIP `yedbot-backup-YYYYMMDD-HHMM.zip` con `config.json`,
  `notify.json` (si existe) y un `manifest.json` con la versión y la fecha. No incluye la
  base de datos ni los registros.
- **Restaurar copia** pide confirmación, valida el ZIP y reemplaza `config.json` y
  `notify.json`. Antes guarda la configuración actual como `data/config.json.bak-<fecha>`.
  Después de restaurar, reinicia la app para aplicar los cambios.

La API expone `GET /api/backup/download` y `POST /api/backup/restore` (multipart, campo
`file`). Más detalle en [docs/OPS.md](docs/OPS.md).

## Tests

```bash
python -m pytest -q
cd frontend && npm ci && npm test && npm run build
```

Lint (lo mismo que corre CI):

```bash
pip install ruff==0.17.6 mypy==2.5.0
ruff check server tests
mypy
```

### Tests e2e del dashboard

Prueban la interfaz real en Chromium sin ventana. Arrancan la app con el replay
simulado, abren el dashboard y revisan las 12 pantallas de Avanzado y las 3 de Básico,
el cambio Básico/Avanzado, los controles principales, que no haya scroll horizontal a
1280, 900, 768 y 390 px y que axe-core no encuentre violaciones graves de accesibilidad
en ningún tema. También cubren el menú móvil, la copia de seguridad, las notificaciones
y sus 6 avisos, las alertas de precio, la paleta de comandos, el calendario de
resultados, la página Calendario, la página Reporte, Monte Carlo, la ayuda, el cambio de idioma, los
primeros pasos, la tarjeta Sesión, la salud del sistema y la lectura OHLC del gráfico.

```bash
pip install -r e2e/requirements.txt
python -m playwright install chromium
python -m pytest e2e -q
```

No abre ventanas (`YED_OPEN=0` y Chromium headless), no usa red externa y no toca
`data/`: cada corrida usa un perfil temporal. En CI corre en el job `e2e`.

## Seguridad y límites

- Sin credenciales en el código. `.env` está ignorado.
- El servidor escucha en `127.0.0.1` por defecto.
- Login opcional con token o usuario/clave para abrirlo desde el teléfono. Si está
  activo, la app muestra una pantalla de entrada y un botón **Salir**. Ver
  [docs/SEGURIDAD.md](docs/SEGURIDAD.md) y [docs/REMOTE.md](docs/REMOTE.md).
- El dashboard se puede instalar como app en el teléfono (PWA) cuando se abre por HTTPS
  (Tailscale Serve o Cloudflare Tunnel).
- LIVE bloqueado hasta implementar el adaptador del broker. `server/broker.py` tiene la
  interfaz `Broker`, un `SimulatedBroker` en memoria y un esqueleto `TopstepXBroker` sin
  conexión real.
- El backtest no modela libro de órdenes ni latencia variable. Usa slippage acotado y, si
  una vela toca SL y TP, asume SL primero.
- La variante bajista de SMT está implementada pero no validada con datos reales.
- El replay simulado ejercita todas las fases; su win rate no es realista.
- Interfaz local de un solo operador. El login es opcional y está apagado por defecto.

## Documentación

- [docs/GUIA_RAPIDA.md](docs/GUIA_RAPIDA.md) — empezar en 5 minutos.
- [docs/GLOSARIO.md](docs/GLOSARIO.md) — términos de trading en palabras simples.
- [docs/README.md](docs/README.md) — índice de todos los documentos.
- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) — cómo está armado el sistema.
- [docs/ESTRATEGIA.md](docs/ESTRATEGIA.md) — reglas y fórmulas de la estrategia.
- [docs/PROVEEDORES.md](docs/PROVEEDORES.md) — datos, CSV y broker.
- [docs/BROKER_SIMULADO.md](docs/BROKER_SIMULADO.md) — broker simulado, reconciliación y brokers reales bloqueados.
- [docs/BACKTEST.md](docs/BACKTEST.md) — backtesting, presets, historial, ledger y Monte Carlo.
- [docs/INFORME.md](docs/INFORME.md) — informe en HTML y exportación CSV.
- [docs/DATOS_Y_REINICIO.md](docs/DATOS_Y_REINICIO.md) — persistencia, reset, diagnóstico y dataset Massive.
- [docs/OPS.md](docs/OPS.md) — health check, watchdog, backups y alertas.
- [docs/NOTIFICACIONES.md](docs/NOTIFICACIONES.md) — avisos por Telegram o ntfy desde el dashboard.
- [docs/SEGURIDAD.md](docs/SEGURIDAD.md) — login, acceso remoto seguro y modelo de amenaza.
- [docs/REMOTE.md](docs/REMOTE.md) — abrir el dashboard desde el teléfono con Tailscale.
- [docs/PROTOCOLO_BACKTEST.md](docs/PROTOCOLO_BACKTEST.md) — protocolo pre-registrado.
- [docs/AJUSTES_FRECUENCIA_SL.md](docs/AJUSTES_FRECUENCIA_SL.md) — presets de frecuencia y stop loss.
- [docs/RIESGO_5PCT.md](docs/RIESGO_5PCT.md) — riesgo 5% por operación: números y riesgos.
- [docs/ANALITICA.md](docs/ANALITICA.md) — prueba en papel, costos, comparación con el mercado, calidad de las salidas y riesgo de ruina.
- [docs/INVESTIGACION_RENTABILIDAD_2026-12-24.md](docs/INVESTIGACION_RENTABILIDAD_2026-12-24.md) — investigación de rentabilidad: evidencia, candidatos y pre-registros.
- [docs/PRE_REGISTRO_H_RETR33_2026-12-24.md](docs/PRE_REGISTRO_H_RETR33_2026-12-24.md) — pre-registro H-RETR33 (v1.1): `or_retracement_pct = 0,33` en muestra nueva.
- [docs/GIT_AUTO_PUSH.md](docs/GIT_AUTO_PUSH.md) — hook de auto-push.
- [docs/LEGAL.md](docs/LEGAL.md) — legal notices, disclaimers and selling checklist.

## Estructura

```
server/            FastAPI, motor, estrategia, riesgo, ejecución, broker, SQLite, backtest
server/update.py   auto-update: consulta GitHub y aplica git pull --ff-only
server/broker.py   interfaz Broker, SimulatedBroker y esqueleto TopstepX (sin conexión real)
server/market/     feeds (simulado, CSV, live bloqueado) y validación
server/strategy/   ORB, SMT, fases e indicadores
server/forward/    arnés de forward (histórico)
frontend/src/      React + TypeScript + Lightweight Charts
frontend/public/   manifest PWA e iconos
frontend/dist/     build servida por FastAPI (versionada)
tests/             pytest
e2e/               pruebas de navegador (Playwright, headless)
docs/              documentación
scripts/           scripts de operación y auditoría
research/          estudios y scripts de investigación
reports/           resultados guardados
profiles/          configuraciones por perfil (DB y logs locales)
data/              config.json (versionado) y yedbot.db (local, ignorado)
```
