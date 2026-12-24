# Glosario

Palabras que aparecen en la interfaz y en los documentos, explicadas simple.

## Instrumentos y precios

- **MNQ:** Micro E-mini Nasdaq 100. Es el contrato que el bot compra o vende.
  1 punto = 2 USD; 1 tick = 0.25 puntos = 0.50 USD.
- **NQ:** E-mini Nasdaq 100 (contrato grande). Se usa como referencia de precio.
- **ES:** E-mini S&P 500. Se usa para comparar con NQ y detectar divergencias (SMT).
- **Contrato:** una unidad de futuros. Con 2 contratos, cada punto vale el doble.
- **Tick:** el movimiento mínimo de precio. En MNQ son 0.25 puntos y valen 0.50 USD.
- **Punto:** unidad de precio. En MNQ vale 2 USD por contrato.
- **Vela:** resumen de precio de un periodo (1, 5, 15 o 30 minutos): apertura, máximo,
  mínimo y cierre.
- **Volumen:** cuántos contratos se movieron en una vela.
- **VWAP:** precio medio ponderado por volumen. Es una línea de referencia del gráfico.
- **ATR:** medida de cuánto se mueve el precio en promedio (volatilidad).
- **Sesión RTH:** horario regular de EE. UU., de 09:00 a 16:00 hora del Este (ET).
- **ET:** hora del Este de EE. UU. (Nueva York). El bot usa esa zona horaria.
- **Premarket:** velas anteriores a las 09:00 ET. Se permiten en el CSV, pero no cuentan
  como sesión.
- **Roll:** cambio de un contrato de futuros al siguiente cuando vence.
- **Serie raw / ajustada:** raw usa los precios tal cual vienen del proveedor; ajustada
  corrige el salto de precio del roll.

## Estrategia

- **ORB (Opening Range Breakout):** estrategia que mide el rango de la primera hora y
  busca una ruptura.
- **OR (Opening Range):** rango de la primera hora (09:00–10:00 ET por defecto).
- **ORH / ORL:** máximo y mínimo del Opening Range.
- **OR 50% / MID:** punto medio del Opening Range: (ORH + ORL) / 2.
- **Ruptura (breakout):** cuando el precio cierra por encima de ORH o por debajo de ORL,
  con un margen pequeño (buffer).
- **Buffer:** margen extra en ticks para confirmar una ruptura o un retesteo.
- **SMT (divergencia):** cuando NQ hace un mínimo o máximo nuevo y ES no lo acompaña.
  Se usa como confirmación.
- **Pivote:** mínimo o máximo local que se confirma unas velas después.
- **Retesteo (retest):** el precio vuelve al nivel de referencia después de la ruptura
  antes de seguir.
- **Tolerancia:** cuántos ticks puede alejarse el precio del nivel y seguir contando como
  toque.
- **Señal:** aviso de que se cumplen las condiciones para entrar.
- **Fase:** cada paso del chequeo de la estrategia (sesión, OR, ruptura, SMT, retesteo,
  entrada, gestión).
- **Setup:** conjunto de condiciones que pueden terminar en una entrada.

## Operación y riesgo

- **SL (Stop Loss):** precio donde se cierra la operación para limitar la pérdida.
- **TP (Take Profit):** precio donde se cierra la operación para asegurar la ganancia.
- **Bracket:** par de órdenes SL y TP que se colocan juntas al abrir la posición.
- **Entrada:** precio al que se abre la operación.
- **Posición abierta:** operación que sigue viva.
- **Largo / corto (long / short):** comprar para ganar si el precio sube / vender para
  ganar si baja.
- **R:** resultado medido en riesgo inicial. +2R = ganaste el doble de lo arriesgado;
  -1R = perdiste lo arriesgado.
- **R medio:** promedio de R de las operaciones cerradas.
- **Riesgo por operación:** porcentaje del capital que se arriesga en cada entrada (5% en
  la configuración inicial).
- **Tamaño de posición (sizing):** cuántos contratos abre el bot según el riesgo y la
  distancia al stop.
- **Límite diario:** pérdida máxima del día (3% por defecto). Al tocarlo, el bot deja de
  entrar.
- **Parada de emergencia:** botón que bloquea entradas, cancela órdenes y permite cerrar
  posiciones.
- **Slippage (deslizamiento):** diferencia entre el precio esperado y el precio real de
  ejecución.
- **Comisión:** coste que cobra el bróker por contrato y lado.
- **Paper trading:** operar en simulación, sin dinero real.
- **LIVE:** operar con dinero real. En este proyecto está bloqueado.

## Resultados y métricas

- **P&L:** ganancia o pérdida. Realizado = operaciones cerradas; no realizado = posición
  abierta.
- **Equidad (equity):** capital inicial más el P&L acumulado.
- **Win rate (aciertos):** porcentaje de operaciones ganadoras. En la interfaz en español
  aparece como **Aciertos**.
- **Profit factor:** ganancias totales divididas entre pérdidas totales. Mayor que 1 es
  positivo; menor que 1 es negativo.
- **Expectativa:** resultado medio esperado por operación.
- **Drawdown:** caída desde el máximo de equidad hasta el mínimo posterior. Mide el dolor
  del camino.
- **Drawdown abierto:** cuánto llegó a caer una operación abierta desde su mejor momento.
- **MFE / MAE:** mejor ganancia (Maximum Favorable Excursion) y peor pérdida (Maximum
  Adverse Excursion) que vio una operación mientras estaba abierta.
- **Sharpe / Sortino:** medidas de rentabilidad ajustada al riesgo. Sortino solo cuenta la
  volatilidad mala (pérdidas).
- **Racha:** serie de operaciones ganadoras o perdedoras seguidas.
- **Backtest:** simulación de la estrategia sobre datos del pasado.
- **Replay:** reproducción de datos vela a vela, como si fueran en vivo.
- **Forward:** prueba hacia adelante con datos nuevos, después de fijar la configuración.
- **Simulado:** datos generados por el bot. No son el mercado real.
- **Histórico real (CSV):** datos reales de un archivo CSV validado.
- **Ledger:** registro ordenado de experimentos y resultados (en documentos de
  investigación).

## Interfaz y sistema

- **Sesión de mercado:** horario en que el mercado está abierto. El bot usa la sesión
  regular de EE. UU. (09:00–16:00 ET, con cierres anticipados y feriados). La tarjeta
  **Sesión** de Inicio muestra si está abierto o cerrado, la hora de Nueva York y el tipo
  de datos (replay o CSV).
- **Calendario de resultados:** vista de Estadísticas → Por mes con el P&L de cada día en
  una cuadrícula (lunes a domingo), el total del mes, las operaciones, los aciertos y el
  mejor y peor día.
- **Monte Carlo:** simulación que mezcla tus operaciones cerradas al azar en bloques de
  20 sesiones para estimar la probabilidad de tocar la pérdida máxima o el objetivo, y
  cuánto drawdown podrías ver. Es una estimación basada en tus resultados, no una
  predicción ni una promesa de ganancia.
- **Salud del sistema:** tarjeta de solo lectura en Configuración → Avanzado que muestra
  versión, tiempo activo, motor, datos, última vela, base de datos, carpeta de datos,
  disco libre y actualización.
- **Copia de seguridad:** archivo ZIP con tu configuración (`config.json`) y tus
  notificaciones (`notify.json`) para guardar o restaurar. No incluye la base de datos ni
  los registros.
- **Primeros pasos:** tarjeta de Inicio (modo Básico) con 3 pasos para empezar: elegir
  datos, poner el bot a andar y ver operaciones. Se puede ocultar con **Ocultar**.
- **Alertas de precio:** nivel de NQ (**Sube** o **Baja**) que avisa en pantalla, con
  notificación del navegador y sonido cuando el precio llega. Queda **Tocada** hasta que
  la reactivas con **Reactivar** o la eliminas. Se guardan en el navegador.
- **Paleta de comandos:** buscador que se abre con `Ctrl+K` (o `⌘K` en Mac) o el botón
  **Buscar**. Sirve para ir a una página o ejecutar una acción (Empezar, Pausar, Detener,
  tema, idioma, atajos).
- **Calculadora de posición:** tarjeta de **Operaciones** (modo Básico) que sugiere
  cuántos contratos MNQ usar según tu capital, el riesgo por operación y la distancia al
  stop. Es para operar a mano; el bot calcula su propio tamaño.
- **Notificaciones:** avisos externos por **Telegram** o **ntfy**. Puedes marcar o
  desmarcar 6 tipos de evento: entrada ejecutada, operación cerrada, motor detenido,
  parada de emergencia, límite de pérdida diaria y errores del motor.
- **Repetición:** página de la barra lateral (modo Avanzado, tecla `3`) para repasar las
  operaciones en papel una por una sobre el gráfico, con flechas, reproducción automática
  y lista para saltar a cualquiera.
- **Diario:** página de la barra lateral (modo Avanzado, tecla `6`) con las operaciones
  cerradas, su nota y sus etiquetas. Filtra por etiqueta o busca en las notas; cada
  etiqueta muestra operaciones, aciertos, P&L neto, profit factor y R medio. Cada
  operación admite hasta 5 etiquetas cortas.
- **Calendario:** página de la barra lateral (modo Avanzado, tecla `C`) con el P&L de
  cada día en una cuadrícula de mes. Cada día con operaciones muestra su P&L neto y su
  número de operaciones; los días sin operaciones quedan vacíos. Tiene flechas de mes,
  botón **Hoy**, total por semana a la derecha, resumen del mes (total, mejor día, peor
  día, días verdes, días rojos y días con operaciones) y el detalle de las operaciones
  del día con enlace a **Repetición**.
- **Reporte:** página de la barra lateral (modo Avanzado, tecla `R`) con las métricas,
  la curva de equity y la tabla de operaciones de un periodo (**Este mes**, **Mes
  pasado**, **Últimos 3 meses** o **Todo**). **Imprimir / PDF** abre la impresión del
  navegador y **Descargar CSV** baja las operaciones del periodo.
- **Ayuda:** página de la barra lateral (modo Avanzado, tecla `0`) con una guía de 5
  pasos, glosario, preguntas frecuentes, atajos de teclado y buscador. También se abre
  desde **¿Dudas? Abre la Ayuda** al pie de Inicio (modo Básico).
- **Atajos de teclado:** teclas `1` a `9`, `0`, `C` y `R` para cambiar de página en Avanzado
  (`1` a `3` en Básico), `Ctrl+K` para la paleta de comandos, `?` para la ventana de
  atajos y, en el gráfico, flechas, `Home`/`End`, `+`/`−` y `Esc`.
- **Lectura OHLC:** barra del gráfico que muestra apertura (O), máximo (H), mínimo (L),
  cierre (C) y volumen (V) de la vela bajo el cursor o de la última.
- **Mensajes del servidor:** textos dinámicos del motor y de la API (eventos, avisos,
  errores, fases y motivos). En **EN** se traducen al inglés; si falta una traducción, se
  muestran en español.
- **Buscador de configuración:** campo **Buscar ajuste…** arriba de Configuración (modo
  Avanzado) que filtra por sección, campo o ayuda mientras escribes. Busca en todas las
  pestañas; si no hay resultados muestra **Sin resultados** con botón **Limpiar**. Al
  guardar se envía toda la configuración.
