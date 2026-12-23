import { Lang } from './i18n';
import { exitReasonLabel } from './utils';

/**
 * Traducción al inglés de los mensajes dinámicos que llegan del servidor y del
 * motor (eventos, errores de la API, fases, motivos de cierre, etc.).
 *
 * El backend sigue hablando en español: aquí solo se traduce lo que se muestra
 * en el panel cuando el idioma es EN. Si un mensaje no está en la lista, se
 * devuelve tal cual para no inventar texto.
 */

const EXACT_EN: Record<string, string> = {
  // Motor y eventos
  'Motor iniciado': 'Engine started',
  'Motor reanudado': 'Engine resumed',
  'Motor detenido': 'Engine stopped',
  'Motor pausado': 'Engine paused',
  'Motor en marcha': 'Engine running',
  'Motor listo; inicio manual requerido': 'Engine ready; manual start required',
  'El motor no está en marcha': 'The engine is not running',
  'El motor no está pausado': 'The engine is not paused',
  'Límite de pérdida diaria alcanzado: el motor se reanuda en la próxima sesión':
    'Daily loss limit reached: the engine resumes on the next session',
  'No hay una tarea de replay activa; el motor queda detenido. Usa Iniciar para arrancarlo de nuevo':
    'There is no active replay task; the engine is stopped. Use Start to launch it again',
  'Fin de los datos disponibles; motor detenido': 'End of available data; engine stopped',
  'Nueva sesión: freno diario desactivado; motor reanudado':
    'New session: daily brake cleared; engine resumed',
  'Operación duplicada ignorada: la señal ya estaba registrada':
    'Duplicate trade ignored: the signal was already recorded',
  'Parada de emergencia desactivada manualmente': 'Emergency stop cleared manually',
  'Configuración actualizada': 'Configuration updated',
  'Configuración guardada': 'Configuration saved',
  'Posición abierta restaurada desde la base de datos':
    'Open position restored from the database',
  'Posición restaurada tras reinicio; el motor seguirá gestionando SL/TP.':
    'Position restored after restart; the engine will keep managing SL/TP.',
  'No hay posición abierta': 'No open position',
  'No se pudo cerrar': 'Could not close',
  'No había órdenes pendientes': 'There were no pending orders',
  'Parada de emergencia activada': 'Emergency stop triggered',
  'Emergencia desactivada': 'Emergency stop cleared',
  'No hay broker conectado': 'No broker connected',
  'Broker desconectado': 'Broker disconnected',
  'Broker simulado conectado': 'Simulated broker connected',
  'Broker simulado conectado · todo cuadra': 'Simulated broker connected · everything matches',
  'Sin proveedor de datos': 'No data provider',
  'Sin proveedor de datos disponible': 'No data provider available',
  'Esperando datos de mercado': 'Waiting for market data',
  'Pausa manual desde la interfaz': 'Manual pause from the dashboard',
  'Cancelación manual': 'Manual cancellation',
  'Cancelación manual desde la interfaz': 'Manual cancellation from the dashboard',
  'Cambio de sesión': 'Session change',
  'Cierre de sesión': 'Session close',
  'Cierre forzado de prop firm': 'Prop firm forced close',
  'Ventana de noticias': 'News window',
  'Reinicio de estadísticas': 'Stats reset',
  'Intervención manual': 'Manual intervention',
  'Intervención manual del operador': 'Manual operator intervention',
  'Restaurada': 'Restored',
  'Pérdida diaria': 'Daily loss',
  'entrada pendiente al entrar en la ventana de exclusión':
    'pending entry entering the exclusion window',
  'entrada en ventana de noticia': 'entry in news window',

  // Riesgo y motivos de bloqueo
  'Valor de tick inválido': 'Invalid tick value',
  'Ventana de noticias activa': 'News window active',
  'Sin datos de ORB para validar la relación stop/ORB':
    'No ORB data to validate the stop/ORB ratio',
  'Ancho de ORB inválido para validar la relación stop/ORB':
    'Invalid ORB width to validate the stop/ORB ratio',
  'Relación stop/ORB inválida': 'Invalid stop/ORB ratio',
  'Ya existe una orden de entrada pendiente': 'An entry order is already pending',
  'Máximo de posiciones simultáneas alcanzado': 'Maximum concurrent positions reached',
  'Máximo de operaciones diarias alcanzado': 'Maximum daily trades reached',
  'Límite de pérdida diaria alcanzado': 'Daily loss limit reached',
  'Regla de consistencia: mejor día alcanzado': 'Consistency rule: best day reached',
  'Posición abierta; esperando gestión': 'Open position; waiting for management',
  'Cuenta de prop firm bloqueada.': 'Prop firm account locked.',

  // LIVE y configuración
  'LIVE bloqueado: configura un broker (Tradovate, IBKR o Rithmic).':
    'LIVE locked: configure a broker (Tradovate, IBKR or Rithmic).',
  "LIVE bloqueado: activa 'live_enabled' tras validar paper trading.":
    "LIVE locked: enable 'live_enabled' after validating paper trading.",
  "LIVE bloqueado: escribe 'HABILITAR LIVE' en la confirmación explícita.":
    "LIVE locked: type 'HABILITAR LIVE' in the explicit confirmation.",
  'LIVE no disponible: el adaptador del broker aún no está conectado a una cuenta real. Se requieren credenciales, permisos de datos CME y validación previa en paper.':
    'LIVE not available: the broker adapter is not connected to a real account yet. Credentials, CME data permissions and prior paper validation are required.',
  'Ejecución bloqueada: el feed es sintético y no representa el mercado real. Configura un CSV histórico validado o exporta YED_ALLOW_SIMULATED=1 solo para una demo explícita.':
    'Execution blocked: the feed is synthetic and does not represent the real market. Configure a validated historical CSV or export YED_ALLOW_SIMULATED=1 only for an explicit demo.',
  'Hay una posición abierta. Los cambios de estrategia/riesgo/datos no se aplican a una operación en curso sin confirmación explícita.':
    'There is an open position. Strategy/risk/data changes are not applied to an ongoing trade without explicit confirmation.',
  'Hay una posición abierta. Ciérrala antes de reiniciar las estadísticas.':
    'There is an open position. Close it before resetting stats.',
  'Hay una posición abierta. Ciérrala antes de actualizar.':
    'There is an open position. Close it before updating.',
  'Hay una posición abierta guardada. Ciérrala antes de actualizar.':
    'There is a saved open position. Close it before updating.',
  'Hay una entrada pendiente. Espera o cancélala antes de actualizar.':
    'There is a pending entry. Wait for it or cancel it before updating.',
  'El motor está activo. Detén el motor antes de actualizar.':
    'The engine is running. Stop the engine before updating.',
  'No hay proveedor de datos configurado. Elige broker (Tradovate, IBKR o Rithmic), completa credenciales en variables de entorno y vuelve a intentarlo. Mientras tanto usa Paper Trading con replay simulado.':
    'No data provider configured. Choose a broker (Tradovate, IBKR or Rithmic), fill in credentials in environment variables and try again. Meanwhile use Paper Trading with simulated replay.',
  'Datos sintéticos de replay; no son cotizaciones reales del mercado.':
    'Synthetic replay data; not real market quotes.',
  'Formato de hora inválido, use HH:MM': 'Invalid time format, use HH:MM',
  'Hora fuera de rango': 'Time out of range',
  'El inicio del Opening Range debe ser anterior al fin':
    'The Opening Range start must be before the end',
  'La ventana de exclusión requiere hora de inicio y fin':
    'The exclusion window requires a start and end time',
  'El inicio de la exclusión debe ser anterior al fin':
    'The exclusion start must be before the end',
  'vol_reference_bars debe ser mayor que vol_lookback_bars':
    'vol_reference_bars must be greater than vol_lookback_bars',

  // Etiquetas de datos y fases
  'REPLAY SIMULADO': 'SIMULATED REPLAY',
  'CSV HISTÓRICO REAL': 'REAL HISTORICAL CSV',
  'DATOS EN VIVO': 'LIVE DATA',
  'SIN CONEXIÓN': 'NO CONNECTION',
  'Sin proveedor': 'No provider',
  'Replay simulado': 'Simulated replay',
  'CSV histórico': 'Historical CSV',
  'Datos en vivo': 'Live data',
  'Sin conexión': 'Not connected',
  'sin contrato declarado': 'no declared contract',
  'ajustada': 'adjusted',
  'raw': 'raw',
  'Sesión iniciada': 'Session started',
  'Ruptura detectada': 'Breakout detected',
  'Divergencia SMT': 'SMT divergence',
  'Confirmación de entrada': 'Entry confirmation',
  'Gestión de operación': 'Trade management',
  'Esperando el inicio de la sesión': 'Waiting for the session to start',
  'Formando rango': 'Forming range',
  'Esperando cierre posterior al Opening Range':
    'Waiting for a close after the Opening Range',
  'Esperando divergencia NQ/ES': 'Waiting for NQ/ES divergence',
  'Sin ruptura confirmada': 'No confirmed breakout',
  'Sin señal': 'No signal',
  'En espera de ejecución': 'Waiting for execution',
  'Ruptura por mecha sin cierre de confirmación':
    'Wick breakout without confirmation close',
  'Esperando ruptura del rango': 'Waiting for range breakout',
  'Falso rompimiento: el precio cerró de vuelta al otro extremo del rango':
    'False breakout: the price closed back at the other end of the range',
  'Setup invalidado': 'Setup invalidated',
  'SMT desactivado en la configuración': 'SMT disabled in settings',
  'Bloqueado: la estrategia exige divergencia SMT':
    'Blocked: the strategy requires SMT divergence',
  'Entrada directa a la ruptura (variante configurada)':
    'Direct entry at breakout (configured variant)',
  'Fuera de la ventana de operación': 'Outside the trading window',
  'Fuera de la ventana permitida para operar': 'Outside the allowed trading window',
  'No se pudo determinar el Stop Loss': 'Could not determine the Stop Loss',
  'Sin referencia estructural válida para el Stop Loss':
    'No valid structural reference for the Stop Loss',
  'Señal validada, pendiente de ejecución': 'Signal validated, pending execution',
  'Setup expirado antes de completar el retesteo':
    'Setup expired before completing the retest',
  'Falso rompimiento': 'False breakout',
  'Opening Range confirmado': 'Opening Range confirmed',
  'Opening Range completado': 'Opening Range completed',
  'Retesteo': 'Retest',
  'Ruptura confirmada según la señal': 'Breakout confirmed by the signal',
  'Confirmada': 'Confirmed',
  'Confirmado': 'Confirmed',
  'Desactivada en la señal': 'Disabled in the signal',
  'Entrada directa': 'Direct entry',
  'Posición abierta': 'Open position',
  '50% del Opening Range': '50% of the Opening Range',
  'nivel de ruptura': 'breakout level',
  '50% de la pierna de ruptura': '50% of the breakout leg',
  'precio de ruptura': 'breakout price',
  'sin evento alto entre 09:30 y 15:55 ET':
    'no high-impact event between 09:30 and 15:55 ET',
  'sin evento USD alto': 'no high-impact USD event',
  'news_filter_enabled=False (filtro apagado; el motor no cambia)':
    'news_filter_enabled=False (filter off; the engine does not change)',
  'sin hora': 'no time',

  // Errores de la API
  'Host no permitido': 'Host not allowed',
  'Origen no permitido': 'Origin not allowed',
  'Acción no válida': 'Invalid action',
  'Operación no encontrada': 'Trade not found',
  'date_from inválido': 'Invalid date_from',
  'date_to inválido': 'Invalid date_to',
  'date_from no puede ser posterior a date_to':
    'date_from cannot be later than date_to',
  'week_of debe ser una fecha YYYY-MM-DD': 'week_of must be a YYYY-MM-DD date',
  'start_date debe ser YYYY-MM-DD': 'start_date must be YYYY-MM-DD',
  'El informe de validación forward no está generado.':
    'The forward validation report has not been generated.',
  'No se pudo aplicar la actualización.': 'Could not apply the update.',
  'Solo se puede conectar el broker simulado. Los brokers reales están bloqueados (LIVE bloqueado).':
    'Only the simulated broker can be connected. Real brokers are locked (LIVE locked).',
  'LIVE bloqueado: el broker simulado solo se conecta en modo paper.':
    'LIVE locked: the simulated broker only connects in paper mode.',
  'Ya hay un broker conectado. Desconéctalo primero.':
    'A broker is already connected. Disconnect it first.',
  'Eliminar los backtests requiere confirmación explícita: envía confirm_delete_backtests=true.':
    'Deleting backtests requires explicit confirmation: send confirm_delete_backtests=true.',
  'Corrida sin outbox de ledger': 'Run without ledger outbox',
  'hypothesis_id no puede estar vacío ni contener saltos de línea':
    'hypothesis_id cannot be empty or contain line breaks',
  'hypothesis_id requiere una corrida individual (compare=false)':
    'hypothesis_id requires a single run (compare=false)',
  'La comparación requiere entre 2 y 4 resultados':
    'Comparison requires between 2 and 4 results',
  'baseline_id debe estar incluido en result_ids':
    'baseline_id must be included in result_ids',
  'Corrida de backtest no encontrada': 'Backtest run not found',
  'Resultado de backtest no encontrado': 'Backtest result not found',
  'Indica la ruta del CSV a validar': 'Enter the CSV path to validate',
  'El archivo debe tener extensión .csv': 'The file must have a .csv extension',
  'series_mode debe ser raw o adjusted': 'series_mode must be raw or adjusted',

  // Copia de seguridad
  'El archivo está vacío.': 'The file is empty.',
  'El archivo es demasiado grande (máximo 2 MB).':
    'The file is too large (maximum 2 MB).',
  'El archivo no es un ZIP válido.': 'The file is not a valid ZIP.',
  'El ZIP está vacío.': 'The ZIP is empty.',
  'El ZIP contiene carpetas no permitidas.': 'The ZIP contains disallowed folders.',
  'El ZIP contiene rutas no permitidas.': 'The ZIP contains disallowed paths.',
  'El ZIP está protegido con contraseña y no se puede leer.':
    'The ZIP is password-protected and cannot be read.',
  'El contenido del ZIP es demasiado grande.': 'The ZIP content is too large.',
  'El ZIP usa una compresión no soportada.': 'The ZIP uses an unsupported compression.',
  'No se pudo leer el contenido del ZIP.': 'Could not read the ZIP content.',
  'El ZIP no contiene config.json.': 'The ZIP does not contain config.json.',
  'Copia restaurada. Reinicia la app para aplicar los cambios.':
    'Backup restored. Restart the app to apply the changes.',

  // Notificaciones
  'Notificaciones guardadas.': 'Notifications saved.',
  'Mensaje de prueba enviado. Revisa tu Telegram o ntfy.':
    'Test message sent. Check your Telegram or ntfy.',
  'No se pudo enviar el mensaje de prueba.': 'Could not send the test message.',
  'Error desconocido.': 'Unknown error.',
  'Proveedor no válido. Usa off, telegram o ntfy.':
    'Invalid provider. Use off, telegram or ntfy.',
  'Falta el token del bot de Telegram.': 'Missing Telegram bot token.',
  'Falta el chat ID de Telegram.': 'Missing Telegram chat ID.',
  'Falta la URL de ntfy.': 'Missing ntfy URL.',
  'La URL de ntfy debe empezar por http:// o https://.':
    'The ntfy URL must start with http:// or https://.',
  'El mensaje está vacío.': 'The message is empty.',
  'Las notificaciones están apagadas o incompletas.':
    'Notifications are off or incomplete.',
  'No se pudo conectar con el servidor. Revisa la URL y tu conexión.':
    'Could not connect to the server. Check the URL and your connection.',
  'No se pudo enviar el mensaje.': 'Could not send the message.',
  'Telegram rechazó el token o el chat. Revisa los datos.':
    'Telegram rejected the token or chat. Check the details.',
  'Telegram rechazó el mensaje. Revisa el chat ID.':
    'Telegram rejected the message. Check the chat ID.',
  'ntfy rechazó el token. Revisa el token del tema.':
    'ntfy rejected the token. Check the topic token.',
  'Mensaje de prueba de YEDBot. Si lo ves, las notificaciones funcionan.':
    'YEDBot test message. If you see this, notifications work.',

  // Actualización
  'No se pudo consultar GitHub. Revisa la conexión e inténtalo de nuevo.':
    'Could not reach GitHub. Check your connection and try again.',
  'Hay cambios locales sin guardar en el código. Guárdalos o descártalos antes de actualizar.':
    'There are uncommitted local changes in the code. Save or discard them before updating.',
  'Hay commits locales que no están en GitHub. Súbelos antes de actualizar.':
    'There are local commits not on GitHub. Push them before updating.',
  'Esta copia no es un repositorio git.': 'This copy is not a git repository.',
  'No se pudo leer el commit actual.': 'Could not read the current commit.',
  'No se pudo leer la rama actual.': 'Could not read the current branch.',
  'Ya hay una actualización en curso.': 'An update is already in progress.',
  'Ya tienes la última versión.': 'You already have the latest version.',
  'Actualización aplicada. Reinicia la app para usar la nueva versión.':
    'Update applied. Restart the app to use the new version.',
  'git no está instalado o no está en el PATH': 'git is not installed or not in PATH',
  'git pull falló': 'git pull failed',
  'error de red': 'network error',
  'desconocida': 'unknown',

  // Backtests y presets
  'ORB solo (entrada directa)': 'ORB only (direct entry)',
  'ORB + SMT (entrada directa)': 'ORB + SMT (direct entry)',
  'ORB + retesteo 50%': 'ORB + 50% retest',
  'ORB + SMT + retesteo (completa)': 'ORB + SMT + retest (full)',
  'Base actual (sin cambios)': 'Current baseline (no changes)',
  'Entrada directa en ruptura': 'Direct entry at breakout',
  'Retesteo del nivel ORH/ORL': 'Retest of ORH/ORL level',
  'Retroceso 30% del OR': '30% OR pullback',
  'Retroceso 38.2% del OR': '38.2% OR pullback',
  'SMT ventana 90 min': 'SMT 90 min window',
  'SMT ventana 120 min': 'SMT 120 min window',
  'SMT tolerancia 12 ticks': 'SMT 12 tick tolerance',
  'SMT tolerancia 16 ticks': 'SMT 16 tick tolerance',
  'Tolerancia retesteo 24 ticks': '24 tick retest tolerance',
  'Tolerancia retesteo 40 ticks': '40 tick retest tolerance',
  'Validez setup 180 min': 'Setup validity 180 min',
  'Validez setup 240 min': 'Setup validity 240 min',
  'Swing estructural 5 velas': '5-candle structural swing',
  'Swing estructural 6 velas': '6-candle structural swing',
  'Buffer SL 8 ticks': 'SL buffer 8 ticks',
  'Buffer SL 12 ticks': 'SL buffer 12 ticks',
  'Sin cierre de recuperación': 'No recovery close',
  'Tope SL 600 ticks (control)': 'SL cap 600 ticks (control)',
  'Objetivo 2.0R': '2.0R target',
  'Objetivo 2.5R': '2.5R target',
  'Nivel OR + tope SL 600': 'OR level + SL cap 600',
  'Entrada directa + tope SL 600': 'Direct entry + SL cap 600',
  'Stop profundo + tope SL 600': 'Deep stop + SL cap 600',
  'Combinado solicitado (frecuencia + SL)': 'Requested combo (frequency + SL)',
  'Configuración activa; referencia para todos los deltas.':
    'Active configuration; reference for all deltas.',
  'Entra al confirmar la ruptura, sin esperar retroceso.':
    'Enters when the breakout is confirmed, without waiting for a pullback.',
  'Espera el retesteo del nivel roto, no del 50% del rango.':
    'Waits for a retest of the broken level, not the 50% of the range.',
  'Retroceso superficial: ORH/ORL menos 30% del ancho del rango.':
    'Shallow pullback: ORH/ORL minus 30% of the range width.',
  'Retroceso superficial: ORH/ORL menos 38.2% del ancho del rango.':
    'Shallow pullback: ORH/ORL minus 38.2% of the range width.',
  'Permite comparar pivotes separados hasta 90 minutos.':
    'Allows comparing pivots up to 90 minutes apart.',
  'Permite comparar pivotes separados hasta 120 minutos.':
    'Allows comparing pivots up to 120 minutes apart.',
  'Absorbe 12 ticks de ruido en el extremo equivalente del ES.':
    'Absorbs 12 ticks of noise at the equivalent ES extreme.',
  'Absorbe 16 ticks de ruido en el extremo equivalente del ES.':
    'Absorbs 16 ticks of noise at the equivalent ES extreme.',
  'Acepta el toque de la referencia hasta 24 ticks; más tolerancia produce más retesteos válidos, también más entradas tardías.':
    'Accepts the reference touch up to 24 ticks; more tolerance produces more valid retests, also more late entries.',
  'Acepta el toque de la referencia hasta 40 ticks; es el extremo más permisivo de esta comparación.':
    'Accepts the reference touch up to 40 ticks; it is the most permissive end of this comparison.',
  'Da tres horas para completar SMT y retesteo.':
    'Gives three hours to complete SMT and retest.',
  'Da cuatro horas para completar SMT y retesteo.':
    'Gives four hours to complete SMT and retest.',
  'Confirma el swing 15m con 5 velas para el SL.':
    'Confirms the 15m swing with 5 candles for the SL.',
  'Confirma el swing 15m con 6 velas para el SL.':
    'Confirms the 15m swing with 6 candles for the SL.',
  'Separa el SL de la estructura con 8 ticks.':
    'Separates the SL from the structure by 8 ticks.',
  'Separa el SL de la estructura con 12 ticks.':
    'Separates the SL from the structure by 12 ticks.',
  'Acepta el rechazo dentro de la tolerancia sin esperar vela de recuperación.':
    'Accepts the rejection within tolerance without waiting for a recovery candle.',
  'Levanta solo max_sl_ticks a 600 y no cambia risk_per_trade_pct. Con el perfil por defecto (25k/1%), los stops de 501–600 ticks quedan en qty=0.':
    'Raises only max_sl_ticks to 600 and does not change risk_per_trade_pct. With the default profile (25k/1%), stops of 501–600 ticks end up at qty=0.',
  'TP a dos veces la distancia del SL.': 'TP at twice the SL distance.',
  'TP a 2.5 veces la distancia del SL.': 'TP at 2.5 times the SL distance.',
  'Espera el retesteo de ORH/ORL y levanta solo max_sl_ticks a 600; conserva risk_per_trade_pct para separar el cap del presupuesto.':
    'Waits for the ORH/ORL retest and raises only max_sl_ticks to 600; keeps risk_per_trade_pct to separate the cap from the budget.',
  'Entrada directa sin retesteo con el tope de 600 ticks; separa el efecto de la entrada del de la financiación del stop.':
    'Direct entry without retest with the 600-tick cap; separates the entry effect from the stop financing.',
  'Swing 6 y buffer 12 con el tope de 600 ticks; mide si el stop profundo es financiable sin cambiar el presupuesto de riesgo.':
    'Swing 6 and buffer 12 with the 600-tick cap; measures whether the deep stop is affordable without changing the risk budget.',
  'Retroceso 38.2%, SMT 120 min/16 ticks, validez 240, swing 6, buffer 12, sin recuperación y 2.5R. Solo como candidato exploratorio.':
    '38.2% pullback, SMT 120 min/16 ticks, validity 240, swing 6, buffer 12, no recovery and 2.5R. Exploratory candidate only.',
  'Los presets se aplican solo a la simulación, nunca al motor en vivo; no ejecutan el holdout ni modifican la configuración activa.':
    'Presets apply only to the simulation, never to the live engine; they do not run the holdout or change the active configuration.',
  'Comparación exploratoria sobre el mismo dataset. Los presets no se aplican a la configuración activa ni al holdout.':
    'Exploratory comparison on the same dataset. Presets are not applied to the active configuration or the holdout.',

  // Estadísticas
  'Larga': 'Long',
  'Corta': 'Short',
  'Lun': 'Mon',
  'Mar': 'Tue',
  'Mié': 'Wed',
  'Jue': 'Thu',
  'Vie': 'Fri',
  'Sáb': 'Sat',
  'Dom': 'Sun',

  // Validación de CSV
  'La columna expiry requiere la columna contract':
    'The expiry column requires the contract column',
  'Columna volume ausente: se usa 0 en todas las velas':
    'Missing volume column: 0 is used for all candles',
  'El CSV no contiene filas': 'The CSV contains no rows',
  'Se necesitan al menos 2 velas comunes para operar/backtestear':
    'At least 2 common candles are needed to trade/backtest',
  'No hay velas comunes entre las series': 'There are no common candles between series',
  'expiry no declarado: se deriva el tercer viernes del mes del contrato':
    'expiry not declared: derived from the third Friday of the contract month',
  'No quedan sesiones utilizables después de excluir las sesiones de roll':
    'No usable sessions remain after excluding roll sessions',
  'No quedan sesiones utilizables después de excluir rolls':
    'No usable sessions remain after excluding rolls',
  'Sin velas comunes para validar sesiones': 'No common candles to validate sessions',
  'sin velas sincronizadas': 'no synchronized candles',
  'CSV forward bloqueado: no contiene velas':
    'Forward CSV blocked: it contains no candles',
  'contract vacío': 'empty contract',
  'expiry vacío': 'empty expiry',
  'archivo inválido': 'invalid file',
  'volumen 0': 'zero volume',
  'No hay velas para validar sesiones': 'No candles to validate sessions',
  'datos inválidos': 'invalid data',
  'valor inválido': 'invalid value',
  'sin sesión previa': 'no previous session',
  'size_at_fill_zero: qty 0 al fill': 'size_at_fill_zero: qty 0 at fill',
  'Variantes': 'Variants',
};

type PatternRule = {
  pattern: RegExp;
  replace: (match: RegExpExecArray) => string;
};

function en(text: string): string {
  return translateServerMessage(text, 'en');
}

function biasEn(value: string): string {
  const lower = value.toLowerCase();
  if (lower === 'alcista' || lower === 'bullish') return 'bullish';
  if (lower === 'bajista' || lower === 'bearish') return 'bearish';
  return value;
}

function cap(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function sideEn(value: string): string {
  if (value === 'larga' || value === 'long') return 'long';
  if (value === 'corta' || value === 'short') return 'short';
  return value;
}

function refNameEn(name: string): string {
  const exact = EXACT_EN[name];
  if (exact) return exact;
  const retest = /^retesteo ([\d.]+)% del semiancho$/.exec(name);
  if (retest) return `retest ${retest[1]}% of the half-width`;
  const pullback = /^retroceso ([\d.]+)% del Opening Range$/.exec(name);
  if (pullback) return `${pullback[1]}% pullback of the Opening Range`;
  return name;
}

function closeLabelEn(label: string): string {
  const map: Record<string, string> = {
    'Stop Loss': 'Stop Loss',
    'Take Profit': 'Take Profit',
    'cierre manual': 'manual close',
    'cierre de sesión': 'session close',
    'cambio de datos': 'data feed change',
    'parada de emergencia': 'emergency stop',
  };
  if (map[label]) return map[label];
  return exitReasonLabel(label, 'en');
}

function translateEntryReasonTail(tail: string): string {
  let rest = tail;
  rest = rest.replace(
    / · SMT (alcista|bajista) \(NQ ([\d.]+), ES ([\d.]+)\)/,
    (_m, bias: string, nq: string, es: string) => ` · SMT ${biasEn(bias)} (NQ ${nq}, ES ${es})`,
  );
  rest = rest.replace(
    / · entrada directa a ([\d.]+) \(sin retesteo\)$/,
    ' · direct entry at $1 (no retest)',
  );
  rest = rest.replace(
    / · retesteo de (.+?) ([\d.]+) con cierre de recuperación ([\d.]+)$/,
    (_m, name: string, ref: string, close: string) =>
      ` · retest of ${refNameEn(name)} ${ref} with recovery close ${close}`,
  );
  rest = rest.replace(
    / · retesteo de (.+?) ([\d.]+) con recuperación confirmada; referencia de entrada en el cierre del toque$/,
    (_m, name: string, ref: string) =>
      ` · retest of ${refNameEn(name)} ${ref} with confirmed recovery; entry reference at the touch close`,
  );
  rest = rest.replace(
    / · retesteo de (.+?) ([\d.]+) sin exigir cierre de recuperación \(rechazo dentro de tolerancia\)$/,
    (_m, name: string, ref: string) =>
      ` · retest of ${refNameEn(name)} ${ref} without requiring a recovery close (rejection within tolerance)`,
  );
  rest = rest.replace(
    / · retesteo de (.+?) ([\d.]+)$/,
    (_m, name: string, ref: string) => ` · retest of ${refNameEn(name)} ${ref}`,
  );
  return rest;
}

function translateStatsResetTail(tail: string): string {
  return tail
    .replace(/ · backtests eliminados: (\d+)/g, ' · backtests deleted: $1')
    .replace(
      / · la compactación de SQLite quedó pendiente; los datos ya se borraron/g,
      ' · SQLite compaction is pending; the data was already deleted',
    )
    .replace(/ · parada de emergencia desactivada/g, ' · emergency stop cleared');
}

function translateSessionDetail(detail: string): string {
  return detail
    .split('; ')
    .map((part) => en(part))
    .join('; ');
}

function translateFeedDetail(detail: string): string {
  const csv =
    /^(.+) · (\d+) velas 1m sincronizadas \(MNQ\/NQ\/ES\) · id (\S+) · serie (ajustada|raw)( · \d+ roll\(s\))?( · \d+ sesión\(es\) de roll excluida\(s\))? · (.+)$/.exec(
      detail,
    );
  if (!csv) return detail;
  const series = csv[4] === 'ajustada' ? 'adjusted' : 'raw';
  const rolls = csv[5] ?? '';
  const excluded = csv[6]
    ? csv[6].replace('sesión(es) de roll excluida(s)', 'roll session(s) excluded')
    : '';
  return `${csv[1]} · ${csv[2]} 1m candles synchronized (MNQ/NQ/ES) · id ${csv[3]} · series ${series}${rolls}${excluded} · ${en(csv[7])}`;
}

const PATTERNS: PatternRule[] = [
  {
    pattern: /^Configuración inválida \((.+)\)\. Se usaron los valores de fábrica\.(?: Se guardó una copia en (.+)\.)?$/,
    replace: (m) =>
      `Invalid configuration (${en(m[1])}). Factory values were used.${m[2] ? ` A copy was saved to ${m[2]}.` : ''}`,
  },
  {
    pattern: /^Calendario de noticias no disponible \((.+)\): filtro de noticias desactivado$/,
    replace: (m) => `News calendar not available (${m[1]}): news filter disabled`,
  },
  {
    pattern: /^No se pudo cargar la deduplicación de señales: (.+)$/,
    replace: (m) => `Could not load signal deduplication: ${m[1]}`,
  },
  {
    pattern: /^Evento de notificación no válido: (.+)\. Usa: (.+)\.$/,
    replace: (m) => `Invalid notification event: ${m[1]}. Use: ${m[2]}.`,
  },
  {
    pattern: /^Motor pausado: (.+)$/,
    replace: (m) => `Engine paused: ${en(m[1])}`,
  },
  {
    pattern: /^No se puede reanudar: (.+)$/,
    replace: (m) => `Cannot resume: ${en(m[1])}`,
  },
  {
    pattern: /^Error en el feed de datos: (.+)$/,
    replace: (m) => `Data feed error: ${m[1]}`,
  },
  {
    pattern: /^Error procesando vela: (.+)$/,
    replace: (m) => `Error processing candle: ${m[1]}`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) reanudada · contadores del día restaurados$/,
    replace: (m) => `Session ${m[1]} resumed · day counters restored`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) iniciada · OR (\d{2}:\d{2})–(\d{2}:\d{2}) ET$/,
    replace: (m) => `Session ${m[1]} started · OR ${m[2]}–${m[3]} ET`,
  },
  {
    pattern: /^Señal descartada: (.+)$/,
    replace: (m) => `Signal discarded: ${en(m[1])}`,
  },
  {
    pattern: /^Señal (\S+) (LARGA|CORTA) · (\d+) contratos @ ([\d.]+) · riesgo ([\d.]+) USD$/,
    replace: (m) =>
      `Signal ${m[1]} ${m[2] === 'LARGA' ? 'LONG' : 'SHORT'} · ${m[3]} contracts @ ${m[4]} · risk ${m[5]} USD`,
  },
  {
    pattern: /^Operación cerrada (long|short) (\d+) · P&L neto ([+-]?[\d.]+) USD \(([+-]?[\d.]+) R\) · (\S+)$/,
    replace: (m) =>
      `Trade closed ${m[1]} ${m[2]} · Net P&L ${m[3]} USD (${m[4]} R) · ${exitReasonLabel(m[5], 'en')}`,
  },
  {
    pattern: /^Límite de pérdida diaria alcanzado \(([+-]?[\d.]+) USD\): posiciones cerradas y motor pausado$/,
    replace: (m) =>
      `Daily loss limit reached (${m[1]} USD): positions closed and engine paused`,
  },
  {
    pattern: /^(.+)\. Cuenta de prop firm bloqueada\.$/,
    replace: (m) => `${en(m[1])}. Prop firm account locked.`,
  },
  {
    pattern: /^PARADA DE EMERGENCIA: (.+)\. Entradas bloqueadas\.$/,
    replace: (m) => `EMERGENCY STOP: ${en(m[1])}. Entries blocked.`,
  },
  {
    pattern: /^Proveedor de datos: (.+)$/,
    replace: (m) => `Data provider: ${en(m[1])}`,
  },
  {
    pattern: /^.+ · \d+ velas 1m sincronizadas \(MNQ\/NQ\/ES\) · id \S+ · serie (?:ajustada|raw).*$/,
    replace: (m) => translateFeedDetail(m[0]),
  },
  {
    pattern: /^Estadísticas reiniciadas · (\d+) operaciones eliminadas · equidad inicial ([\d.,]+) USD(.*)$/,
    replace: (m) =>
      `Stats reset · ${m[1]} trades deleted · initial equity ${m[2]} USD${translateStatsResetTail(m[3])}`,
  },
  {
    pattern: /^No se pudo rebobinar el feed: (.+)$/,
    replace: (m) => `Could not rewind the feed: ${m[1]}`,
  },
  {
    pattern: /^Orden de entrada enviada \((long|short), (\d+) contratos\)$/,
    replace: (m) => `Entry order sent (${m[1]}, ${m[2]} contracts)`,
  },
  {
    pattern: /^(\d+) órden\(es\) pendientes canceladas: (.+)$/,
    replace: (m) => `${m[1]} pending order(s) cancelled: ${en(m[2])}`,
  },
  {
    pattern: /^Entrada pendiente cancelada: (.+)$/,
    replace: (m) => `Pending entry cancelled: ${en(m[1])}`,
  },
  {
    pattern: /^Relleno parcial completado: \+(\d+) contratos @ ([\d.]+)$/,
    replace: (m) => `Partial fill completed: +${m[1]} contracts @ ${m[2]}`,
  },
  {
    pattern: /^Ejecución parcial (\d+)\/(\d+) contratos @ ([\d.]+)$/,
    replace: (m) => `Partial execution ${m[1]}/${m[2]} contracts @ ${m[3]}`,
  },
  {
    pattern: /^Entrada ejecutada (long|short) (\d+) @ ([\d.]+) · SL ([\d.]+) · TP ([\d.]+)$/,
    replace: (m) => `Entry filled ${m[1]} ${m[2]} @ ${m[3]} · SL ${m[4]} · TP ${m[5]}`,
  },
  {
    pattern: /^Vela ambigua (larga|corta) en (\d+): SL y TP tocados; se aplica SL primero( con gap al open)?$/,
    replace: (m) =>
      `Ambiguous candle ${sideEn(m[1])} at ${m[2]}: SL and TP touched; SL applied first${m[3] ? ' with gap at open' : ''}`,
  },
  {
    pattern: /^Posición cerrada por (.+?) @ ([\d.]+) · P&L ([+-]?[\d.]+) USD \(([+-]?[\d.]+) R\)$/,
    replace: (m) =>
      `Position closed by ${closeLabelEn(m[1])} @ ${m[2]} · P&L ${m[3]} USD (${m[4]} R)`,
  },
  {
    pattern: /^No se pudo restaurar la posición: (.+)$/,
    replace: (m) => `Could not restore the position: ${m[1]}`,
  },
  {
    pattern: /^Capital\/riesgo insuficiente: ([\d.]+) USD para ([\d.]+) USD por contrato$/,
    replace: (m) =>
      `Insufficient capital/risk: ${m[1]} USD for ${m[2]} USD per contract`,
  },
  {
    pattern: /^Pérdida máxima de prop firm alcanzada: balance ([\d.-]+) <= umbral ([\d.-]+)$/,
    replace: (m) => `Prop firm max loss reached: balance ${m[1]} <= threshold ${m[2]}`,
  },
  {
    pattern: /^Regla de consistencia: mejor día ([\d.-]+) USD alcanza el límite \(([\d.-]+) USD\)$/,
    replace: (m) =>
      `Consistency rule: best day ${m[1]} USD reaches the limit (${m[2]} USD)`,
  },
  {
    pattern: /^Cierre forzado de prop firm: sin entradas desde (\d{2}:\d{2}) ET$/,
    replace: (m) => `Prop firm forced close: no entries from ${m[1]} ET`,
  },
  {
    pattern: /^Relación stop\/ORB ([\d.]+) por debajo del mínimo \(([\d.]+)\)$/,
    replace: (m) => `Stop/ORB ratio ${m[1]} below the minimum (${m[2]})`,
  },
  {
    pattern: /^Parada de emergencia activa: (.+)$/,
    replace: (m) => `Emergency stop active: ${en(m[1])}`,
  },
  {
    pattern: /^Freno diario activo: (.+)$/,
    replace: (m) => `Daily brake active: ${en(m[1])}`,
  },
  {
    pattern: /^Cuenta de prop firm fallida: (.+)\. Reinicia estadísticas para empezar de nuevo\.$/,
    replace: (m) =>
      `Prop firm account failed: ${en(m[1])}. Reset stats to start over.`,
  },
  {
    pattern: /^Cuenta de prop firm fallida: (.+)$/,
    replace: (m) => `Prop firm account failed: ${en(m[1])}`,
  },
  {
    pattern: /^Máximo de operaciones diarias alcanzado \((\d+)\)$/,
    replace: (m) => `Maximum daily trades reached (${m[1]})`,
  },
  {
    pattern: /^Stop de (\d+) ticks excede el máximo \((\d+)\)$/,
    replace: (m) => `Stop of ${m[1]} ticks exceeds the maximum (${m[2]})`,
  },
  {
    pattern: /^Fuera de la ventana de operación \((\d{2}:\d{2})–(\d{2}:\d{2}) ET\)$/,
    replace: (m) => `Outside the trading window (${m[1]}–${m[2]} ET)`,
  },
  {
    pattern: /^Ventana de exclusión de entradas activa \((\d{2}:\d{2})–(\d{2}:\d{2}) ET\)$/,
    replace: (m) => `Entry exclusion window active (${m[1]}–${m[2]} ET)`,
  },
  {
    pattern: /^Límite de pérdida diaria alcanzado \(([+-]?[\d.]+) USD\)$/,
    replace: (m) => `Daily loss limit reached (${m[1]} USD)`,
  },
  {
    pattern: /^Objetivo de beneficio diario alcanzado \(([+-]?[\d.]+) USD\)$/,
    replace: (m) => `Daily profit target reached (${m[1]} USD)`,
  },
  {
    pattern: /^(\d+) pérdidas consecutivas: entradas bloqueadas$/,
    replace: (m) => `${m[1]} consecutive losses: entries blocked`,
  },
  {
    pattern: /^Cooldown activo \(([\d.]+) min restantes\)$/,
    replace: (m) => `Cooldown active (${m[1]} min remaining)`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) en curso$/,
    replace: (m) => `Session ${m[1]} in progress`,
  },
  {
    pattern: /^Formando rango \((\d+) velas\) · máx ([\d.]+) \/ mín ([\d.]+)$/,
    replace: (m) => `Forming range (${m[1]} candles) · high ${m[2]} / low ${m[3]}`,
  },
  {
    pattern: /^Rango demasiado amplio \(([\d.]+)% > ([\d.]+)%\)$/,
    replace: (m) => `Range too wide (${m[1]}% > ${m[2]}%)`,
  },
  {
    pattern: /^Rango demasiado estrecho \((\d+) ticks\)$/,
    replace: (m) => `Range too narrow (${m[1]} ticks)`,
  },
  {
    pattern: /^H ([\d.]+) · L ([\d.]+) · Mid ([\d.]+) · amplitud ([\d.]+) pts \(([\d.]+)%\)$/,
    replace: (m) =>
      `H ${m[1]} · L ${m[2]} · Mid ${m[3]} · width ${m[4]} pts (${m[5]}%)`,
  },
  {
    pattern: /^(Alcista|Bajista) · cierre ([\d.]+) ([<>]) ([\d.]+) \((\d+m)\)$/,
    replace: (m) => `${cap(biasEn(m[1]))} · close ${m[2]} ${m[3]} ${m[4]} (${m[5]})`,
  },
  {
    pattern: /^Divergencia (alcista|bajista) detectada · esperando recuperación del nivel$/,
    replace: (m) => `${cap(biasEn(m[1]))} divergence detected · waiting for level recovery`,
  },
  {
    pattern: /^Divergencia (alcista|bajista) caducada antes de recuperar$/,
    replace: (m) => `${cap(biasEn(m[1]))} divergence expired before recovering`,
  },
  {
    pattern: /^Sin divergencia (alcista|bajista) confirmada todavía$/,
    replace: (m) => `No ${biasEn(m[1])} divergence confirmed yet`,
  },
  {
    pattern: /^(.+) \(no obligatoria: etiqueta\)$/,
    replace: (m) => `${en(m[1])} (not required: label only)`,
  },
  {
    pattern: /^(Alcista|Bajista) · NQ ([\d.]+) vs ([\d.]+) · ES ([\d.]+) vs ([\d.]+)$/,
    replace: (m) =>
      `${cap(biasEn(m[1]))} · NQ ${m[2]} vs ${m[3]} · ES ${m[4]} vs ${m[5]}`,
  },
  {
    pattern: /^Esperando retesteo de (.+) ([\d.]+) \(tol (\d+) ticks\)$/,
    replace: (m) =>
      `Waiting for retest of ${refNameEn(m[1])} ${m[2]} (tol ${m[3]} ticks)`,
  },
  {
    pattern: /^Toque de (.+) ([\d.]+) a las (\d{2}:\d{2})$/,
    replace: (m) => `Touch of ${refNameEn(m[1])} ${m[2]} at ${m[3]}`,
  },
  {
    pattern: /^Esperando cierre de recuperación sobre ([\d.]+)$/,
    replace: (m) => `Waiting for recovery close above ${m[1]}`,
  },
  {
    pattern: /^Día bloqueado por noticia: (.+)$/,
    replace: (m) => `Day blocked by news: ${en(m[1])}`,
  },
  {
    pattern: /^Entrada en ventana de noticia: (.+)$/,
    replace: (m) => `Entry in news window: ${en(m[1])}`,
  },
  {
    pattern: /^evento critico: (.+)$/,
    replace: (m) => `critical event: ${m[1]}`,
  },
  {
    pattern: /^ventana 15\/30 min: (.+)$/,
    replace: (m) => `15/30 min window: ${m[1]}`,
  },
  {
    pattern: /^Stop de (\d+) ticks supera el máximo permitido \((\d+)\)$/,
    replace: (m) => `Stop of ${m[1]} ticks exceeds the allowed maximum (${m[2]})`,
  },
  {
    pattern: /^(Larga|Corta) @ ([\d.]+) · SL ([\d.]+) · TP ([\d.]+) · (\d+) ticks$/,
    replace: (m) =>
      `${m[1] === 'Larga' ? 'Long' : 'Short'} @ ${m[2]} · SL ${m[3]} · TP ${m[4]} · ${m[5]} ticks`,
  },
  {
    pattern: /^Posición abierta (\d+) contratos · P&L ([+-]?[\d.]+) USD$/,
    replace: (m) => `Open position ${m[1]} contracts · P&L ${m[2]} USD`,
  },
  {
    pattern: /^Sesión del (\d{4}-\d{2}-\d{2})$/,
    replace: (m) => `Session of ${m[1]}`,
  },
  {
    pattern: /^retesteo ([\d.]+)% del semiancho$/,
    replace: (m) => `retest ${m[1]}% of the half-width`,
  },
  {
    pattern: /^retroceso ([\d.]+)% del Opening Range$/,
    replace: (m) => `${m[1]}% pullback of the Opening Range`,
  },
  {
    pattern: /^Retesteo (.+)$/,
    replace: (m) => `Retest ${refNameEn(m[1])}`,
  },
  {
    pattern: /^Ruptura (alcista|bajista) confirmada$/,
    replace: (m) => `${cap(biasEn(m[1]))} breakout confirmed`,
  },
  {
    pattern: /^Divergencia SMT (alcista|bajista) \(NQ vs ES\)$/,
    replace: (m) => `${cap(biasEn(m[1]))} SMT divergence (NQ vs ES)`,
  },
  {
    pattern: /^Entrada (long|short)$/,
    replace: (m) => `Entry ${m[1]}`,
  },
  {
    pattern: /^Entrada (\S+)$/,
    replace: (m) => `Entry ${m[1]}`,
  },
  {
    pattern: /^Salida (TP|SL)$/,
    replace: (m) => `Exit ${m[1]}`,
  },
  {
    pattern: /^Ruptura (alcista|bajista) del (ORH|ORL) ([\d.]+) confirmada por cierre (\S+)(.*)$/,
    replace: (m) =>
      `Breakout ${biasEn(m[1])} of ${m[2]} ${m[3]} confirmed by ${m[4]} close${translateEntryReasonTail(m[5])}`,
  },
  {
    pattern: /^Parada de emergencia: (.+)$/,
    replace: (m) => `Emergency stop: ${en(m[1])}`,
  },
  {
    pattern: /^El adaptador (\S+) todavía no está conectado a una cuenta real\. Se requiere API key\/suscripción y permisos de datos de futuros CME; consulta docs\/PROVEEDORES\.md y no operes con dinero real hasta validarlo\.$/,
    replace: (m) =>
      `The ${m[1]} adapter is not connected to a real account yet. An API key/subscription and CME futures data permissions are required; see docs/PROVEEDORES.md and do not trade real money until validated.`,
  },
  {
    pattern: /^start_date inválida \((.+)\); usa YYYY-MM-DD$/,
    replace: (m) => `Invalid start_date (${m[1]}); use YYYY-MM-DD`,
  },
  {
    pattern: /^start_date (\d{4}-\d{2}-\d{2}) es posterior al último dato del CSV \((.+)\)$/,
    replace: (m) => `start_date ${m[1]} is later than the last CSV data (${m[2]})`,
  },
  {
    pattern: /^Solo se evaluaron (\d+) de (\d+) sesiones mínimas\. Los deltas no permiten comparar presets; amplía la ventana o cambia la fecha\.$/,
    replace: (m) =>
      `Only ${m[1]} of ${m[2]} minimum sessions were evaluated. Deltas cannot compare presets; widen the window or change the date.`,
  },
  {
    pattern: /^Ninguno de los (\d+) presets operó en (\d+) sesiones\. Los ceros no distinguen variantes; amplía la ventana o cambia la fecha\.$/,
    replace: (m) =>
      `None of the ${m[1]} presets traded in ${m[2]} sessions. Zeros do not distinguish variants; widen the window or change the date.`,
  },
  {
    pattern: /^(\d+) de (\d+) presets operan en (\d+) sesiones\. Los deltas comparan variantes sobre el mismo dataset\.$/,
    replace: (m) =>
      `${m[1]} of ${m[2]} presets traded in ${m[3]} sessions. Deltas compare variants on the same dataset.`,
  },
  {
    pattern: /^El repositorio no está en la rama (.+) \(rama actual: (.+)\)\.$/,
    replace: (m) => `The repository is not on branch ${m[1]} (current branch: ${en(m[2])}).`,
  },
  {
    pattern: /^El repositorio no está en la rama (.+)\.$/,
    replace: (m) => `The repository is not on branch ${m[1]}.`,
  },
  {
    pattern: /^No se pudo consultar GitHub: (.+)$/,
    replace: (m) => `Could not reach GitHub: ${en(m[1])}`,
  },
  {
    pattern: /^No se encontró la rama (.+)\.$/,
    replace: (m) => `Branch ${m[1]} was not found.`,
  },
  {
    pattern: /^No se pudo aplicar la actualización: (.+)$/,
    replace: (m) => `Could not apply the update: ${en(m[1])}`,
  },
  {
    pattern: /^git (.+) tardó demasiado$/,
    replace: (m) => `git ${m[1]} took too long`,
  },
  {
    pattern: /^El servidor respondió HTTP (\d+)\.$/,
    replace: (m) => `The server responded HTTP ${m[1]}.`,
  },
  {
    pattern: /^(.+) no está en UTF-8 válido\.$/,
    replace: (m) => `${m[1]} is not valid UTF-8.`,
  },
  {
    pattern: /^(.+) no es un JSON válido \(línea (\d+), columna (\d+)\)\.$/,
    replace: (m) => `${m[1]} is not valid JSON (line ${m[2]}, column ${m[3]}).`,
  },
  {
    pattern: /^(.+) debe ser un objeto JSON\.$/,
    replace: (m) => `${m[1]} must be a JSON object.`,
  },
  {
    pattern: /^(.+) es demasiado grande\.$/,
    replace: (m) => `${m[1]} is too large.`,
  },
  {
    pattern: /^El ZIP contiene un archivo no permitido: (.+)\.$/,
    replace: (m) => `The ZIP contains a disallowed file: ${m[1]}.`,
  },
  {
    pattern: /^El ZIP tiene (.+) repetido\.$/,
    replace: (m) => `The ZIP has ${m[1]} repeated.`,
  },
  {
    pattern: /^config\.json no es válido: (.+)$/,
    replace: (m) => `config.json is not valid: ${en(m[1])}`,
  },
  {
    pattern: /^notify\.json no es válido: (.+)$/,
    replace: (m) => `notify.json is not valid: ${en(m[1])}`,
  },
  {
    pattern: /^No existe el CSV: (.+)$/,
    replace: (m) => `CSV not found: ${m[1]}`,
  },
  {
    pattern: /^Informe de validación forward inválido: (.+)$/,
    replace: (m) => `Invalid forward validation report: ${en(m[1])}`,
  },
  {
    pattern: /^Backtest falló: (.+)$/,
    replace: (m) => `Backtest failed: ${en(m[1])}`,
  },
  {
    pattern: /^Comparación de presets falló: (.+)$/,
    replace: (m) => `Preset comparison failed: ${en(m[1])}`,
  },
  {
    pattern: /^Métricas desconocidas: (.+)$/,
    replace: (m) => `Unknown metrics: ${m[1]}`,
  },
  {
    pattern: /^Resultados no encontrados: (.+)$/,
    replace: (m) => `Results not found: ${m[1]}`,
  },
  {
    pattern: /^Se necesitan al menos (\d+) sesiones con operaciones cerradas para simular\. Hay (\d+)\.$/,
    replace: (m) =>
      `At least ${m[1]} sessions with closed trades are needed to simulate. There are ${m[2]}.`,
  },
  {
    pattern: /^Broker simulado conectado · (\d+) diferencia\(s\) corregida\(s\)$/,
    replace: (m) => `Simulated broker connected · ${m[1]} difference(s) fixed`,
  },
  {
    pattern: /^(\d+) órdenes canceladas$/,
    replace: (m) => `${m[1]} orders cancelled`,
  },
  {
    pattern: /^Posición cerrada a ([\d.]+)$/,
    replace: (m) => `Position closed at ${m[1]}`,
  },
  {
    pattern: /^Configuración inválida: (.+)$/,
    replace: (m) => `Invalid configuration: ${en(m[1])}`,
  },
  {
    pattern: /^Configuración no aplicada: (.+)$/,
    replace: (m) => `Configuration not applied: ${en(m[1])}`,
  },
  {
    pattern: /^Columnas duplicadas en la cabecera: (.+)$/,
    replace: (m) => `Duplicate columns in header: ${m[1]}`,
  },
  {
    pattern: /^Faltan columnas requeridas: (.+) \(formato: (.+)\)$/,
    replace: (m) => `Missing required columns: ${m[1]} (format: ${m[2]})`,
  },
  {
    pattern: /^El CSV no está en UTF-8 válido: (.+)$/,
    replace: (m) => `The CSV is not valid UTF-8: ${m[1]}`,
  },
  {
    pattern: /^CSV mal formado: (.+)$/,
    replace: (m) => `Malformed CSV: ${m[1]}`,
  },
  {
    pattern: /^No se pudo leer el CSV (.+): (.+)$/,
    replace: (m) => `Could not read CSV ${m[1]}: ${m[2]}`,
  },
  {
    pattern: /^Falta la serie (\S+) en el CSV$/,
    replace: (m) => `Missing series ${m[1]} in the CSV`,
  },
  {
    pattern: /^Timestamp duplicado para (\S+) en (.+)$/,
    replace: (m) => `Duplicate timestamp for ${m[1]} at ${m[2]}`,
  },
  {
    pattern: /^Timestamps desalineados entre series \((.+)\)$/,
    replace: (m) => `Misaligned timestamps between series (${m[1]})`,
  },
  {
    pattern: /^(\d+) huecos entre velas comunes \(máx (\d+) min\); incluyen cierres de sesión: revisa que no falten minutos dentro del horario operado\.$/,
    replace: (m) =>
      `${m[1]} gaps between common candles (max ${m[2]} min); they include session closes: check that no minutes are missing within trading hours.`,
  },
  {
    pattern: /^(\d+) huecos de 2–240 min que podrían ser velas ausentes$/,
    replace: (m) => `${m[1]} gaps of 2–240 min that could be missing candles`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}): sin contrato activo para (\S+) \(contratos vencidos: (.+)\)$/,
    replace: (m) =>
      `Session ${m[1]}: no active contract for ${m[2]} (expired contracts: ${m[3]})`,
  },
  {
    pattern: /^Roll no sincronizado el (\d{4}-\d{2}-\d{2}) \((.+)\)$/,
    replace: (m) =>
      `Unsynchronized roll on ${m[1]} (${m[2].replace(/sin sesión previa/g, 'no previous session')})`,
  },
  {
    pattern: /^No se pudo calcular el spread de roll (\S+) (\S+)→(\S+) el (\d{4}-\d{2}-\d{2})$/,
    replace: (m) => `Could not compute roll spread ${m[1]} ${m[2]}→${m[3]} on ${m[4]}`,
  },
  {
    pattern: /^series_mode inválido: (.+); usa raw o adjusted$/,
    replace: (m) => `Invalid series_mode: ${m[1]}; use raw or adjusted`,
  },
  {
    pattern: /^CSV inválido \((.+)\): (.+)$/,
    replace: (m) => `Invalid CSV (${m[1]}): ${en(m[2])}`,
  },
  {
    pattern: /^No se encontró el CSV (.+)\. Exporta velas de 1m con columnas (.+)\.$/,
    replace: (m) =>
      `CSV not found: ${m[1]}. Export 1m candles with columns ${m[2]}.`,
  },
  {
    pattern: /^CSV forward bloqueado: (.+)$/,
    replace: (m) => `Forward CSV blocked: ${m[1]}`,
  },
  {
    pattern: /^contract (.+) no corresponde al símbolo (.+)$/,
    replace: (m) => `contract ${m[1]} does not match symbol ${m[2]}`,
  },
  {
    pattern: /^contract (.+) inválido; usa raíz\+mes\+año \(ej\. MNQZ26\)$/,
    replace: (m) => `invalid contract ${m[1]}; use root+month+year (e.g. MNQZ26)`,
  },
  {
    pattern: /^contract (.+) inválido; mes F\.\.Z y año de dos dígitos$/,
    replace: (m) => `invalid contract ${m[1]}; month F..Z and two-digit year`,
  },
  {
    pattern: /^contract (.+) inválido; raíz no válida$/,
    replace: (m) => `invalid contract ${m[1]}; invalid root`,
  },
  {
    pattern: /^expiry inválido (.+); usa YYYY-MM-DD$/,
    replace: (m) => `invalid expiry ${m[1]}; use YYYY-MM-DD`,
  },
  {
    pattern: /^Mes de contrato inválido: (\d+)$/,
    replace: (m) => `Invalid contract month: ${m[1]}`,
  },
  {
    pattern: /^(.+) \(y (\d+) error\(es\) más; revisa el informe de validación\)$/,
    replace: (m) =>
      `${en(m[1])} (and ${m[2]} more error(s); check the validation report)`,
  },
  {
    pattern: /^(.+) \(y (\d+) más\)$/,
    replace: (m) => `${en(m[1])} (and ${m[2]} more)`,
  },
  {
    pattern: /^CSV bloqueado: contiene (\d+) sesión\(es\) desde (\d{4}-\d{2}-\d{2}), fuera de la ventana de desarrollo \(hasta (\d{4}-\d{2}-\d{2})\)\. El holdout sellado \((\d{4}-\d{2}-\d{2}) → (\d{4}-\d{2}-\d{2})\) se ejecuta una sola vez con el comando confirmatorio\.$/,
    replace: (m) =>
      `CSV blocked: it contains ${m[1]} session(s) from ${m[2]}, outside the development window (up to ${m[3]}). The sealed holdout (${m[4]} → ${m[5]}) runs once with the confirmatory command.`,
  },
  {
    pattern: /^(\d+) sesión\(es\) de roll detectada\(s\); se excluyen del replay y del backtest por defecto$/,
    replace: (m) =>
      `${m[1]} roll session(s) detected; they are excluded from replay and backtest by default`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) en día no hábil \(fin de semana o feriado\) con (\d+) velas$/,
    replace: (m) =>
      `Session ${m[1]} on a non-trading day (weekend or holiday) with ${m[2]} candles`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) completa ausente: día hábil sin velas en el CSV$/,
    replace: (m) => `Session ${m[1]} completely missing: trading day with no candles in the CSV`,
  },
  {
    pattern: /^Sesión (\d{4}-\d{2}-\d{2}) incompleta: (.+)$/,
    replace: (m) => `Session ${m[1]} incomplete: ${translateSessionDetail(m[2])}`,
  },
  {
    pattern: /^(\d+) velas faltantes \((.+)\)$/,
    replace: (m) => `${m[1]} missing candles (${m[2]})`,
  },
  {
    pattern: /^OR incompleto \((\d+)\/(\d+)\)$/,
    replace: (m) => `incomplete OR (${m[1]}/${m[2]})`,
  },
  {
    pattern: /^sin velas RTH en la ventana \(solo premarket o fuera de horario\)$/,
    replace: () => 'no RTH candles in the window (premarket only or outside hours)',
  },
  {
    pattern: /^cierre anticipado de CME programado a las (.+)$/,
    replace: (m) => `scheduled CME early close at ${m[1]}`,
  },
  {
    pattern: /^cierre anticipado no programado: última vela RTH (.+) antes de (.+)$/,
    replace: (m) => `unscheduled early close: last RTH candle ${m[1]} before ${m[2]}`,
  },
  {
    pattern: /^Variantes( · (\d+) sesiones)?$/,
    replace: (m) => `Variants${m[2] ? ` · ${m[2]} sessions` : ''}`,
  },
  {
    pattern: /^Presets · (\d+) sesiones$/,
    replace: (m) => `Presets · ${m[1]} sessions`,
  },
  {
    pattern: /^Línea (\d+): timestamp vacío$/,
    replace: (m) => `Line ${m[1]}: empty timestamp`,
  },
  {
    pattern: /^Línea (\d+): timestamp inválido (.+)$/,
    replace: (m) => `Line ${m[1]}: invalid timestamp ${m[2]}`,
  },
  {
    pattern: /^Línea (\d+): timestamp sin zona horaria \((.+)\); usa ISO-8601 con offset o epoch$/,
    replace: (m) =>
      `Line ${m[1]}: timestamp without timezone (${m[2]}); use ISO-8601 with offset or epoch`,
  },
  {
    pattern: /^Línea (\d+): timestamp no alineado al minuto \((.+)\)(; usa .*)?$/,
    replace: (m) => `Line ${m[1]}: timestamp not aligned to the minute (${m[2]})`,
  },
  {
    pattern: /^Línea (\d+): epoch demasiado pequeño; usa segundos \(no milisegundos ni YYYYMMDD\)$/,
    replace: (m) =>
      `Line ${m[1]}: epoch too small; use seconds (not milliseconds or YYYYMMDD)`,
  },
  {
    pattern: /^Línea (\d+): epoch fuera de rango; usa segundos, no milisegundos$/,
    replace: (m) => `Line ${m[1]}: epoch out of range; use seconds, not milliseconds`,
  },
  {
    pattern: /^Línea (\d+): (\w+) no numérico \((.+)\); usa un número$/,
    replace: (m) => `Line ${m[1]}: ${m[2]} not numeric (${m[3]}); use a number`,
  },
  {
    pattern: /^Línea (\d+): (\w+) no finito; usa un número real$/,
    replace: (m) => `Line ${m[1]}: ${m[2]} not finite; use a real number`,
  },
  {
    pattern: /^Línea (\d+): precios deben ser positivos \(mayores que 0\)$/,
    replace: (m) => `Line ${m[1]}: prices must be positive (greater than 0)`,
  },
  {
    pattern: /^Línea (\d+): volumen negativo \(no puede ser menor que 0\)$/,
    replace: (m) => `Line ${m[1]}: negative volume (cannot be less than 0)`,
  },
  {
    pattern: /^Línea (\d+): volumen 0 para (\S+) en (.+)$/,
    replace: (m) => `Line ${m[1]}: zero volume for ${m[2]} at ${m[3]}`,
  },
  {
    pattern: /^Línea (\d+): OHLC incoherente para (\S+) en (.+) \((.+)\)$/,
    replace: (m) => `Line ${m[1]}: inconsistent OHLC for ${m[2]} at ${m[3]} (${m[4]})`,
  },
  {
    pattern: /^Línea (\d+): timestamp duplicado para (\S+)( \(contrato (\S+)\))? en (.+)$/,
    replace: (m) =>
      `Line ${m[1]}: duplicate timestamp for ${m[2]}${m[4] ? ` (contract ${m[4]})` : ''} at ${m[5]}`,
  },
  {
    pattern: /^Línea (\d+): filas fuera de orden para (\S+)( \(contrato (\S+)\))?: (.+) es anterior a (.+) \(línea (\d+)\)$/,
    replace: (m) =>
      `Line ${m[1]}: rows out of order for ${m[2]}${m[4] ? ` (contract ${m[4]})` : ''}: ${m[5]} is earlier than ${m[6]} (line ${m[7]})`,
  },
  {
    pattern: /^Línea (\d+): contrato (\S+) vencido el (.+) para una vela del (.+)$/,
    replace: (m) =>
      `Line ${m[1]}: contract ${m[2]} expired on ${m[3]} for a candle on ${m[4]}`,
  },
  {
    pattern: /^Línea (\d+): el contrato (\S+) tiene dos vencimientos distintos \((.+)\)$/,
    replace: (m) =>
      `Line ${m[1]}: contract ${m[2]} has two different expiries (${m[3].replace(' y ', ' and ')})`,
  },
  {
    pattern: /^Línea (\d+): symbol vacío$/,
    replace: (m) => `Line ${m[1]}: empty symbol`,
  },
  {
    pattern: /^Línea (\d+): símbolo desconocido (.+); permitidos: (.+)$/,
    replace: (m) => `Line ${m[1]}: unknown symbol ${m[2]}; allowed: ${m[3]}`,
  },
  {
    pattern: /^Línea (\d+): contract vacío$/,
    replace: (m) => `Line ${m[1]}: empty contract`,
  },
  {
    pattern: /^Línea (\d+): expiry requiere la columna contract$/,
    replace: (m) => `Line ${m[1]}: expiry requires the contract column`,
  },
  {
    pattern: /^Línea (\d+): (.+)$/,
    replace: (m) => `Line ${m[1]}: ${en(m[2])}`,
  },
];

export function translateServerMessage(
  message: string | null | undefined,
  lang: Lang = 'es',
): string {
  if (typeof message !== 'string') return '';
  if (lang !== 'en' || !message) return message;
  const exact = EXACT_EN[message];
  if (exact !== undefined) return exact;
  const trimmed = message.trim();
  if (trimmed !== message) {
    const trimmedExact = EXACT_EN[trimmed];
    if (trimmedExact !== undefined) return trimmedExact;
  }
  for (const rule of PATTERNS) {
    const match = rule.pattern.exec(trimmed);
    if (match) return rule.replace(match);
  }
  return message;
}

export function translateServerMessages(
  messages: Array<string | null | undefined>,
  lang: Lang = 'es',
): string[] {
  return messages.map((message) => translateServerMessage(message, lang));
}
