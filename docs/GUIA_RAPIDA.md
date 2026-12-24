# Guía rápida: YEDTradingBot en 5 minutos

Para alguien que nunca ha usado el bot. Sin jerga. Si una palabra no te suena, mira el
[GLOSARIO](GLOSARIO.md).

## 1. Qué necesitas

- Un PC con Windows, macOS o Linux.
- Python 3.11 o más nuevo. Comprueba con `python --version`.
- Una terminal abierta en la carpeta del proyecto.

## 2. Instalar

```bash
python -m pip install -r requirements.txt
```

En Windows también puedes hacer doble clic en `start.bat`. Crea un entorno virtual,
instala las dependencias y arranca el bot.

## 3. Arrancar

```bash
python run.py
```

Se abre el navegador en `http://127.0.0.1:8765`. Si no se abre, escribe esa dirección a
mano. Para que no abra el navegador solo:

```bash
# PowerShell
$env:YED_OPEN="0"; python run.py
```

```bash
# macOS / Linux
YED_OPEN=0 python run.py
```

## 4. Qué ves al entrar

- Arriba: **BOT DETENIDO**, la etiqueta **Paper Trading** y el estado de los datos.
  También hay botones de **Buscar** (abre la paleta de comandos, `Ctrl+K`), **Alertas**
  (campana), tema (**Auto / Claro / Oscuro**), idioma (**ES / EN**) y ayuda (**?**).
- Barra lateral: **Inicio**, **Operaciones** e **Historial** (modo Básico).
- En **Inicio**: las tarjetas **Primeros pasos**, **Sesión** y **Prueba en papel**.
- Abajo en la barra lateral: selector **Vista: Básico / Avanzado**.
- Al pie de todas las pantallas: un aviso legal corto con enlace al aviso completo.

El bot no hace nada hasta que pulses **Empezar**.

## 5. Primer arranque: elige los datos

El bot no arranca con datos inventados. La configuración inicial apunta a `data/bars.csv`,
que no viene en el repo. Elige una opción.

### Opción A: demo con datos simulados (2 minutos)

1. Para el servidor con `Ctrl+C`.
2. Arranca con el permiso explícito para datos simulados:
   - PowerShell: `$env:YED_ALLOW_SIMULATED="1"; python run.py`
   - cmd: `set YED_ALLOW_SIMULATED=1 && python run.py`
   - macOS/Linux: `YED_ALLOW_SIMULATED=1 python run.py`
3. En la interfaz, cambia a **Avanzado** y ve a **Configuración**.
4. Pestaña **Avanzado** → **Proveedor de datos** → `Replay simulado (demo)`.
5. Pulsa **Guardar cambios**.
6. Vuelve a **Inicio** (modo Básico) y pulsa **Empezar**.

Verás el aviso **SIMULADO · NO ES MERCADO REAL**. Es una demo para ver cómo funciona la
interfaz. No sirve para medir si la estrategia gana.

### Opción B: historia real (CSV)

1. Consigue velas de 1 minuto de MNQ, NQ y ES. Formato en [PROVEEDORES.md](PROVEEDORES.md).
2. Valídalo desde la terminal:

   ```bash
   python -m server.market.csv_data ruta/al/archivo.csv
   ```

   O desde la interfaz: **Configuración → Avanzado → Validar CSV**.
3. En **Configuración → Avanzado**, elige `CSV histórico` y escribe la ruta del archivo.
4. Pulsa **Guardar cambios** y luego **Empezar**.

El aviso cambia a **HISTÓRICO REAL · CSV**. Sigue siendo paper trading: no se envía dinero
real.

## 6. Básico vs Avanzado

- **Básico** (por defecto): Inicio, Operaciones e Historial con pantallas simples. Ideal
  para ver estado, dinero y operaciones.
- **Avanzado**: añade Gráfico, Repetición, Diario, Calendario, Estadísticas,
  Configuración, Consola, Ayuda y Reporte (12 pantallas en total). Aquí están los controles
  finos, el backtest y los parámetros.

Puedes cambiar cuando quieras. El bot sigue igual; solo cambia lo que ves.

## 7. Cómo parar

- **El bot:** botón **Detener** en Inicio, o el icono de stop en la barra superior.
- **El servidor:** `Ctrl+C` en la terminal.
- **Emergencia:** en modo Avanzado → Operaciones → **Parada de emergencia**. Bloquea
  entradas y cancela órdenes.

## 8. Desde el teléfono (opcional)

Por defecto solo entra tu PC. Si activas el login y Tailscale, verás una pantalla de
entrada (usuario y clave, o token) y podrás instalar el dashboard como app en la
pantalla de inicio. Pasos en [REMOTE.md](REMOTE.md) y [SEGURIDAD.md](SEGURIDAD.md).

En pantallas pequeñas el menú lateral se abre con el botón **☰** de arriba. Se cierra
tocando fuera, con la **X**, con `Esc` o al elegir una pantalla. Las tablas se deslizan
dentro de su tarjeta; la página no se mueve de lado. El tema y el idioma también están
dentro del menú.

## 9. Cambiar idioma (ES/EN)

Arriba a la derecha hay un selector **ES / EN**. También está en **Configuración →
Avanzado → Apariencia** y en la pantalla de entrada. El cambio se guarda en tu navegador
y se aplica al instante. En **EN**, los mensajes dinámicos del motor y del servidor
(eventos, avisos, errores, fases y motivos) se traducen al inglés; si falta una
traducción, se muestra el texto original en español.

## 10. La tarjeta Primeros pasos

En **Inicio** (modo Básico) hay una tarjeta con 3 pasos:

1. **Elige tus datos:** te lleva a Configuración → Avanzado.
2. **Pon el bot a andar:** te lleva al botón **Empezar**.
3. **Mira tus operaciones:** te lleva al Historial.

Cada paso se marca como **Listo** cuando lo cumples. El paso de datos solo cuenta con
CSV histórico o datos en vivo; el replay simulado es una demo y no lo marca. Cuando
terminas los 3, la tarjeta dice **¡Listo!**. Puedes ocultarla con **Ocultar**; se queda
oculta en ese navegador.

## 11. La tarjeta Sesión

En **Inicio** (modo Básico) hay una tarjeta **Sesión**. Con datos en vivo te dice si el
mercado está abierto o cerrado y cuánto falta para que abra. Con **Replay simulado** o
**CSV histórico** te dice qué tipo de datos estás viendo: no son el mercado en vivo.
Siempre muestra el horario de la sesión (09:00–16:00 ET) y la hora de Nueva York. Se
actualiza sola cada 30 segundos.

## 12. Salud del sistema

En **Configuración → Avanzado → Salud del sistema** ves de un vistazo si todo está bien:
versión, tiempo activo, motor, datos, última vela, base de datos, carpeta de datos,
disco libre y actualización. Es solo lectura: no cambia nada. El botón **Actualizar**
vuelve a consultar. Si algo pide atención, la tarjeta lo marca con un punto ámbar y la
etiqueta **Revisar**.

## 13. Calendario de resultados

En **Estadísticas → Por mes** hay un calendario con el resultado de cada día del mes
(lunes a domingo). Arriba ves el total del mes, las operaciones, los aciertos, el mejor
día y el peor día. Con las flechas cambias de mes y con **Hoy** vuelves al mes actual.
Pasa el ratón o toca un día para ver sus operaciones y sus aciertos. Los días sin
operaciones salen vacíos.

## 14. Monte Carlo (qué es y qué no es)

En **Estadísticas** (modo Avanzado) está la tarjeta **Monte Carlo**. Mezcla tus
operaciones cerradas al azar en bloques de 20 sesiones y simula muchos caminos posibles.

- Ajusta el riesgo por operación, la pérdida máxima, el objetivo de ganancia, las
  sesiones del horizonte y el número de simulaciones.
- Pulsa **Simular** para ver la probabilidad de tocar la pérdida máxima, la de llegar al
  objetivo, la de quedarse en medio, el drawdown máximo esperado y el PnL final esperado.
- Hacen falta al menos 5 sesiones con operaciones cerradas. Si hay menos, la tarjeta
  avisa con un mensaje claro.

**Qué es:** una estimación de riesgo basada en tus resultados reales.
**Qué no es:** una predicción del mercado ni una promesa de ganancia. Los resultados
simulados no prueban que la estrategia sea rentable.

## 15. Prueba en papel

En **Inicio** (modo Básico) y en **Estadísticas** (modo Avanzado) está la tarjeta
**Prueba en papel**. Mide si la ganancia es de verdad o es suerte.

- La meta es **40 operaciones cerradas** en modo paper y **profit factor mayor que
  1.335**. La etiqueta dice **Pasado**, **En camino**, **Por debajo** o **Recién
  empieza**.
- Muestra operaciones, aciertos, media R, neto, profit factor, ganancia media, pérdida
  media, payoff, win rate de equilibrio, expectativa, t estadístico, operaciones que
  faltan para t = 2.0, profit factor sin la mejor operación y sin las 3 mejores, rachas,
  caída máxima, días de espera, factor de recuperación y duración media.
- El botón **Copiar resumen** copia el resultado para pegarlo en un mensaje.
- **Pasado no prueba que la estrategia gane.** Mira el t estadístico y las operaciones
  que faltan: con 72 operaciones y t = 0.98, faltan unas 303 operaciones para t = 2.0.

## 16. Analítica de honestidad

En **Estadísticas** (modo Avanzado), debajo de Monte Carlo, hay tres tarjetas más:

- **Costos y comparación con el mercado:** neto antes de comisiones, comisiones y su
  parte de lo bruto, comisión de equilibrio, escenarios de comisión (1×, 1.5×, 2× y 3×),
  escenarios de deslizamiento (1, 5 y 10 bps por lado) y el bot contra comprar y esperar
  MNQ.
- **Calidad de las salidas:** MFE medio, MAE medio, R realizado medio, R que quedó en la
  mesa, captura de las ganadoras, devolución media, ganadoras que estuvieron en rojo y
  stops que estuvieron +0.5R antes.
- **Riesgo de ruina y Kelly:** Kelly completo, medio Kelly, cuarto de Kelly, riesgo actual
  y tabla de ruina para 0.25%, 0.5%, 1%, 2% y 5% (500 simulaciones, 100 operaciones). Es
  un mapa de estrés, no una promesa.

Todo sale de las operaciones cerradas guardadas. No lee velas futuras ni cambia la
configuración. Más detalle en [ANALITICA.md](ANALITICA.md).

## 17. Riesgo 5% y Retesteo 33%

- La configuración inicial (`data/config.json`) usa **5% de riesgo por operación** con
  tope de **10 contratos**. Mira [RIESGO_5PCT.md](RIESGO_5PCT.md) para los números y el
  riesgo que implica. No subas `max_contracts` por encima de 10.
- En **Configuración → Estrategia** está el interruptor **Retesteo 33% (experimental)**,
  apagado por defecto. Activa `or_retracement` con 0,33 como candidato de investigación.
  No cambia la config viva y no autoriza corridas: ver
  [PRE_REGISTRO_H_RETR33_2026-12-24.md](PRE_REGISTRO_H_RETR33_2026-12-24.md) y su lock
  [pre_registro_h_retr33_20261224.lock.json](pre_registro_h_retr33_20261224.lock.json).
- La investigación que motiva los cambios está en
  [INVESTIGACION_RENTABILIDAD_2026-12-24.md](INVESTIGACION_RENTABILIDAD_2026-12-24.md).
  Nada de esto demuestra que la estrategia sea rentable.

## 18. Atajos del gráfico (y de las páginas)

La barra de lectura del gráfico muestra apertura, máximo, mínimo, cierre y volumen de la
vela bajo el cursor (o de la última). El botón **Ir a la última vela** vuelve a la vela
más reciente.

Con el foco en el gráfico (haz clic en él):

- `←` / `→`: mueven el cursor una vela.
- `Home` / `End`: van a la primera o última vela.
- `+` / `−`: acercan o alejan.
- `Esc`: quitan el cursor.

En modo **Avanzado**, las teclas `1` a `9`, `0`, `C` y `R` abren Inicio, Gráfico,
Repetición, Operaciones, Historial, Diario, Calendario, Estadísticas, Configuración,
Consola, Ayuda y Reporte (`0` es Ayuda, `C` es Calendario y `R` es Reporte). En modo **Básico**, `1` Inicio, `2` Operaciones y `3`
Historial. La tecla `?` abre o cierra la ventana de atajos y `Esc` la cierra. Los atajos
no se activan mientras escribes en un campo.

En **Repetición** (modo Avanzado) repasas tus operaciones en papel una por una sobre el
gráfico. `←`/`→` cambian de operación, **Reproducir** avanza sola cada 2,5 s y **Pausar**
la detiene. La lista de la derecha salta a cualquier operación.

En **Diario** (modo Avanzado, tecla `6`) ves tus operaciones cerradas con su nota y sus
etiquetas, de la más nueva a la más vieja. Pulsa **Editar diario** para escribir la nota
y añadir hasta 5 etiquetas cortas (por ejemplo fomo, news, reentry, plan). Haz clic en
una etiqueta para filtrar la lista o escribe en **Buscar en notas**. Cada etiqueta
muestra operaciones, aciertos, P&L neto, profit factor y R medio.

En **Calendario** (modo Avanzado, tecla `C`) ves el P&L de cada día en una cuadrícula de
mes, de lunes a domingo. Cada día con operaciones muestra su P&L neto y cuántas
operaciones cerró; los días sin operaciones quedan vacíos. Las flechas cambian de mes,
**Hoy** vuelve al mes actual y a la derecha de cada semana está su total. Arriba ves el
total del mes, el mejor día, el peor día, los días verdes, los días rojos y los días con
operaciones. Haz clic en un día para ver sus operaciones (hora, lado, P&L y R) y abrirlas
en **Repetición**.

En **Reporte** (modo Avanzado, tecla `R`) ves el resumen del periodo listo para imprimir
o guardar en PDF. Elige **Este mes**, **Mes pasado**, **Últimos 3 meses** o **Todo**.
Arriba están las métricas, luego la curva de equity y la tabla de operaciones.
**Imprimir / PDF** abre la impresión del navegador y **Descargar CSV** baja las
operaciones del periodo.

`Ctrl+K` (o `⌘K` en Mac) o el botón **Buscar** de la barra superior abren la paleta de
comandos. Escribe para buscar una página o una acción (Empezar, Pausar, Detener, tema,
idioma, atajos), muévete con `↑`/`↓` y pulsa `Enter`. `Esc` la cierra.

## 19. Página Ayuda

En modo **Avanzado**, la barra lateral tiene **Ayuda** (icono `?`, tecla `0`). Ahí
encuentras una guía de 5 pasos, un glosario, preguntas frecuentes y los atajos de
teclado. El buscador filtra el glosario y las preguntas mientras escribes. También
puedes abrirla desde el enlace **¿Dudas? Abre la Ayuda** al pie de Inicio en modo
Básico. El botón **Ver la guía completa en GitHub** abre este documento.

## 20. Copia de seguridad (descargar y restaurar)

En **Configuración → Avanzado → Copia de seguridad**:

- **Descargar copia:** baja un ZIP `yedbot-backup-YYYYMMDD-HHMM.zip` con tu
  configuración (`config.json`), tus notificaciones (`notify.json`, si existen) y un
  `manifest.json`. No incluye la base de datos ni los registros.
- **Restaurar copia:** elige el ZIP, confirma y listo. Antes de cambiar nada, la
  configuración actual se guarda como `config.json.bak-<fecha>`. Después de restaurar,
  reinicia la app para aplicar los cambios.

Guarda el ZIP en un lugar seguro, por ejemplo una carpeta en la nube.

## 21. Notificaciones por Telegram o ntfy

Además de las alertas de la campana, el bot puede avisarte por **Telegram** o **ntfy**
cuando abre o cierra una operación, cuando se detiene o si hay un error.

1. Ve a **Configuración → Avanzado → Notificaciones**.
2. Elige **Telegram** o **ntfy** y completa los datos.
3. En **Avisos que quieres recibir** marca o desmarca los 6 tipos de aviso (entrada
   ejecutada, operación cerrada, motor detenido, parada de emergencia, límite de pérdida
   diaria y errores del motor).
4. Pulsa **Guardar notificaciones**.
5. Pulsa **Probar** para recibir un mensaje de prueba.

El token se guarda solo en tu equipo y no se muestra en pantalla. Más detalle en
[NOTIFICACIONES.md](NOTIFICACIONES.md).

## 22. Más cosas

- **Tema:** selector **Auto / Claro / Oscuro** en la barra superior.
- **Alertas:** botón **Alertas** (la campana) para avisos en pantalla, notificación del
  navegador y sonido.
- **Alertas de precio:** en **Gráfico** (Avanzado) u **Operaciones** (Básico) agrega un
  nivel (**Sube** o **Baja**) con nota opcional y pulsa **Agregar alerta**. Al llegar,
  avisa con aviso en pantalla, notificación y sonido; queda **Tocada** y puedes
  **Reactivarla** o eliminarla.
- **Calculadora de posición:** en **Operaciones** (Básico) calcula cuántos contratos MNQ
  usar según tu capital, el riesgo por operación y la distancia al stop. Es para operar a
  mano; el bot calcula su propio tamaño.
- **Paleta de comandos:** `Ctrl+K` (o `⌘K` en Mac) o el botón **Buscar** de la barra
  superior para ir a una página o ejecutar una acción.
- **Buscador en Configuración:** en **Configuración** (modo Avanzado) hay un campo
  **Buscar ajuste…** arriba que filtra por sección, campo o ayuda mientras escribes.
  Busca en todas las pestañas; si no hay resultados muestra **Sin resultados** con botón
  **Limpiar**. Al guardar se envía toda la configuración.
- **Exportar:** en **Historial** (modo Avanzado) están **Exportar CSV** y **Exportar
  informe**.
- **Diario:** cada operación cerrada tiene notas, etiquetas y captura.
- **Calendario:** página **Calendario** (modo Avanzado) con el P&L de cada día, totales
  por semana y por mes, y el detalle de las operaciones de cada día.
- **Reporte:** página **Reporte** (modo Avanzado, tecla `R`) con métricas, curva de
  equity y tabla de operaciones del periodo. **Imprimir / PDF** y **Descargar CSV**.
- **Aviso legal:** al pie de todas las pantallas, con enlace a [LEGAL.md](LEGAL.md).

## 23. Qué no esperar

- No hay dinero real. LIVE está bloqueado.
- Los resultados simulados no prueban rentabilidad.
- El bot no opera solo al arrancar: hay que pulsar Empezar.
- El Monte Carlo no predice el futuro ni promete ganancias.
- **Prueba en papel** en **Pasado** no prueba que la estrategia gane: mira el t y las
  operaciones que faltan.
- El riesgo 5% multiplica las pérdidas por 5 si la ventaja real es cero.

## 24. Siguientes pasos

- [GLOSARIO.md](GLOSARIO.md) — palabras de trading en simple.
- [ANALITICA.md](ANALITICA.md) — prueba en papel, costos, salidas y riesgo de ruina.
- [README.md](../README.md) — resumen del proyecto.
- [docs/README.md](README.md) — índice de todos los documentos.
