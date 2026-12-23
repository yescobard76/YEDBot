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
  También hay botones de **Alertas** (campana), tema (**Auto / Claro / Oscuro**) y ayuda
  (**?**).
- Barra lateral: **Inicio**, **Operaciones** e **Historial** (modo Básico).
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
6. Vuelve a **Inicio** (modo Básico) y pulsa **Empezar**. Si el botón dice **Reanudar**,
   pulsa una vez: el bot quedará **Detenido**. Pulsa **Empezar** otra vez.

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
4. Pulsa **Guardar cambios**. Si el botón dice **Reanudar**, pulsa una vez y luego pulsa
   **Empezar**.

El aviso cambia a **HISTÓRICO REAL · CSV**. Sigue siendo paper trading: no se envía dinero
real.

## 6. Básico vs Avanzado

- **Básico** (por defecto): Inicio, Operaciones e Historial con pantallas simples. Ideal
  para ver estado, dinero y operaciones.
- **Avanzado**: añade Gráfico, Estadísticas, Configuración y Consola. Aquí están los
  controles finos, el backtest y los parámetros.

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

## 9. Más cosas

- **Tema:** selector **Auto / Claro / Oscuro** en la barra superior.
- **Alertas:** botón **Alertas** (la campana) para avisos en pantalla, notificación del
  navegador y sonido.
- **Exportar:** en **Historial** (modo Avanzado) están **Exportar CSV** y **Exportar
  informe**.
- **Diario:** cada operación cerrada tiene notas, etiquetas y captura.
- **Aviso legal:** al pie de todas las pantallas, con enlace a [LEGAL.md](LEGAL.md).

## 10. Qué no esperar

- No hay dinero real. LIVE está bloqueado.
- Los resultados simulados no prueban rentabilidad.
- El bot no opera solo al arrancar: hay que pulsar Empezar.

## 11. Siguientes pasos

- [GLOSARIO.md](GLOSARIO.md) — palabras de trading en simple.
- [README.md](../README.md) — resumen del proyecto.
- [docs/README.md](README.md) — índice de todos los documentos.
