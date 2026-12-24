# Informe en HTML

En **Estadísticas** y en **Historial** (modo Avanzado) hay un botón **Exportar informe**.

Al pulsarlo se descarga un archivo `.html` con:

- El periodo y el rango de fechas.
- Un resumen de la configuración activa.
- Las métricas: win rate, profit factor, expectativa, drawdown, Sharpe/Sortino y R.
- La curva de equity en SVG.
- La tabla de operaciones.

El archivo es autocontenido: el CSS y el gráfico van dentro. No necesita internet ni
archivos externos. Ábrelo en el navegador y usa **Imprimir → Guardar como PDF** si
quieres un PDF.

En **Estadísticas** el informe usa el periodo seleccionado. En **Historial** la lista
respeta los filtros de dirección, resultado y señal; las métricas corresponden al
periodo elegido.

El informe se arma en el navegador con los datos que ya muestra el panel. No hay un
endpoint nuevo en el servidor.

## Página Reporte

En modo **Avanzado**, la página **Reporte** (tecla `R`) muestra el informe en pantalla.
Elige **Este mes**, **Mes pasado**, **Últimos 3 meses** o **Todo**; las métricas, la
curva de equity y la tabla de operaciones cambian con el periodo. **Imprimir / PDF**
abre la impresión del navegador con un encabezado limpio (sin menú ni barra lateral) y
**Descargar CSV** baja las operaciones del periodo. Si no hay operaciones, la página lo
dice y el botón de CSV queda apagado.

## Exportar CSV

En **Historial** (modo Avanzado) el botón **Exportar CSV** descarga las operaciones
filtradas en un archivo `.csv` separado por `;` y con BOM para Excel. Incluye las notas,
etiquetas y captura del diario. Respeta los filtros de periodo, dirección, resultado y
tipo de señal.
