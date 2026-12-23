import { describe, expect, it } from 'vitest';
import { translateServerMessage, translateServerMessages } from './serverMessages';

const en = (message: string) => translateServerMessage(message, 'en');

describe('translateServerMessage · exact messages', () => {
  it('translates engine, risk and config messages', () => {
    expect(en('Motor iniciado')).toBe('Engine started');
    expect(en('Motor reanudado')).toBe('Engine resumed');
    expect(en('Motor detenido')).toBe('Engine stopped');
    expect(en('Motor pausado')).toBe('Engine paused');
    expect(en('Motor en marcha')).toBe('Engine running');
    expect(en('El motor no está en marcha')).toBe('The engine is not running');
    expect(en('El motor no está pausado')).toBe('The engine is not paused');
    expect(en('Configuración actualizada')).toBe('Configuration updated');
    expect(en('Configuración guardada')).toBe('Configuration saved');
    expect(en('Posición abierta restaurada desde la base de datos')).toBe(
      'Open position restored from the database',
    );
    expect(en('Posición restaurada tras reinicio; el motor seguirá gestionando SL/TP.')).toBe(
      'Position restored after restart; the engine will keep managing SL/TP.',
    );
    expect(en('Operación duplicada ignorada: la señal ya estaba registrada')).toBe(
      'Duplicate trade ignored: the signal was already recorded',
    );
    expect(en('Parada de emergencia desactivada manualmente')).toBe(
      'Emergency stop cleared manually',
    );
    expect(en('Parada de emergencia activada')).toBe('Emergency stop triggered');
    expect(en('Emergencia desactivada')).toBe('Emergency stop cleared');
    expect(en('Broker desconectado')).toBe('Broker disconnected');
    expect(en('Broker simulado conectado')).toBe('Simulated broker connected');
    expect(en('Sin proveedor de datos')).toBe('No data provider');
    expect(en('Sin proveedor de datos disponible')).toBe('No data provider available');
    expect(en('Esperando datos de mercado')).toBe('Waiting for market data');
    expect(en('Fin de los datos disponibles; motor detenido')).toBe(
      'End of available data; engine stopped',
    );
    expect(en('Nueva sesión: freno diario desactivado; motor reanudado')).toBe(
      'New session: daily brake cleared; engine resumed',
    );
    expect(
      en('Límite de pérdida diaria alcanzado: el motor se reanuda en la próxima sesión'),
    ).toBe('Daily loss limit reached: the engine resumes on the next session');
    expect(
      en(
        'No hay una tarea de replay activa; el motor queda detenido. Usa Iniciar para arrancarlo de nuevo',
      ),
    ).toBe(
      'There is no active replay task; the engine is stopped. Use Start to launch it again',
    );
    expect(
      en(
        'Ejecución bloqueada: el feed es sintético y no representa el mercado real. Configura un CSV histórico validado o exporta YED_ALLOW_SIMULATED=1 solo para una demo explícita.',
      ),
    ).toBe(
      'Execution blocked: the feed is synthetic and does not represent the real market. Configure a validated historical CSV or export YED_ALLOW_SIMULATED=1 only for an explicit demo.',
    );
  });

  it('translates LIVE and configuration errors', () => {
    expect(en('LIVE bloqueado: configura un broker (Tradovate, IBKR o Rithmic).')).toBe(
      'LIVE locked: configure a broker (Tradovate, IBKR or Rithmic).',
    );
    expect(en("LIVE bloqueado: activa 'live_enabled' tras validar paper trading.")).toBe(
      "LIVE locked: enable 'live_enabled' after validating paper trading.",
    );
    expect(en("LIVE bloqueado: escribe 'HABILITAR LIVE' en la confirmación explícita.")).toBe(
      "LIVE locked: type 'HABILITAR LIVE' in the explicit confirmation.",
    );
    expect(
      en(
        'LIVE no disponible: el adaptador del broker aún no está conectado a una cuenta real. Se requieren credenciales, permisos de datos CME y validación previa en paper.',
      ),
    ).toBe(
      'LIVE not available: the broker adapter is not connected to a real account yet. Credentials, CME data permissions and prior paper validation are required.',
    );
    expect(
      en(
        'Hay una posición abierta. Los cambios de estrategia/riesgo/datos no se aplican a una operación en curso sin confirmación explícita.',
      ),
    ).toBe(
      'There is an open position. Strategy/risk/data changes are not applied to an ongoing trade without explicit confirmation.',
    );
    expect(en('Hay una posición abierta. Ciérrala antes de reiniciar las estadísticas.')).toBe(
      'There is an open position. Close it before resetting stats.',
    );
    expect(en('Hay una posición abierta. Ciérrala antes de actualizar.')).toBe(
      'There is an open position. Close it before updating.',
    );
    expect(en('Hay una posición abierta guardada. Ciérrala antes de actualizar.')).toBe(
      'There is a saved open position. Close it before updating.',
    );
    expect(en('Hay una entrada pendiente. Espera o cancélala antes de actualizar.')).toBe(
      'There is a pending entry. Wait for it or cancel it before updating.',
    );
    expect(en('El motor está activo. Detén el motor antes de actualizar.')).toBe(
      'The engine is running. Stop the engine before updating.',
    );
    expect(en('Formato de hora inválido, use HH:MM')).toBe('Invalid time format, use HH:MM');
    expect(en('Hora fuera de rango')).toBe('Time out of range');
    expect(en('El inicio del Opening Range debe ser anterior al fin')).toBe(
      'The Opening Range start must be before the end',
    );
    expect(en('La ventana de exclusión requiere hora de inicio y fin')).toBe(
      'The exclusion window requires a start and end time',
    );
    expect(en('El inicio de la exclusión debe ser anterior al fin')).toBe(
      'The exclusion start must be before the end',
    );
    expect(en('vol_reference_bars debe ser mayor que vol_lookback_bars')).toBe(
      'vol_reference_bars must be greater than vol_lookback_bars',
    );
  });

  it('translates phase labels, feed labels and data labels', () => {
    expect(en('Sesión iniciada')).toBe('Session started');
    expect(en('Opening Range completado')).toBe('Opening Range completed');
    expect(en('Ruptura detectada')).toBe('Breakout detected');
    expect(en('Divergencia SMT')).toBe('SMT divergence');
    expect(en('Retesteo')).toBe('Retest');
    expect(en('Confirmación de entrada')).toBe('Entry confirmation');
    expect(en('Gestión de operación')).toBe('Trade management');
    expect(en('REPLAY SIMULADO')).toBe('SIMULATED REPLAY');
    expect(en('CSV HISTÓRICO REAL')).toBe('REAL HISTORICAL CSV');
    expect(en('DATOS EN VIVO')).toBe('LIVE DATA');
    expect(en('SIN CONEXIÓN')).toBe('NO CONNECTION');
    expect(en('Sin proveedor')).toBe('No provider');
    expect(en('Replay simulado')).toBe('Simulated replay');
    expect(en('CSV histórico')).toBe('Historical CSV');
    expect(en('Datos en vivo')).toBe('Live data');
    expect(en('Sin conexión')).toBe('Not connected');
    expect(en('sin contrato declarado')).toBe('no declared contract');
    expect(en('ajustada')).toBe('adjusted');
    expect(en('raw')).toBe('raw');
  });

  it('translates API, backup, notify and update errors', () => {
    expect(en('Host no permitido')).toBe('Host not allowed');
    expect(en('Origen no permitido')).toBe('Origin not allowed');
    expect(en('Acción no válida')).toBe('Invalid action');
    expect(en('Operación no encontrada')).toBe('Trade not found');
    expect(en('date_from inválido')).toBe('Invalid date_from');
    expect(en('date_to inválido')).toBe('Invalid date_to');
    expect(en('date_from no puede ser posterior a date_to')).toBe(
      'date_from cannot be later than date_to',
    );
    expect(en('week_of debe ser una fecha YYYY-MM-DD')).toBe(
      'week_of must be a YYYY-MM-DD date',
    );
    expect(en('start_date debe ser YYYY-MM-DD')).toBe('start_date must be YYYY-MM-DD');
    expect(en('El informe de validación forward no está generado.')).toBe(
      'The forward validation report has not been generated.',
    );
    expect(en('No se pudo aplicar la actualización.')).toBe('Could not apply the update.');
    expect(
      en(
        'Solo se puede conectar el broker simulado. Los brokers reales están bloqueados (LIVE bloqueado).',
      ),
    ).toBe(
      'Only the simulated broker can be connected. Real brokers are locked (LIVE locked).',
    );
    expect(en('LIVE bloqueado: el broker simulado solo se conecta en modo paper.')).toBe(
      'LIVE locked: the simulated broker only connects in paper mode.',
    );
    expect(en('Ya hay un broker conectado. Desconéctalo primero.')).toBe(
      'A broker is already connected. Disconnect it first.',
    );
    expect(
      en(
        'Eliminar los backtests requiere confirmación explícita: envía confirm_delete_backtests=true.',
      ),
    ).toBe(
      'Deleting backtests requires explicit confirmation: send confirm_delete_backtests=true.',
    );
    expect(en('Corrida sin outbox de ledger')).toBe('Run without ledger outbox');
    expect(en('hypothesis_id no puede estar vacío ni contener saltos de línea')).toBe(
      'hypothesis_id cannot be empty or contain line breaks',
    );
    expect(en('hypothesis_id requiere una corrida individual (compare=false)')).toBe(
      'hypothesis_id requires a single run (compare=false)',
    );
    expect(en('La comparación requiere entre 2 y 4 resultados')).toBe(
      'Comparison requires between 2 and 4 results',
    );
    expect(en('baseline_id debe estar incluido en result_ids')).toBe(
      'baseline_id must be included in result_ids',
    );
    expect(en('Corrida de backtest no encontrada')).toBe('Backtest run not found');
    expect(en('Resultado de backtest no encontrado')).toBe('Backtest result not found');
    expect(en('Indica la ruta del CSV a validar')).toBe('Enter the CSV path to validate');
    expect(en('El archivo debe tener extensión .csv')).toBe(
      'The file must have a .csv extension',
    );
    expect(en('series_mode debe ser raw o adjusted')).toBe(
      'series_mode must be raw or adjusted',
    );
    expect(en('El archivo está vacío.')).toBe('The file is empty.');
    expect(en('El archivo es demasiado grande (máximo 2 MB).')).toBe(
      'The file is too large (maximum 2 MB).',
    );
    expect(en('El archivo no es un ZIP válido.')).toBe('The file is not a valid ZIP.');
    expect(en('El ZIP está vacío.')).toBe('The ZIP is empty.');
    expect(en('El ZIP contiene carpetas no permitidas.')).toBe(
      'The ZIP contains disallowed folders.',
    );
    expect(en('El ZIP contiene rutas no permitidas.')).toBe(
      'The ZIP contains disallowed paths.',
    );
    expect(en('El ZIP está protegido con contraseña y no se puede leer.')).toBe(
      'The ZIP is password-protected and cannot be read.',
    );
    expect(en('El contenido del ZIP es demasiado grande.')).toBe(
      'The ZIP content is too large.',
    );
    expect(en('El ZIP usa una compresión no soportada.')).toBe(
      'The ZIP uses an unsupported compression.',
    );
    expect(en('No se pudo leer el contenido del ZIP.')).toBe('Could not read the ZIP content.');
    expect(en('El ZIP no contiene config.json.')).toBe('The ZIP does not contain config.json.');
    expect(en('Copia restaurada. Reinicia la app para aplicar los cambios.')).toBe(
      'Backup restored. Restart the app to apply the changes.',
    );
    expect(en('Notificaciones guardadas.')).toBe('Notifications saved.');
    expect(en('Mensaje de prueba enviado. Revisa tu Telegram o ntfy.')).toBe(
      'Test message sent. Check your Telegram or ntfy.',
    );
    expect(en('No se pudo enviar el mensaje de prueba.')).toBe(
      'Could not send the test message.',
    );
    expect(en('Error desconocido.')).toBe('Unknown error.');
    expect(en('Proveedor no válido. Usa off, telegram o ntfy.')).toBe(
      'Invalid provider. Use off, telegram or ntfy.',
    );
    expect(
      en('Evento de notificación no válido: foo. Usa: entry, exit, stop, emergency, daily_loss, error.'),
    ).toBe(
      'Invalid notification event: foo. Use: entry, exit, stop, emergency, daily_loss, error.',
    );
    expect(en('Falta el token del bot de Telegram.')).toBe('Missing Telegram bot token.');
    expect(en('Falta el chat ID de Telegram.')).toBe('Missing Telegram chat ID.');
    expect(en('Falta la URL de ntfy.')).toBe('Missing ntfy URL.');
    expect(en('La URL de ntfy debe empezar por http:// o https://.')).toBe(
      'The ntfy URL must start with http:// or https://.',
    );
    expect(en('El mensaje está vacío.')).toBe('The message is empty.');
    expect(en('Las notificaciones están apagadas o incompletas.')).toBe(
      'Notifications are off or incomplete.',
    );
    expect(en('No se pudo conectar con el servidor. Revisa la URL y tu conexión.')).toBe(
      'Could not connect to the server. Check the URL and your connection.',
    );
    expect(en('No se pudo enviar el mensaje.')).toBe('Could not send the message.');
    expect(en('Telegram rechazó el token o el chat. Revisa los datos.')).toBe(
      'Telegram rejected the token or chat. Check the details.',
    );
    expect(en('Telegram rechazó el mensaje. Revisa el chat ID.')).toBe(
      'Telegram rejected the message. Check the chat ID.',
    );
    expect(en('ntfy rechazó el token. Revisa el token del tema.')).toBe(
      'ntfy rejected the token. Check the topic token.',
    );
    expect(en('No se pudo consultar GitHub. Revisa la conexión e inténtalo de nuevo.')).toBe(
      'Could not reach GitHub. Check your connection and try again.',
    );
    expect(
      en('Hay cambios locales sin guardar en el código. Guárdalos o descártalos antes de actualizar.'),
    ).toBe(
      'There are uncommitted local changes in the code. Save or discard them before updating.',
    );
    expect(en('Hay commits locales que no están en GitHub. Súbelos antes de actualizar.')).toBe(
      'There are local commits not on GitHub. Push them before updating.',
    );
    expect(en('Esta copia no es un repositorio git.')).toBe('This copy is not a git repository.');
    expect(en('No se pudo leer el commit actual.')).toBe('Could not read the current commit.');
    expect(en('No se pudo leer la rama actual.')).toBe('Could not read the current branch.');
    expect(en('Ya hay una actualización en curso.')).toBe('An update is already in progress.');
    expect(en('Ya tienes la última versión.')).toBe('You already have the latest version.');
    expect(en('Actualización aplicada. Reinicia la app para usar la nueva versión.')).toBe(
      'Update applied. Restart the app to use the new version.',
    );
    expect(en('git no está instalado o no está en el PATH')).toBe(
      'git is not installed or not in PATH',
    );
    expect(en('git pull falló')).toBe('git pull failed');
    expect(en('error de red')).toBe('network error');
    expect(en('desconocida')).toBe('unknown');
  });

  it('translates preset labels, descriptions and notes', () => {
    expect(en('Base actual (sin cambios)')).toBe('Current baseline (no changes)');
    expect(en('Entrada directa en ruptura')).toBe('Direct entry at breakout');
    expect(en('Retesteo del nivel ORH/ORL')).toBe('Retest of ORH/ORL level');
    expect(en('Retroceso 30% del OR')).toBe('30% OR pullback');
    expect(en('Retroceso 38.2% del OR')).toBe('38.2% OR pullback');
    expect(en('SMT ventana 90 min')).toBe('SMT 90 min window');
    expect(en('SMT ventana 120 min')).toBe('SMT 120 min window');
    expect(en('SMT tolerancia 12 ticks')).toBe('SMT 12 tick tolerance');
    expect(en('SMT tolerancia 16 ticks')).toBe('SMT 16 tick tolerance');
    expect(en('Tolerancia retesteo 24 ticks')).toBe('24 tick retest tolerance');
    expect(en('Tolerancia retesteo 40 ticks')).toBe('40 tick retest tolerance');
    expect(en('Validez setup 180 min')).toBe('Setup validity 180 min');
    expect(en('Validez setup 240 min')).toBe('Setup validity 240 min');
    expect(en('Swing estructural 5 velas')).toBe('5-candle structural swing');
    expect(en('Swing estructural 6 velas')).toBe('6-candle structural swing');
    expect(en('Buffer SL 8 ticks')).toBe('SL buffer 8 ticks');
    expect(en('Buffer SL 12 ticks')).toBe('SL buffer 12 ticks');
    expect(en('Sin cierre de recuperación')).toBe('No recovery close');
    expect(en('Tope SL 600 ticks (control)')).toBe('SL cap 600 ticks (control)');
    expect(en('Objetivo 2.0R')).toBe('2.0R target');
    expect(en('Objetivo 2.5R')).toBe('2.5R target');
    expect(en('Nivel OR + tope SL 600')).toBe('OR level + SL cap 600');
    expect(en('Entrada directa + tope SL 600')).toBe('Direct entry + SL cap 600');
    expect(en('Stop profundo + tope SL 600')).toBe('Deep stop + SL cap 600');
    expect(en('Combinado solicitado (frecuencia + SL)')).toBe(
      'Requested combo (frequency + SL)',
    );
    expect(en('Configuración activa; referencia para todos los deltas.')).toBe(
      'Active configuration; reference for all deltas.',
    );
    expect(en('Entra al confirmar la ruptura, sin esperar retroceso.')).toBe(
      'Enters when the breakout is confirmed, without waiting for a pullback.',
    );
    expect(en('Espera el retesteo del nivel roto, no del 50% del rango.')).toBe(
      'Waits for a retest of the broken level, not the 50% of the range.',
    );
    expect(en('Retroceso superficial: ORH/ORL menos 30% del ancho del rango.')).toBe(
      'Shallow pullback: ORH/ORL minus 30% of the range width.',
    );
    expect(en('Retroceso superficial: ORH/ORL menos 38.2% del ancho del rango.')).toBe(
      'Shallow pullback: ORH/ORL minus 38.2% of the range width.',
    );
    expect(en('Permite comparar pivotes separados hasta 90 minutos.')).toBe(
      'Allows comparing pivots up to 90 minutes apart.',
    );
    expect(en('Permite comparar pivotes separados hasta 120 minutos.')).toBe(
      'Allows comparing pivots up to 120 minutes apart.',
    );
    expect(en('Absorbe 12 ticks de ruido en el extremo equivalente del ES.')).toBe(
      'Absorbs 12 ticks of noise at the equivalent ES extreme.',
    );
    expect(en('Absorbe 16 ticks de ruido en el extremo equivalente del ES.')).toBe(
      'Absorbs 16 ticks of noise at the equivalent ES extreme.',
    );
    expect(
      en(
        'Acepta el toque de la referencia hasta 24 ticks; más tolerancia produce más retesteos válidos, también más entradas tardías.',
      ),
    ).toBe(
      'Accepts the reference touch up to 24 ticks; more tolerance produces more valid retests, also more late entries.',
    );
    expect(
      en(
        'Acepta el toque de la referencia hasta 40 ticks; es el extremo más permisivo de esta comparación.',
      ),
    ).toBe(
      'Accepts the reference touch up to 40 ticks; it is the most permissive end of this comparison.',
    );
    expect(en('Da tres horas para completar SMT y retesteo.')).toBe(
      'Gives three hours to complete SMT and retest.',
    );
    expect(en('Da cuatro horas para completar SMT y retesteo.')).toBe(
      'Gives four hours to complete SMT and retest.',
    );
    expect(en('Confirma el swing 15m con 5 velas para el SL.')).toBe(
      'Confirms the 15m swing with 5 candles for the SL.',
    );
    expect(en('Confirma el swing 15m con 6 velas para el SL.')).toBe(
      'Confirms the 15m swing with 6 candles for the SL.',
    );
    expect(en('Separa el SL de la estructura con 8 ticks.')).toBe(
      'Separates the SL from the structure by 8 ticks.',
    );
    expect(en('Separa el SL de la estructura con 12 ticks.')).toBe(
      'Separates the SL from the structure by 12 ticks.',
    );
    expect(
      en('Acepta el rechazo dentro de la tolerancia sin esperar vela de recuperación.'),
    ).toBe('Accepts the rejection within tolerance without waiting for a recovery candle.');
    expect(
      en(
        'Levanta solo max_sl_ticks a 600 y no cambia risk_per_trade_pct. Con el perfil por defecto (25k/1%), los stops de 501–600 ticks quedan en qty=0.',
      ),
    ).toBe(
      'Raises only max_sl_ticks to 600 and does not change risk_per_trade_pct. With the default profile (25k/1%), stops of 501–600 ticks end up at qty=0.',
    );
    expect(en('TP a dos veces la distancia del SL.')).toBe('TP at twice the SL distance.');
    expect(en('TP a 2.5 veces la distancia del SL.')).toBe('TP at 2.5 times the SL distance.');
    expect(
      en(
        'Espera el retesteo de ORH/ORL y levanta solo max_sl_ticks a 600; conserva risk_per_trade_pct para separar el cap del presupuesto.',
      ),
    ).toBe(
      'Waits for the ORH/ORL retest and raises only max_sl_ticks to 600; keeps risk_per_trade_pct to separate the cap from the budget.',
    );
    expect(
      en(
        'Entrada directa sin retesteo con el tope de 600 ticks; separa el efecto de la entrada del de la financiación del stop.',
      ),
    ).toBe(
      'Direct entry without retest with the 600-tick cap; separates the entry effect from the stop financing.',
    );
    expect(
      en(
        'Swing 6 y buffer 12 con el tope de 600 ticks; mide si el stop profundo es financiable sin cambiar el presupuesto de riesgo.',
      ),
    ).toBe(
      'Swing 6 and buffer 12 with the 600-tick cap; measures whether the deep stop is affordable without changing the risk budget.',
    );
    expect(
      en(
        'Retroceso 38.2%, SMT 120 min/16 ticks, validez 240, swing 6, buffer 12, sin recuperación y 2.5R. Solo como candidato exploratorio.',
      ),
    ).toBe(
      '38.2% pullback, SMT 120 min/16 ticks, validity 240, swing 6, buffer 12, no recovery and 2.5R. Exploratory candidate only.',
    );
    expect(
      en(
        'Los presets se aplican solo a la simulación, nunca al motor en vivo; no ejecutan el holdout ni modifican la configuración activa.',
      ),
    ).toBe(
      'Presets apply only to the simulation, never to the live engine; they do not run the holdout or change the active configuration.',
    );
    expect(
      en(
        'Comparación exploratoria sobre el mismo dataset. Los presets no se aplican a la configuración activa ni al holdout.',
      ),
    ).toBe(
      'Exploratory comparison on the same dataset. Presets are not applied to the active configuration or the holdout.',
    );
  });

  it('translates stats labels', () => {
    expect(en('Larga')).toBe('Long');
    expect(en('Corta')).toBe('Short');
    expect(en('Lun')).toBe('Mon');
    expect(en('Mar')).toBe('Tue');
    expect(en('Mié')).toBe('Wed');
    expect(en('Jue')).toBe('Thu');
    expect(en('Vie')).toBe('Fri');
    expect(en('Sáb')).toBe('Sat');
    expect(en('Dom')).toBe('Sun');
  });
});

describe('translateServerMessage · dynamic patterns', () => {
  it('translates engine events with numbers and nested reasons', () => {
    expect(
      en(
        'Configuración inválida (Formato de hora inválido, use HH:MM). Se usaron los valores de fábrica. Se guardó una copia en C:/x/config.json.broken.',
      ),
    ).toBe(
      'Invalid configuration (Invalid time format, use HH:MM). Factory values were used. A copy was saved to C:/x/config.json.broken.',
    );
    expect(en('Configuración inválida: Formato de hora inválido, use HH:MM')).toBe(
      'Invalid configuration: Invalid time format, use HH:MM',
    );
    expect(en('Configuración no aplicada: Formato de hora inválido, use HH:MM')).toBe(
      'Configuration not applied: Invalid time format, use HH:MM',
    );
    expect(
      en('Calendario de noticias no disponible (/tmp/news.json): filtro de noticias desactivado'),
    ).toBe('News calendar not available (/tmp/news.json): news filter disabled');
    expect(en('No se pudo cargar la deduplicación de señales: boom')).toBe(
      'Could not load signal deduplication: boom',
    );
    expect(en('Motor pausado: Pausa manual desde la interfaz')).toBe(
      'Engine paused: Manual pause from the dashboard',
    );
    expect(
      en(
        'No se puede reanudar: No hay una tarea de replay activa; el motor queda detenido. Usa Iniciar para arrancarlo de nuevo',
      ),
    ).toBe(
      'Cannot resume: There is no active replay task; the engine is stopped. Use Start to launch it again',
    );
    expect(en('Error en el feed de datos: boom')).toBe('Data feed error: boom');
    expect(en('Error procesando vela: boom')).toBe('Error processing candle: boom');
    expect(en('Sesión 2026-01-02 reanudada · contadores del día restaurados')).toBe(
      'Session 2026-01-02 resumed · day counters restored',
    );
    expect(en('Sesión 2026-01-02 iniciada · OR 09:30–10:00 ET')).toBe(
      'Session 2026-01-02 started · OR 09:30–10:00 ET',
    );
    expect(en('Señal descartada: Ya existe una orden de entrada pendiente')).toBe(
      'Signal discarded: An entry order is already pending',
    );
    expect(en('Señal ORB+SMT LARGA · 2 contratos @ 21500.00 · riesgo 200.00 USD')).toBe(
      'Signal ORB+SMT LONG · 2 contracts @ 21500.00 · risk 200.00 USD',
    );
    expect(
      en('Operación cerrada long 2 · P&L neto +150.00 USD (+1.50 R) · take_profit'),
    ).toBe('Trade closed long 2 · Net P&L +150.00 USD (+1.50 R) · Take Profit');
    expect(
      en('Operación cerrada short 1 · P&L neto -40.00 USD (-0.40 R) · broker_flatten'),
    ).toBe('Trade closed short 1 · Net P&L -40.00 USD (-0.40 R) · Broker close');
    expect(
      en('Límite de pérdida diaria alcanzado (-500.00 USD): posiciones cerradas y motor pausado'),
    ).toBe('Daily loss limit reached (-500.00 USD): positions closed and engine paused');
    expect(
      en(
        'Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00. Cuenta de prop firm bloqueada.',
      ),
    ).toBe(
      'Prop firm max loss reached: balance 24000.00 <= threshold 24500.00. Prop firm account locked.',
    );
    expect(
      en('Regla de consistencia: mejor día 500.00 USD alcanza el límite (400.00 USD). Cuenta de prop firm bloqueada.'),
    ).toBe(
      'Consistency rule: best day 500.00 USD reaches the limit (400.00 USD). Prop firm account locked.',
    );
    expect(en('PARADA DE EMERGENCIA: Intervención manual del operador. Entradas bloqueadas.')).toBe(
      'EMERGENCY STOP: Manual operator intervention. Entries blocked.',
    );
    expect(en('Proveedor de datos: CSV HISTÓRICO REAL')).toBe(
      'Data provider: REAL HISTORICAL CSV',
    );
    expect(
      en(
        'Estadísticas reiniciadas · 5 operaciones eliminadas · equidad inicial 10.000 USD · backtests eliminados: 2 · la compactación de SQLite quedó pendiente; los datos ya se borraron · parada de emergencia desactivada',
      ),
    ).toBe(
      'Stats reset · 5 trades deleted · initial equity 10.000 USD · backtests deleted: 2 · SQLite compaction is pending; the data was already deleted · emergency stop cleared',
    );
    expect(en('No se pudo rebobinar el feed: boom')).toBe('Could not rewind the feed: boom');
    expect(
      en(
        'Cuenta de prop firm fallida: Pérdida máxima de prop firm alcanzada: balance 24000.00 <= umbral 24500.00. Reinicia estadísticas para empezar de nuevo.',
      ),
    ).toBe(
      'Prop firm account failed: Prop firm max loss reached: balance 24000.00 <= threshold 24500.00. Reset stats to start over.',
    );
  });

  it('translates execution and order events', () => {
    expect(en('Orden de entrada enviada (long, 2 contratos)')).toBe(
      'Entry order sent (long, 2 contracts)',
    );
    expect(en('2 órden(es) pendientes canceladas: Cierre de sesión')).toBe(
      '2 pending order(s) cancelled: Session close',
    );
    expect(en('1 órden(es) pendientes canceladas: Parada de emergencia: Intervención manual')).toBe(
      '1 pending order(s) cancelled: Emergency stop: Manual intervention',
    );
    expect(en('Entrada pendiente cancelada: entrada en ventana de noticia')).toBe(
      'Pending entry cancelled: entry in news window',
    );
    expect(en('Entrada pendiente cancelada: size_at_fill_zero: qty 0 al fill')).toBe(
      'Pending entry cancelled: size_at_fill_zero: qty 0 at fill',
    );
    expect(en('Relleno parcial completado: +1 contratos @ 21500.00')).toBe(
      'Partial fill completed: +1 contracts @ 21500.00',
    );
    expect(en('Ejecución parcial 1/2 contratos @ 21500.00')).toBe(
      'Partial execution 1/2 contracts @ 21500.00',
    );
    expect(en('Entrada ejecutada long 2 @ 21500.00 · SL 21490.00 · TP 21520.00')).toBe(
      'Entry filled long 2 @ 21500.00 · SL 21490.00 · TP 21520.00',
    );
    expect(
      en('Vela ambigua larga en 1735800000: SL y TP tocados; se aplica SL primero con gap al open'),
    ).toBe(
      'Ambiguous candle long at 1735800000: SL and TP touched; SL applied first with gap at open',
    );
    expect(en('Vela ambigua corta en 1735800000: SL y TP tocados; se aplica SL primero')).toBe(
      'Ambiguous candle short at 1735800000: SL and TP touched; SL applied first',
    );
    expect(
      en('Posición cerrada por cierre manual @ 21510.00 · P&L +20.00 USD (+0.20 R)'),
    ).toBe('Position closed by manual close @ 21510.00 · P&L +20.00 USD (+0.20 R)');
    expect(
      en('Posición cerrada por Stop Loss @ 21490.00 · P&L -20.00 USD (-0.20 R)'),
    ).toBe('Position closed by Stop Loss @ 21490.00 · P&L -20.00 USD (-0.20 R)');
    expect(
      en('Posición cerrada por parada de emergencia @ 21490.00 · P&L -20.00 USD (-0.20 R)'),
    ).toBe('Position closed by emergency stop @ 21490.00 · P&L -20.00 USD (-0.20 R)');
    expect(en('No se pudo restaurar la posición: boom')).toBe(
      'Could not restore the position: boom',
    );
  });

  it('translates risk decisions and phase details', () => {
    expect(en('Capital/riesgo insuficiente: 100.00 USD para 250.00 USD por contrato')).toBe(
      'Insufficient capital/risk: 100.00 USD for 250.00 USD per contract',
    );
    expect(en('Regla de consistencia: mejor día 500.00 USD alcanza el límite (400.00 USD)')).toBe(
      'Consistency rule: best day 500.00 USD reaches the limit (400.00 USD)',
    );
    expect(en('Cierre forzado de prop firm: sin entradas desde 15:30 ET')).toBe(
      'Prop firm forced close: no entries from 15:30 ET',
    );
    expect(en('Relación stop/ORB 0.050 por debajo del mínimo (0.10)')).toBe(
      'Stop/ORB ratio 0.050 below the minimum (0.10)',
    );
    expect(en('Stop de 120 ticks excede el máximo (100)')).toBe(
      'Stop of 120 ticks exceeds the maximum (100)',
    );
    expect(en('Stop de 120 ticks supera el máximo permitido (100)')).toBe(
      'Stop of 120 ticks exceeds the allowed maximum (100)',
    );
    expect(en('Fuera de la ventana de operación (09:30–15:55 ET)')).toBe(
      'Outside the trading window (09:30–15:55 ET)',
    );
    expect(en('Ventana de exclusión de entradas activa (11:00–13:00 ET)')).toBe(
      'Entry exclusion window active (11:00–13:00 ET)',
    );
    expect(en('Límite de pérdida diaria alcanzado (-500.00 USD)')).toBe(
      'Daily loss limit reached (-500.00 USD)',
    );
    expect(en('Objetivo de beneficio diario alcanzado (300.00 USD)')).toBe(
      'Daily profit target reached (300.00 USD)',
    );
    expect(en('3 pérdidas consecutivas: entradas bloqueadas')).toBe(
      '3 consecutive losses: entries blocked',
    );
    expect(en('Cooldown activo (12.5 min restantes)')).toBe(
      'Cooldown active (12.5 min remaining)',
    );
    expect(en('Sesión 2026-01-02 en curso')).toBe('Session 2026-01-02 in progress');
    expect(en('Formando rango (5 velas) · máx 21500.00 / mín 21400.00')).toBe(
      'Forming range (5 candles) · high 21500.00 / low 21400.00',
    );
    expect(en('Rango demasiado amplio (1.25% > 1.00%)')).toBe(
      'Range too wide (1.25% > 1.00%)',
    );
    expect(en('Rango demasiado estrecho (40 ticks)')).toBe('Range too narrow (40 ticks)');
    expect(en('H 21500.00 · L 21400.00 · Mid 21450.00 · amplitud 100.00 pts (0.46%)')).toBe(
      'H 21500.00 · L 21400.00 · Mid 21450.00 · width 100.00 pts (0.46%)',
    );
    expect(en('Alcista · cierre 21500.00 > 21490.00 (15m)')).toBe(
      'Bullish · close 21500.00 > 21490.00 (15m)',
    );
    expect(en('Bajista · cierre 21400.00 < 21410.00 (5m)')).toBe(
      'Bearish · close 21400.00 < 21410.00 (5m)',
    );
    expect(en('Divergencia bajista detectada · esperando recuperación del nivel')).toBe(
      'Bearish divergence detected · waiting for level recovery',
    );
    expect(en('Divergencia alcista caducada antes de recuperar')).toBe(
      'Bullish divergence expired before recovering',
    );
    expect(en('Sin divergencia alcista confirmada todavía')).toBe(
      'No bullish divergence confirmed yet',
    );
    expect(en('Sin divergencia alcista confirmada todavía (no obligatoria: etiqueta)')).toBe(
      'No bullish divergence confirmed yet (not required: label only)',
    );
    expect(en('Alcista · NQ 21500.00 vs 21490.00 · ES 5120.00 vs 5115.00')).toBe(
      'Bullish · NQ 21500.00 vs 21490.00 · ES 5120.00 vs 5115.00',
    );
    expect(en('Esperando retesteo de 50% del Opening Range 21450.00 (tol 24 ticks)')).toBe(
      'Waiting for retest of 50% of the Opening Range 21450.00 (tol 24 ticks)',
    );
    expect(en('Toque de retesteo 50% del semiancho 21450.00 a las 10:15')).toBe(
      'Touch of retest 50% of the half-width 21450.00 at 10:15',
    );
    expect(en('Esperando cierre de recuperación sobre 21450.00')).toBe(
      'Waiting for recovery close above 21450.00',
    );
    expect(en('Día bloqueado por noticia: evento critico: 08:30 ET CPI [high]')).toBe(
      'Day blocked by news: critical event: 08:30 ET CPI [high]',
    );
    expect(en('Entrada en ventana de noticia: ventana 15/30 min: 08:30-08:45')).toBe(
      'Entry in news window: 15/30 min window: 08:30-08:45',
    );
    expect(en('Larga @ 21500.00 · SL 21490.00 · TP 21520.00 · 100 ticks')).toBe(
      'Long @ 21500.00 · SL 21490.00 · TP 21520.00 · 100 ticks',
    );
    expect(en('Posición abierta 2 contratos · P&L +50.00 USD')).toBe(
      'Open position 2 contracts · P&L +50.00 USD',
    );
    expect(en('Sesión del 2026-01-02')).toBe('Session of 2026-01-02');
  });

  it('translates entry reasons with SMT and retest variants', () => {
    expect(
      en(
        'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · SMT bajista (NQ 21490.00, ES 5120.00) · retesteo de 50% del Opening Range 21450.00 con cierre de recuperación 21455.00',
      ),
    ).toBe(
      'Breakout bullish of ORH 21500.00 confirmed by 15m close · SMT bearish (NQ 21490.00, ES 5120.00) · retest of 50% of the Opening Range 21450.00 with recovery close 21455.00',
    );
    expect(
      en(
        'Ruptura bajista del ORL 21400.00 confirmada por cierre 5m · entrada directa a 21400.00 (sin retesteo)',
      ),
    ).toBe(
      'Breakout bearish of ORL 21400.00 confirmed by 5m close · direct entry at 21400.00 (no retest)',
    );
    expect(
      en(
        'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · retesteo de retesteo 50% del semiancho 21450.00 sin exigir cierre de recuperación (rechazo dentro de tolerancia)',
      ),
    ).toBe(
      'Breakout bullish of ORH 21500.00 confirmed by 15m close · retest of retest 50% of the half-width 21450.00 without requiring a recovery close (rejection within tolerance)',
    );
    expect(
      en(
        'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · retesteo de retroceso 38.2% del Opening Range 21450.00 con recuperación confirmada; referencia de entrada en el cierre del toque',
      ),
    ).toBe(
      'Breakout bullish of ORH 21500.00 confirmed by 15m close · retest of 38.2% pullback of the Opening Range 21450.00 with confirmed recovery; entry reference at the touch close',
    );
    expect(
      en(
        'Ruptura alcista del ORH 21500.00 confirmada por cierre 15m · retesteo de nivel de ruptura 21500.00',
      ),
    ).toBe(
      'Breakout bullish of ORH 21500.00 confirmed by 15m close · retest of breakout level 21500.00',
    );
  });

  it('translates CSV validation messages and line errors', () => {
    expect(en('Línea 5: timestamp vacío')).toBe('Line 5: empty timestamp');
    expect(en("Línea 5: timestamp inválido 'abc'")).toBe("Line 5: invalid timestamp 'abc'");
    expect(
      en("Línea 5: timestamp sin zona horaria ('2026-01-02T09:30:00'); usa ISO-8601 con offset o epoch"),
    ).toBe(
      "Line 5: timestamp without timezone ('2026-01-02T09:30:00'); use ISO-8601 with offset or epoch",
    );
    expect(
      en('Línea 5: timestamp no alineado al minuto (2026-01-02T09:30:15); usa segundos :00'),
    ).toBe('Line 5: timestamp not aligned to the minute (2026-01-02T09:30:15)');
    expect(
      en('Línea 5: epoch demasiado pequeño; usa segundos (no milisegundos ni YYYYMMDD)'),
    ).toBe('Line 5: epoch too small; use seconds (not milliseconds or YYYYMMDD)');
    expect(en('Línea 5: epoch fuera de rango; usa segundos, no milisegundos')).toBe(
      'Line 5: epoch out of range; use seconds, not milliseconds',
    );
    expect(en("Línea 5: open no numérico ('x'); usa un número")).toBe(
      "Line 5: open not numeric ('x'); use a number",
    );
    expect(en('Línea 5: close no finito; usa un número real')).toBe(
      'Line 5: close not finite; use a real number',
    );
    expect(en('Línea 5: precios deben ser positivos (mayores que 0)')).toBe(
      'Line 5: prices must be positive (greater than 0)',
    );
    expect(en('Línea 5: volumen negativo (no puede ser menor que 0)')).toBe(
      'Line 5: negative volume (cannot be less than 0)',
    );
    expect(en('Línea 5: volumen 0 para MNQ en 2026-01-02 09:31')).toBe(
      'Line 5: zero volume for MNQ at 2026-01-02 09:31',
    );
    expect(
      en('Línea 5: OHLC incoherente para MNQ en 2026-01-02 09:31 (high 10 < max(open 12, close 11))'),
    ).toBe(
      'Line 5: inconsistent OHLC for MNQ at 2026-01-02 09:31 (high 10 < max(open 12, close 11))',
    );
    expect(en('Línea 5: timestamp duplicado para MNQ (contrato MNQZ26) en 2026-01-02 09:31')).toBe(
      'Line 5: duplicate timestamp for MNQ (contract MNQZ26) at 2026-01-02 09:31',
    );
    expect(
      en('Línea 5: filas fuera de orden para MNQ: 2026-01-02 09:31 es anterior a 2026-01-02 09:32 (línea 4)'),
    ).toBe(
      'Line 5: rows out of order for MNQ: 2026-01-02 09:31 is earlier than 2026-01-02 09:32 (line 4)',
    );
    expect(en('Línea 5: contrato MNQZ26 vencido el 2026-01-15 para una vela del 2026-01-16')).toBe(
      'Line 5: contract MNQZ26 expired on 2026-01-15 for a candle on 2026-01-16',
    );
    expect(
      en('Línea 5: el contrato MNQZ26 tiene dos vencimientos distintos (2026-01-15 y 2026-01-16)'),
    ).toBe('Line 5: contract MNQZ26 has two different expiries (2026-01-15 and 2026-01-16)');
    expect(en('Línea 5: symbol vacío')).toBe('Line 5: empty symbol');
    expect(en("Línea 5: símbolo desconocido 'XX'; permitidos: ES, MNQ, NQ")).toBe(
      "Line 5: unknown symbol 'XX'; allowed: ES, MNQ, NQ",
    );
    expect(en('Línea 5: contract vacío')).toBe('Line 5: empty contract');
    expect(en('Línea 5: expiry requiere la columna contract')).toBe(
      'Line 5: expiry requires the contract column',
    );
    expect(en("Línea 5: contract 'MNQZ26' no corresponde al símbolo NQ")).toBe(
      "Line 5: contract 'MNQZ26' does not match symbol NQ",
    );
    expect(en("Línea 5: contract 'MNQZ26' inválido; usa raíz+mes+año (ej. MNQZ26)")).toBe(
      "Line 5: invalid contract 'MNQZ26'; use root+month+year (e.g. MNQZ26)",
    );
    expect(en("Línea 5: expiry inválido '2026-13-01'; usa YYYY-MM-DD")).toBe(
      "Line 5: invalid expiry '2026-13-01'; use YYYY-MM-DD",
    );
    expect(en('Línea 5: Mes de contrato inválido: 13')).toBe(
      'Line 5: Invalid contract month: 13',
    );
    expect(en('Línea 5: timestamp vacío (y 2 error(es) más; revisa el informe de validación)')).toBe(
      'Line 5: empty timestamp (and 2 more error(s); check the validation report)',
    );
    expect(en('Columna volume ausente: se usa 0 en todas las velas (y 3 más)')).toBe(
      'Missing volume column: 0 is used for all candles (and 3 more)',
    );
    expect(en('La columna expiry requiere la columna contract')).toBe(
      'The expiry column requires the contract column',
    );
    expect(en('El CSV no contiene filas')).toBe('The CSV contains no rows');
    expect(en('Se necesitan al menos 2 velas comunes para operar/backtestear')).toBe(
      'At least 2 common candles are needed to trade/backtest',
    );
    expect(en('No hay velas comunes entre las series')).toBe(
      'There are no common candles between series',
    );
    expect(en('expiry no declarado: se deriva el tercer viernes del mes del contrato')).toBe(
      'expiry not declared: derived from the third Friday of the contract month',
    );
    expect(en('No quedan sesiones utilizables después de excluir las sesiones de roll')).toBe(
      'No usable sessions remain after excluding roll sessions',
    );
    expect(en('No quedan sesiones utilizables después de excluir rolls')).toBe(
      'No usable sessions remain after excluding rolls',
    );
    expect(en('Sin velas comunes para validar sesiones')).toBe(
      'No common candles to validate sessions',
    );
    expect(en('No hay velas para validar sesiones')).toBe('No candles to validate sessions');
    expect(en('CSV forward bloqueado: no contiene velas')).toBe(
      'Forward CSV blocked: it contains no candles',
    );
    expect(en('contract vacío')).toBe('empty contract');
    expect(en('expiry vacío')).toBe('empty expiry');
    expect(en('volumen 0')).toBe('zero volume');
    expect(en('archivo inválido')).toBe('invalid file');
    expect(
      en(
        'CSV bloqueado: contiene 2 sesión(es) desde 2024-01-02, fuera de la ventana de desarrollo (hasta 2024-01-01). El holdout sellado (2024-01-02 → 2024-06-28) se ejecuta una sola vez con el comando confirmatorio.',
      ),
    ).toBe(
      'CSV blocked: it contains 2 session(s) from 2024-01-02, outside the development window (up to 2024-01-01). The sealed holdout (2024-01-02 → 2024-06-28) runs once with the confirmatory command.',
    );
    expect(
      en('2 sesión(es) de roll detectada(s); se excluyen del replay y del backtest por defecto'),
    ).toBe('2 roll session(s) detected; they are excluded from replay and backtest by default');
    expect(en('Sesión 2026-01-02 en día no hábil (fin de semana o feriado) con 10 velas')).toBe(
      'Session 2026-01-02 on a non-trading day (weekend or holiday) with 10 candles',
    );
    expect(en('Sesión 2026-01-02 completa ausente: día hábil sin velas en el CSV')).toBe(
      'Session 2026-01-02 completely missing: trading day with no candles in the CSV',
    );
    expect(
      en(
        'Sesión 2026-01-02 incompleta: 5 velas faltantes (09:30 → 09:34); OR incompleto (3/30); cierre anticipado de CME programado a las 13:00',
      ),
    ).toBe(
      'Session 2026-01-02 incomplete: 5 missing candles (09:30 → 09:34); incomplete OR (3/30); scheduled CME early close at 13:00',
    );
    expect(
      en(
        'Sesión 2026-01-02 incompleta: sin velas RTH en la ventana (solo premarket o fuera de horario); cierre anticipado no programado: última vela RTH 2026-01-02 12:30 antes de 16:00',
      ),
    ).toBe(
      'Session 2026-01-02 incomplete: no RTH candles in the window (premarket only or outside hours); unscheduled early close: last RTH candle 2026-01-02 12:30 before 16:00',
    );
    expect(
      en('Sesión 2026-01-02: sin contrato activo para NQ (contratos vencidos: NQZ25)'),
    ).toBe('Session 2026-01-02: no active contract for NQ (expired contracts: NQZ25)');
    expect(en('Roll no sincronizado el 2026-01-02 (NQ: sin sesión previa)')).toBe(
      'Unsynchronized roll on 2026-01-02 (NQ: no previous session)',
    );
    expect(en('No se pudo calcular el spread de roll NQ NQZ25→NQH26 el 2026-01-02')).toBe(
      'Could not compute roll spread NQ NQZ25→NQH26 on 2026-01-02',
    );
    expect(en("series_mode inválido: 'foo'; usa raw o adjusted")).toBe(
      "Invalid series_mode: 'foo'; use raw or adjusted",
    );
    expect(en('CSV inválido (timestamp): Línea 5: timestamp vacío')).toBe(
      'Invalid CSV (timestamp): Line 5: empty timestamp',
    );
    expect(
      en(
        'No se encontró el CSV /tmp/x.csv. Exporta velas de 1m con columnas timestamp,symbol,open,high,low,close[,volume][,contract][,expiry].',
      ),
    ).toBe(
      'CSV not found: /tmp/x.csv. Export 1m candles with columns timestamp,symbol,open,high,low,close[,volume][,contract][,expiry].',
    );
    expect(en('CSV forward bloqueado: boom')).toBe('Forward CSV blocked: boom');
    expect(en('Columnas duplicadas en la cabecera: open, close')).toBe(
      'Duplicate columns in header: open, close',
    );
    expect(
      en(
        'Faltan columnas requeridas: close, open (formato: timestamp,symbol,open,high,low,close,volume[,contract][,expiry])',
      ),
    ).toBe(
      'Missing required columns: close, open (format: timestamp,symbol,open,high,low,close,volume[,contract][,expiry])',
    );
    expect(en('El CSV no está en UTF-8 válido: bad byte')).toBe(
      'The CSV is not valid UTF-8: bad byte',
    );
    expect(en('CSV mal formado: unexpected end of data')).toBe(
      'Malformed CSV: unexpected end of data',
    );
    expect(en('No se pudo leer el CSV /tmp/x.csv: Permission denied')).toBe(
      'Could not read CSV /tmp/x.csv: Permission denied',
    );
    expect(en('Falta la serie ES en el CSV')).toBe('Missing series ES in the CSV');
    expect(en('Timestamp duplicado para MNQ en 2026-01-02 09:31')).toBe(
      'Duplicate timestamp for MNQ at 2026-01-02 09:31',
    );
    expect(en('Timestamps desalineados entre series (NQ sin 2)')).toBe(
      'Misaligned timestamps between series (NQ sin 2)',
    );
    expect(
      en(
        '3 huecos entre velas comunes (máx 120 min); incluyen cierres de sesión: revisa que no falten minutos dentro del horario operado.',
      ),
    ).toBe(
      '3 gaps between common candles (max 120 min); they include session closes: check that no minutes are missing within trading hours.',
    );
    expect(en('2 huecos de 2–240 min que podrían ser velas ausentes')).toBe(
      '2 gaps of 2–240 min that could be missing candles',
    );
    expect(en("start_date inválida ('x'); usa YYYY-MM-DD")).toBe(
      "Invalid start_date ('x'); use YYYY-MM-DD",
    );
    expect(en('start_date 2026-01-02 es posterior al último dato del CSV (2026-01-01)')).toBe(
      'start_date 2026-01-02 is later than the last CSV data (2026-01-01)',
    );
  });

  it('translates feed detail, backtest labels and preset sample messages', () => {
    expect(
      en(
        'MNQ_1m.csv · 1200 velas 1m sincronizadas (MNQ/NQ/ES) · id abc123def456 · serie ajustada · 2 roll(s) · 1 sesión(es) de roll excluida(s) · MNQ:MNQZ26, NQ:NQZ26, ES:ESZ26',
      ),
    ).toBe(
      'MNQ_1m.csv · 1200 1m candles synchronized (MNQ/NQ/ES) · id abc123def456 · series adjusted · 2 roll(s) · 1 roll session(s) excluded · MNQ:MNQZ26, NQ:NQZ26, ES:ESZ26',
    );
    expect(
      en(
        'MNQ_1m.csv · 1200 velas 1m sincronizadas (MNQ/NQ/ES) · id abc123def456 · serie raw · sin contrato declarado',
      ),
    ).toBe(
      'MNQ_1m.csv · 1200 1m candles synchronized (MNQ/NQ/ES) · id abc123def456 · series raw · no declared contract',
    );
    expect(en('Variantes · 20 sesiones')).toBe('Variants · 20 sessions');
    expect(en('Presets · 20 sesiones')).toBe('Presets · 20 sessions');
    expect(en('Variantes')).toBe('Variants');
    expect(
      en(
        'Solo se evaluaron 2 de 3 sesiones mínimas. Los deltas no permiten comparar presets; amplía la ventana o cambia la fecha.',
      ),
    ).toBe(
      'Only 2 of 3 minimum sessions were evaluated. Deltas cannot compare presets; widen the window or change the date.',
    );
    expect(
      en(
        'Ninguno de los 4 presets operó en 2 sesiones. Los ceros no distinguen variantes; amplía la ventana o cambia la fecha.',
      ),
    ).toBe(
      'None of the 4 presets traded in 2 sessions. Zeros do not distinguish variants; widen the window or change the date.',
    );
    expect(en('2 de 4 presets operan en 20 sesiones. Los deltas comparan variantes sobre el mismo dataset.')).toBe(
      '2 of 4 presets traded in 20 sessions. Deltas compare variants on the same dataset.',
    );
  });

  it('translates update and backup errors with dynamic parts', () => {
    expect(en('El repositorio no está en la rama main.')).toBe(
      'The repository is not on branch main.',
    );
    expect(en('El repositorio no está en la rama main (rama actual: desconocida).')).toBe(
      'The repository is not on branch main (current branch: unknown).',
    );
    expect(en('No se pudo consultar GitHub: error de red')).toBe(
      'Could not reach GitHub: network error',
    );
    expect(en('No se encontró la rama origin/main.')).toBe(
      'Branch origin/main was not found.',
    );
    expect(en('No se pudo aplicar la actualización: git pull falló')).toBe(
      'Could not apply the update: git pull failed',
    );
    expect(en('git pull --ff-only tardó demasiado')).toBe('git pull --ff-only took too long');
    expect(en('El servidor respondió HTTP 500.')).toBe('The server responded HTTP 500.');
    expect(en('config.json no está en UTF-8 válido.')).toBe('config.json is not valid UTF-8.');
    expect(en('config.json no es un JSON válido (línea 3, columna 5).')).toBe(
      'config.json is not valid JSON (line 3, column 5).',
    );
    expect(en('config.json debe ser un objeto JSON.')).toBe(
      'config.json must be a JSON object.',
    );
    expect(en('evil.sh es demasiado grande.')).toBe('evil.sh is too large.');
    expect(en('El ZIP contiene un archivo no permitido: evil.sh.')).toBe(
      'The ZIP contains a disallowed file: evil.sh.',
    );
    expect(en('El ZIP tiene config.json repetido.')).toBe('The ZIP has config.json repeated.');
    expect(en('config.json no es válido: strategy.tp_rr: Input should be greater than 0')).toBe(
      'config.json is not valid: strategy.tp_rr: Input should be greater than 0',
    );
    expect(en('notify.json no es válido: provider: Input should be off, telegram or ntfy')).toBe(
      'notify.json is not valid: provider: Input should be off, telegram or ntfy',
    );
    expect(en('No existe el CSV: /tmp/x.csv')).toBe('CSV not found: /tmp/x.csv');
    expect(en('Informe de validación forward inválido: boom')).toBe(
      'Invalid forward validation report: boom',
    );
    expect(en('Backtest falló: boom')).toBe('Backtest failed: boom');
    expect(en('Comparación de presets falló: boom')).toBe('Preset comparison failed: boom');
    expect(en('Métricas desconocidas: foo, bar')).toBe('Unknown metrics: foo, bar');
    expect(en('Resultados no encontrados: a, b')).toBe('Results not found: a, b');
    expect(
      en('Se necesitan al menos 3 sesiones con operaciones cerradas para simular. Hay 1.'),
    ).toBe('At least 3 sessions with closed trades are needed to simulate. There are 1.');
    expect(en('Broker simulado conectado · 2 diferencia(s) corregida(s)')).toBe(
      'Simulated broker connected · 2 difference(s) fixed',
    );
    expect(en('3 órdenes canceladas')).toBe('3 orders cancelled');
    expect(en('Posición cerrada a 21500.00')).toBe('Position closed at 21500.00');
  });
});

describe('translateServerMessage · fallback and language handling', () => {
  it('returns the original message when there is no translation', () => {
    expect(en('Mensaje raro que no existe')).toBe('Mensaje raro que no existe');
    expect(en('Broker has no exit fill for MNQ long 2; replaced by broker position')).toBe(
      'Broker has no exit fill for MNQ long 2; replaced by broker position',
    );
    expect(en('')).toBe('');
  });

  it('keeps Spanish untouched when lang is es', () => {
    expect(translateServerMessage('Motor iniciado', 'es')).toBe('Motor iniciado');
    expect(translateServerMessage('Línea 5: timestamp vacío', 'es')).toBe(
      'Línea 5: timestamp vacío',
    );
    expect(translateServerMessage('Entrada ejecutada long 2 @ 21500.00 · SL 21490.00 · TP 21520.00')).toBe(
      'Entrada ejecutada long 2 @ 21500.00 · SL 21490.00 · TP 21520.00',
    );
    expect(translateServerMessage('Motor iniciado')).toBe('Motor iniciado');
  });

  it('handles null, undefined and arrays', () => {
    expect(translateServerMessage(null, 'en')).toBe('');
    expect(translateServerMessage(undefined, 'en')).toBe('');
    expect(translateServerMessages(['Motor iniciado', 'Motor detenido'], 'en')).toEqual([
      'Engine started',
      'Engine stopped',
    ]);
    expect(translateServerMessages(['Motor iniciado', null], 'es')).toEqual([
      'Motor iniciado',
      '',
    ]);
  });

  it('trims surrounding whitespace before matching', () => {
    expect(en('  Motor iniciado  ')).toBe('Engine started');
    expect(en('  Línea 5: timestamp vacío\n')).toBe('Line 5: empty timestamp');
  });
});
