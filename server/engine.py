"""Motor de trading: orquesta datos, estrategia, riesgo, ejecución y estado.

El motor no conoce FastAPI ni React. Expone un snapshot JSON y una API de
control; la interfaz es un consumidor más.
"""

from __future__ import annotations

import asyncio
import hashlib
import itertools
import os
import time
import traceback
import uuid
from collections import deque
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import notify
from .broker import BracketOrder, Broker, Position as BrokerPosition, ReconcileReport
from .config import (
    BASE_DIR,
    CONFIG_PATH,
    Settings,
    apply_settings,
    effective_settings,
    save_settings,
)
from .db import Store
from .execution import ExecutionEngine
from .experiments import ExperimentError, assert_parity, identity_from_feed
from .market.feed import MarketFeed, Tick, build_feed
from .models import Bar, Position
from .montecarlo import session_r_series
from .risk import RiskManager
from .stats import compute_stats, historical_series
from .strategy.strategy import PHASE_ORDER, Assess, ORBStrategy
from .timeutil import et_date, et_date_str, et_hm, et_minutes, hm_to_minutes, local_dt

RECENT_TRADE_LIMIT = 200
CHART_HISTORY_LIMIT = 6000
BROADCAST_MIN_INTERVAL = 0.1
PERSIST_MIN_INTERVAL = 1.0


class TradingEngine:
    def __init__(
        self,
        store: Store,
        settings: Settings,
        config_broken: dict[str, str | None] | None = None,
    ) -> None:
        self.store = store
        self.settings = settings
        self.config_broken = config_broken
        # La equity debe existir antes de ExecutionEngine: equity_source la lee.
        self.equity = settings.risk.initial_capital
        self.day_start_equity = self.equity
        self.events: deque[dict] = deque(maxlen=400)
        self._subs: set[asyncio.Queue] = set()
        self.settings = self._disable_missing_news(settings)
        self.risk = RiskManager(self.settings)
        self.strategy = ORBStrategy(effective_settings(self.settings))
        self.execution = ExecutionEngine(
            self.settings,
            self._emit,
            mode="paper",
            # M2: equity de la cuenta (restaurada de la DB), no la de la sesión.
            equity_source=lambda: self.equity,
        )
        self.broker: Broker | None = None
        self.broker_last_reconcile: dict[str, Any] | None = None
        self.status = "stopped"
        self._task: asyncio.Task | None = None
        self.feed: MarketFeed | None = None
        self.feed_error: str | None = None
        self._build_feed()

        self.nq: list[Bar] = []
        self.mnq: list[Bar] = []
        self.es: list[Bar] = []
        # Velas MNQ de sesiones anteriores. Se conservan para que el gráfico
        # pueda mostrar el historial y no solo la sesión en curso.
        self.chart_history: deque[dict] = deque(maxlen=CHART_HISTORY_LIMIT)
        self.session_date: str | None = None
        self.assess = Assess()
        self.last_tick_ts: int | None = None
        self._last_received_wall = 0.0
        self._rejected: set[str] = set()
        self._persisted: set[str] = set()
        # Señales ya operadas, persistidas en SQLite. El id de señal de la
        # estrategia es determinista (fecha-dirección-ruptura), así que un replay
        # reiniciado desde el inicio de la sesión vuelve a emitir los mismos ids.
        self._traded_signals: set[str] = set()
        # Contadores del día guardados para reanudar un replay de la misma sesión.
        self._restored_day: dict[str, Any] | None = None
        self._entry_phases: list[dict] = []
        self._entry_signal_id: str | None = None
        # Línea de tiempo de la sesión. La estrategia reconstruye el estado en
        # cada vela y, al expirar el setup, retorna antes de recalcular la SMT:
        # sin esta memoria la tarjeta volvería a "esperando".
        self._phase_history: dict[str, dict] = {}
        self._session_smt: dict | None = None
        self._session_retest: dict | None = None
        self._session_markers: list[dict] = []
        self.day_realized = 0.0
        self.trades_today = 0
        self.consecutive_losses = 0
        self._stats_cache: dict[tuple[int, float, str], dict] = {}
        self._montecarlo_cache: dict[tuple[int, str], tuple[list[list[float]], int]] = {}
        self._historical_cache: dict[tuple[int, float, float, float, int], dict] = {}
        self._paper_cache: dict[tuple[int, str, float], dict] = {}
        self.started_at = int(time.time())
        self.config_sha256 = self._config_file_sha256()
        self._prop_closed_day: str | None = None
        self._last_broadcast = 0.0
        self._broadcast_force = True
        self._last_persist = 0.0
        self._persist_signature: tuple | None = None
        self._has_run = False
        self._restore()
        for ev in reversed(self.store.list_events(limit=60)):
            self.events.append(ev)
        if self.config_broken:
            detail = " ".join(
                str(self.config_broken.get("error") or "archivo inválido").split()
            )[:200]
            backup = self.config_broken.get("backup")
            suffix = f" Se guardó una copia en {backup}." if backup else ""
            self._emit(
                "ERROR",
                "config",
                f"Configuración inválida ({detail}). Se usaron los valores de fábrica.{suffix}",
            )
        # El servicio arranca con el motor detenido. El kv puede conservar el
        # `running` de la ejecución anterior; persistir aquí deja el estado
        # coherente desde el arranque, antes de que la UI consulte el perfil.
        self._persist_state()

    # ------------------------------------------------------------------- setup
    def _disable_missing_news(self, settings: Settings) -> Settings:
        """Sin calendario de noticias el motor arranca con el filtro apagado."""
        news = settings.news
        if not (news.filter_enabled or news.slippage_extra_ticks > 0):
            return settings
        path = Path(news.calendar_path)
        if not path.is_absolute():
            path = BASE_DIR / path
        if path.is_file():
            return settings
        updated = settings.model_copy(deep=True)
        updated.news.filter_enabled = False
        updated.news.slippage_extra_ticks = 0
        updated.news.calendar_sha256 = ""
        self._emit(
            "WARNING",
            "config",
            f"Calendario de noticias no disponible ({path}): filtro de noticias desactivado",
            {"calendar_path": str(path)},
        )
        return updated

    def _build_feed(self) -> None:
        try:
            self.feed = build_feed(self.settings)
            self.feed_error = None
        except Exception as exc:
            self.feed = None
            self.feed_error = str(exc)

    def _restore(self) -> None:
        trades = self.store.all_closed_trades(self.execution.mode)
        self.equity = self.settings.risk.initial_capital + sum(float(t["pnl"]) for t in trades)
        state = self.store.get_kv("engine_state", {}) or {}
        self._has_run = (
            bool(state.get("has_run"))
            or bool(state.get("session_date"))
            or bool(self.store.count_trades())
        )
        today = et_date_str(int(time.time()))
        if state.get("session_date") == today:
            day_realized = float(state.get("day_realized", 0.0))
            trades_today = int(state.get("trades_today", 0))
            consecutive_losses = int(state.get("consecutive_losses", 0))
            day_start_equity = float(state.get("day_start_equity", self.equity))
            self._restored_day = {
                "date": today,
                "day_realized": day_realized,
                "trades_today": trades_today,
                "consecutive_losses": consecutive_losses,
                "day_start_equity": day_start_equity,
            }
            self.day_realized = day_realized
            self.trades_today = trades_today
            self.consecutive_losses = consecutive_losses
            self.day_start_equity = day_start_equity
            if state.get("daily_brake"):
                self.risk.trigger_daily_brake(
                    str(state.get("daily_brake_reason") or "Límite de pérdida diaria alcanzado")
                )
            if self.settings.prop.enabled:
                floor = state.get("prop_floor")
                if floor is not None:
                    self.risk.prop_floor = float(floor)
                self.risk.prop_peak = float(state.get("prop_peak") or 0.0)
                self.risk.prop_best_day_pnl = float(state.get("prop_best_day_pnl") or 0.0)
                self.risk.prop_failed = bool(state.get("prop_failed"))
                self.risk.prop_failed_reason = str(state.get("prop_failed_reason") or "")
                self.risk.prop_day = state.get("prop_day")
                self.risk.prop_last_balance = float(state.get("prop_last_balance") or 0.0)
                self.risk.prop_day_start_balance = float(state.get("prop_day_start_balance") or 0.0)
        if state.get("emergency"):
            self.risk.trigger_emergency(state.get("emergency_reason", "Restaurada"), int(state.get("emergency_ts") or time.time()))
        self.execution.restore_position(state.get("position"))
        last_exit = state.get("last_exit_ts")
        try:
            self.execution.last_exit_ts = int(last_exit) if last_exit else None
        except (TypeError, ValueError):
            self.execution.last_exit_ts = None
        try:
            self._traded_signals = self.store.traded_signal_ids(self.execution.mode)
        except Exception as exc:
            self._traded_signals = set()
            self._emit("ERROR", "system", f"No se pudo cargar la deduplicación de señales: {exc}")
        if self.execution.position:
            self._emit(
                "WARNING",
                "system",
                "Posición restaurada tras reinicio; el motor seguirá gestionando SL/TP.",
                {"position_id": self.execution.position.id},
            )

    # ------------------------------------------------------------------ helpers
    @property
    def last_price(self) -> float:
        return self.mnq[-1].close if self.mnq else 0.0

    def _trade_window_open(self, ts: int) -> bool:
        minute = et_minutes(ts, self.settings.orb.timezone)
        return (
            hm_to_minutes(self.settings.risk.trade_window_start)
            <= minute
            <= hm_to_minutes(self.settings.risk.trade_window_end)
        )

    # ------------------------------------------------------------------ control
    async def start(self, compare_dataset: bool = True) -> tuple[bool, str]:
        """Arranca el motor.

        ``compare_dataset=False`` lo usa el runner forward de una sesión: la DB
        es continua y el dataset cambia cada día, pero configuración y código
        deben seguir coincidiendo con el ancla. El 8765 y el backtest conservan
        el valor por defecto ``True``.
        """
        if self.settings.mode == "live":
            ok, msg = self._live_ready()
            if not ok:
                return False, msg
        if self.risk.prop_failed:
            return False, (
                f"Cuenta de prop firm fallida: {self.risk.prop_failed_reason}. "
                "Reinicia estadísticas para empezar de nuevo."
            )
        if self.feed is None:
            return False, self.feed_error or "Sin proveedor de datos disponible"
        if (
            getattr(self.feed, "quality", None) == "simulated"
            and os.environ.get("YED_ALLOW_SIMULATED", "").strip() != "1"
        ):
            return False, (
                "Ejecución bloqueada: el feed es sintético y no representa el mercado real. "
                "Configura un CSV histórico validado o exporta YED_ALLOW_SIMULATED=1 "
                "solo para una demo explícita."
            )
        if self.status == "running" and self._task and not self._task.done():
            return True, "Motor en marcha"
        try:
            identity = identity_from_feed(self.settings, self.feed)
            anchor = self.store.get_kv("experiment.parity")
            if anchor:
                # Paper debe operar exactamente la configuración y el código
                # del último backtest persistido. El dataset solo se exime en
                # un feed live, que por definición no es el histórico.
                assert_parity(
                    identity,
                    anchor,
                    compare_dataset=(
                        bool(compare_dataset)
                        and getattr(self.feed, "kind", None) != "live"
                    ),
                    context="paper",
                )
            self.store.set_kv("experiment.paper", identity.as_dict())
        except ExperimentError as exc:
            self._emit("ERROR", "config", str(exc))
            return False, str(exc)
        self.status = "running"
        self._has_run = True
        reset_pacing = getattr(self.feed, "reset_pacing", None)
        if reset_pacing is not None:
            reset_pacing()
        self.config_sha256 = self._config_file_sha256()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop(), name="yedbot-engine")
        self._emit("SUCCESS", "system", "Motor iniciado")
        return True, "Motor iniciado"

    def pause(self, reason: str = "Pausa manual desde la interfaz") -> tuple[bool, str]:
        if self.status != "running":
            return False, "El motor no está en marcha"
        self.status = "paused"
        self._emit("WARNING", "system", f"Motor pausado: {reason}")
        return True, "Motor pausado"

    def resume(self) -> tuple[bool, str]:
        if self.status != "paused":
            return False, "El motor no está pausado"
        if self.risk.daily_brake:
            return False, "Límite de pérdida diaria alcanzado: el motor se reanuda en la próxima sesión"
        if self.risk.prop_failed:
            return False, f"Cuenta de prop firm fallida: {self.risk.prop_failed_reason}"
        # Un resume solo tiene sentido si el loop sigue vivo esperando en pausa.
        # Si la tarea terminó (feed agotado, cancelación externa...), poner
        # `running` dejaría un estado fantasma sin ningún replay detrás.
        if self._task is None or self._task.done():
            # Sin loop no hay una pausa real: el motor está detenido. Dejarlo
            # en `paused` mantendría un botón de reanudar que nunca funciona;
            # `stopped` hace que la UI ofrezca Iniciar.
            self.status = "stopped"
            self._task = None
            message = (
                "No hay una tarea de replay activa; el motor queda detenido. "
                "Usa Iniciar para arrancarlo de nuevo"
            )
            self._emit("WARNING", "system", f"No se puede reanudar: {message}")
            # El kv conserva el `running` del último `_process`; sin esto la UI
            # seguiría ofreciendo Reanudar sobre un replay que ya no existe.
            self._persist_state()
            self._broadcast()
            return False, message
        self.status = "running"
        self._emit("INFO", "system", "Motor reanudado")
        return True, "Motor reanudado"

    async def stop(self) -> tuple[bool, str]:
        self.status = "stopped"
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._task = None
        self._emit("WARNING", "system", "Motor detenido")
        # Igual que en el fin de datos: el estado final debe quedar persistido
        # antes de avisar a los suscriptores.
        self._persist_state()
        self._broadcast()
        return True, "Motor detenido"

    def _live_ready(self) -> tuple[bool, str]:
        live = self.settings.live
        if live.broker == "none":
            return False, "LIVE bloqueado: configura un broker (Tradovate, IBKR o Rithmic)."
        if not live.live_enabled:
            return False, "LIVE bloqueado: activa 'live_enabled' tras validar paper trading."
        if live.live_confirmation.strip().upper() != "HABILITAR LIVE":
            return False, "LIVE bloqueado: escribe 'HABILITAR LIVE' en la confirmación explícita."
        return False, (
            "LIVE no disponible: el adaptador del broker aún no está conectado a una cuenta real. "
            "Se requieren credenciales, permisos de datos CME y validación previa en paper."
        )

    # --------------------------------------------------------------------- loop
    async def _loop(self) -> None:
        while True:
            # A daily-loss pause still reads bars so a new session can clear
            # the brake and resume automatically.
            if self.status != "running" and not (self.status == "paused" and self.risk.daily_brake):
                reset_pacing = getattr(self.feed, "reset_pacing", None)
                if reset_pacing is not None:
                    reset_pacing()
                await asyncio.sleep(0.15)
                continue
            try:
                tick = await self.feed.next_tick() if self.feed else None
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._emit("ERROR", "data", f"Error en el feed de datos: {exc}")
                await asyncio.sleep(3)
                continue
            if tick is None:
                self.status = "stopped"
                self._emit("WARNING", "data", "Fin de los datos disponibles; motor detenido")
                # Sin esto el kv se queda con el último `running` persistido
                # por `_process` y la UI muestra un motor vivo que ya terminó.
                self._persist_state()
                self._broadcast()
                return
            try:
                self._process(tick)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._emit("ERROR", "engine", f"Error procesando vela: {exc}", {"trace": traceback.format_exc()[-1500:]})

    def _record_chart_bar(self, bar: Bar) -> None:
        """Añade una vela al historial, recortando si el replay rebobina."""
        while self.chart_history and self.chart_history[-1]["t"] >= bar.ts:
            self.chart_history.pop()
        self.chart_history.append(bar.as_dict())

    def _process(self, tick: Tick) -> None:
        persisted_before = len(self._persisted)
        session_before = self.session_date
        status_before = self.status
        has_run_before = self._has_run
        self._has_run = True
        position_before = self.execution.position.id if self.execution.position else None
        nq_bar = tick.bars["NQ"]
        mnq_bar = tick.bars["MNQ"]
        es_bar = tick.bars["ES"]
        day = et_date(nq_bar.ts, self.settings.orb.timezone)
        if self.session_date != day.isoformat():
            self._new_session(day, mnq_bar)

        self.nq.append(nq_bar)
        self.mnq.append(mnq_bar)
        self.es.append(es_bar)
        self._record_chart_bar(mnq_bar)
        self._cancel_pending_at_prop_cutoff(mnq_bar)
        self.last_tick_ts = nq_bar.ts
        self._last_received_wall = time.time()

        self._cancel_pending_at_session_close(mnq_bar)
        self.execution.on_bar(mnq_bar)
        self._persist_new_trades()

        self._risk_guards(mnq_bar)
        if self.status == "running":
            self._evaluate(nq_bar.ts)

        self._session_guard(mnq_bar)
        position_after = self.execution.position.id if self.execution.position else None
        changed = (
            len(self._persisted) != persisted_before
            or self.session_date != session_before
            or self.status != status_before
            or position_after != position_before
            or self._has_run != has_run_before
        )
        self._broadcast_force = changed
        self._persist_state(force=changed)
        self._broadcast()

    def _new_session(self, day, first_bar: Bar) -> None:
        self.execution.cancel_all("Cambio de sesión")
        if self.execution.position:
            entry_day = et_date(self.execution.position.entry_ts, self.settings.orb.timezone)
            # Un replay puede rebobinar a una sesión anterior a la entrada.
            # Solo se cierra la posición cuando el replay avanza de día.
            if entry_day < day:
                self.execution.close(self.last_price or first_bar.open, first_bar.ts, "session_close")
                self._persist_new_trades()
        previous_day = self.session_date
        if (
            self.settings.prop.enabled
            and previous_day
            and self._prop_closed_day != previous_day
        ):
            self.risk.prop_end_day(previous_day, self.equity, self.day_realized)
        self.session_date = day.isoformat()
        self._prop_closed_day = None
        self.nq.clear()
        self.mnq.clear()
        self.es.clear()
        self.assess = Assess()
        self._reset_timeline()
        self._rejected.clear()
        self.execution.seen_signals.clear()
        restored = self._restored_day
        if restored and restored["date"] == self.session_date:
            self.day_realized = restored["day_realized"]
            self.trades_today = restored["trades_today"]
            self.consecutive_losses = restored["consecutive_losses"]
            self.day_start_equity = restored["day_start_equity"]
            self._restored_day = None
            self._emit("INFO", "session", f"Sesión {self.session_date} reanudada · contadores del día restaurados")
        else:
            self.day_realized = 0.0
            self.trades_today = 0
            self.consecutive_losses = 0
            self.day_start_equity = self.equity
            self._emit("INFO", "session", f"Sesión {self.session_date} iniciada · OR {self.settings.orb.start}–{self.settings.orb.end} ET")
        risk = getattr(self, "risk", None)
        if risk is not None and risk.daily_brake:
            risk.clear_daily_brake()
            if getattr(self, "status", None) == "paused":
                self.status = "running"
            self._emit("INFO", "risk", "Nueva sesión: freno diario desactivado; motor reanudado")
        if risk is not None:
            risk.prop_start_day(self.session_date, self.equity)

    def _evaluate(self, bar_ts: int) -> None:
        now_ts = bar_ts + 60
        assess = self.strategy.evaluate(self.nq, self.es, self._trade_window_open(now_ts))
        self.assess = assess
        self._remember(assess)
        signal = assess.signal
        if signal is None:
            return
        if signal.id in self._traded_signals:
            # El replay repite la sesión desde el inicio tras un reinicio: la
            # señal ya se ejecutó y contabilizó, no debe volver a armarse.
            return
        if signal.id in self._rejected or signal.id in self.execution.seen_signals:
            return
        if self.execution.position or self.execution.pending_entry:
            return
        decision = self.risk.evaluate(
            signal,
            equity=self.equity,
            open_positions=1 if self.execution.position else 0,
            day_pnl=self.day_realized,
            day_start_equity=self.day_start_equity,
            trades_today=self.trades_today,
            now_ts=now_ts,
            last_exit_ts=self.execution.last_exit_ts,
            consecutive_losses=self.consecutive_losses,
            has_pending_entry=self.execution.pending_entry is not None,
            vol_scale=self._vol_scale(),
        )
        if not decision.ok:
            self._rejected.add(signal.id)
            self._emit("WARNING", "risk", f"Señal descartada: {decision.reason}", {"signal_id": signal.id})
            return
        signal.qty = decision.qty
        signal.risk_amount = decision.risk_amount
        manifest = getattr(self.feed, "manifest", None) or {}
        active = (manifest.get("contracts_by_session") or {}).get(et_date_str(bar_ts), {})
        if active.get("MNQ"):
            signal.meta["contract"] = active["MNQ"]
            signal.meta["expiry"] = (manifest.get("expiry_by_session") or {}).get(
                et_date_str(bar_ts), {}
            ).get("MNQ")
        self._entry_phases = [dict(p) for p in assess.phases]
        self._entry_signal_id = signal.id
        self.execution.arm(signal)
        self._emit(
            "SUCCESS",
            "signal",
            f"Señal {signal.signal_type} {'LARGA' if signal.direction == 'long' else 'CORTA'} · "
            f"{decision.qty} contratos @ {signal.entry_price:.2f} · riesgo {decision.risk_amount:.2f} USD",
            {"signal_id": signal.id},
        )

    def _persist_new_trades(self) -> None:
        for trade in self.execution.closed_trades:
            if trade.id in self._persisted:
                continue
            self._persisted.add(trade.id)
            meta = dict(trade.meta or {})
            if self.config_sha256:
                meta.setdefault("config_sha256", self.config_sha256)
            trade.meta = meta
            signal_id = str(meta.get("signal_id") or "")
            if signal_id and signal_id in self._traded_signals:
                # Red de seguridad: nunca insertar dos operaciones para la misma
                # señal ni sumar su P&L dos veces al capital.
                self._emit(
                    "WARNING",
                    "execution",
                    "Operación duplicada ignorada: la señal ya estaba registrada",
                    {"signal_id": signal_id, "trade_id": trade.id},
                )
                continue
            self.store.insert_trade(asdict(trade))
            if signal_id:
                self._traded_signals.add(signal_id)
            self.equity += trade.pnl
            self.day_realized += trade.pnl
            self.trades_today += 1
            self.consecutive_losses = self.consecutive_losses + 1 if trade.pnl < 0 else 0
            self.store.insert_equity(trade.exit_ts, round(self.equity, 2), trade.mode)
            self._stats_cache.clear()
            if self.execution.position is None:
                self._entry_phases = []
                self._entry_signal_id = None
            self._emit(
                "SUCCESS" if trade.pnl > 0 else "ERROR",
                "trade",
                f"Operación cerrada {trade.direction} {trade.qty} · P&L neto {trade.pnl:+.2f} USD "
                f"({trade.r_multiple:+.2f} R) · {trade.exit_reason}",
                {"trade_id": trade.id},
            )

    def _cancel_pending_at_session_close(self, bar: Bar) -> None:
        rcfg = self.settings.risk
        if not rcfg.close_at_session_end:
            return
        if et_hm(bar.ts, self.settings.orb.timezone) >= rcfg.session_close_time:
            self.execution.cancel_all("Cierre de sesión")

    def _session_guard(self, bar: Bar) -> None:
        rcfg = self.settings.risk
        del rcfg  # se conserva por el contexto de var/arreglo_fill/pending_guard.patch
        close_time = self.risk.prop_forced_close_time()
        if not close_time:
            return
        if et_hm(bar.ts, self.settings.orb.timezone) < close_time:
            return
        if self.execution.position:
            self.execution.close(bar.close, bar.ts + 60, "session_close")
            self._persist_new_trades()
        if (
            self.settings.prop.enabled
            and self.session_date
            and self._prop_closed_day != self.session_date
        ):
            self._prop_closed_day = self.session_date
            self.risk.prop_end_day(self.session_date, self.equity, self.day_realized)

    def _cancel_pending_at_prop_cutoff(self, bar: Bar) -> None:
        prop = self.settings.prop
        if not prop.enabled or not prop.last_entry_time:
            return
        if et_hm(bar.ts, self.settings.orb.timezone) >= prop.last_entry_time:
            self.execution.cancel_all("Cierre forzado de prop firm")

    def _atr_points(self, bars: list[Bar]) -> float:
        if len(bars) < 2:
            return 0.0
        total = 0.0
        for prev, cur in itertools.pairwise(bars):
            total += max(
                cur.high - cur.low,
                abs(cur.high - prev.close),
                abs(cur.low - prev.close),
            )
        return total / (len(bars) - 1)

    def _vol_scale(self) -> float:
        rcfg = self.settings.risk
        if not rcfg.vol_sizing_enabled:
            return 1.0
        need = max(rcfg.vol_reference_bars, rcfg.vol_lookback_bars) + 1
        if len(self.mnq) < need:
            return 1.0
        recent = self._atr_points(self.mnq[-(rcfg.vol_lookback_bars + 1):])
        reference = self._atr_points(self.mnq[-(rcfg.vol_reference_bars + 1):])
        return self.risk.volatility_scale(recent, reference)

    def _risk_guards(self, bar: Bar) -> None:
        position = self.execution.position
        unrealized = (
            position.unrealized(bar.close, self.settings.execution.point_value)
            if position
            else 0.0
        )
        daily_pnl = self.day_realized + unrealized
        if not self.risk.daily_brake and self.risk.daily_loss_hit(daily_pnl, self.day_start_equity):
            reason = f"Límite de pérdida diaria alcanzado ({daily_pnl:.2f} USD)"
            self.execution.cancel_all(reason)
            if self.execution.position:
                self.execution.close(bar.close, bar.ts + 60, "daily_loss_limit")
                self._persist_new_trades()
            self.risk.trigger_daily_brake(reason)
            if self.status == "running":
                self.status = "paused"
            self._emit(
                "ERROR",
                "risk",
                f"{reason}: posiciones cerradas y motor pausado",
                {"daily_pnl": round(daily_pnl, 2)},
            )
        if self.settings.prop.enabled and not self.risk.prop_failed:
            position = self.execution.position
            unrealized = (
                position.unrealized(bar.close, self.settings.execution.point_value)
                if position
                else 0.0
            )
            reason = self.risk.prop_update(self.equity + unrealized)
            if reason:
                self.execution.cancel_all(reason)
                if self.execution.position:
                    self.execution.close(bar.close, bar.ts + 60, "prop_max_loss")
                    self._persist_new_trades()
                if self.status == "running":
                    self.status = "paused"
                self._emit("ERROR", "risk", f"{reason}. Cuenta de prop firm bloqueada.", {})
        if (
            self.settings.prop.enabled
            and self.execution.pending_entry is not None
            and self.risk.in_news_window(bar.ts)
        ):
            self.execution.cancel_all("Ventana de noticias")
        if self.risk.daily_brake and self.status == "running":
            self.status = "paused"
        if self.risk.prop_failed and self.status == "running":
            self.status = "paused"

    # --------------------------------------------------------------- commands
    def close_position(self) -> tuple[bool, str]:
        if not self.execution.position:
            return False, "No hay posición abierta"
        trade = self.execution.close(self.last_price, int(time.time()), "manual")
        self._persist_new_trades()
        return (True, f"Posición cerrada a {self.last_price:.2f}") if trade else (False, "No se pudo cerrar")

    def cancel_orders(self) -> tuple[bool, str]:
        count = self.execution.cancel_all("Cancelación manual desde la interfaz")
        self._broadcast()
        return (True, f"{count} órdenes canceladas") if count else (True, "No había órdenes pendientes")

    def attach_broker(self, broker: Broker) -> ReconcileReport:
        """Connect a broker and reconcile it with the engine's local state."""
        positions: list[BrokerPosition] = []
        pos = self.execution.position
        if pos is not None:
            positions.append(
                BrokerPosition(
                    symbol=pos.symbol,
                    direction=pos.direction,
                    qty=pos.qty,
                    entry_price=pos.entry_price,
                    stop=pos.stop,
                    target=pos.target,
                    order_id=pos.signal_id,
                    entry_ts=pos.entry_ts,
                )
            )
        orders: list[BracketOrder] = []
        signal = self.execution.pending_entry
        if signal is not None:
            orders.extend(
                BracketOrder(
                    order_id=signal.id,
                    symbol=order.symbol,
                    side=order.side,
                    qty=order.qty,
                    entry_type="market",
                    entry_price=None,
                    stop=signal.stop,
                    target=signal.target,
                )
                for order in self.execution.pending_orders
                if order.role == "entry" and order.status == "pending"
            )
        report = broker.connect(positions, orders)
        self.broker = broker
        self.broker_last_reconcile = self._reconcile_payload(report)
        self._apply_broker_report(report)
        self._persist_new_trades()
        self._persist_state()
        if report.mismatches:
            self._emit(
                "WARNING",
                "broker",
                f"Broker reconciliation: {len(report.mismatches)} mismatch(es) fixed",
                {"mismatches": [m.kind for m in report.mismatches]},
            )
        else:
            self._emit("INFO", "broker", "Broker connected; local state matches")
        self._broadcast(force=True)
        return report

    def detach_broker(self) -> tuple[bool, str]:
        """Disconnect the broker without touching local positions or orders."""
        if self.broker is None:
            return False, "No hay broker conectado"
        self.broker = None
        self._emit("INFO", "broker", "Broker desconectado")
        self._persist_state()
        self._broadcast(force=True)
        return True, "Broker desconectado"

    def broker_status(self) -> dict[str, Any]:
        """Estado del broker para el snapshot y la API."""
        return {
            "connected": self.broker is not None,
            "kind": self.broker.kind if self.broker is not None else None,
            "last_reconcile": self.broker_last_reconcile,
        }

    @staticmethod
    def _reconcile_payload(report: ReconcileReport) -> dict[str, Any]:
        return {
            "ok": report.ok,
            "mismatches": [
                {
                    "kind": m.kind,
                    "symbol": m.symbol,
                    "order_id": m.order_id,
                    "detail": m.detail,
                    "fix": m.fix,
                }
                for m in report.mismatches
            ],
            "positions": [
                {
                    "symbol": p.symbol,
                    "direction": p.direction,
                    "qty": p.qty,
                    "entry_price": p.entry_price,
                    "stop": p.stop,
                    "target": p.target,
                    "order_id": p.order_id,
                    "entry_ts": p.entry_ts,
                }
                for p in report.positions
            ],
            "orders": [
                {
                    "order_id": o.order_id,
                    "symbol": o.symbol,
                    "side": o.side,
                    "qty": o.qty,
                    "entry_type": o.entry_type,
                    "entry_price": o.entry_price,
                    "stop": o.stop,
                    "target": o.target,
                    "status": o.status,
                }
                for o in report.orders
            ],
            "ts": int(time.time()),
        }

    def _apply_broker_report(self, report: ReconcileReport) -> None:
        """Make the engine's local state match the reconciled broker state."""
        ex = self.execution
        kept_orders = {o.order_id for o in report.orders}
        if ex.pending_entry is not None and ex.pending_entry.id not in kept_orders:
            ex.seen_signals.add(ex.pending_entry.id)
            ex.pending_entry = None
            for order in ex.pending_orders:
                if order.role == "entry" and order.status == "pending":
                    order.status = "cancelled"
                    order.reason = "broker reconciliation"
            ex.pending_orders = [o for o in ex.pending_orders if o.status == "pending"]
        broker_pos = next(
            (p for p in report.positions if p.symbol == self.settings.instrument),
            None,
        )
        pos = ex.position
        if broker_pos is None:
            if pos is not None and not self._close_local_position(pos):
                self._emit(
                    "ERROR",
                    "broker",
                    f"Broker has no position or exit fill for {pos.symbol} {pos.direction} {pos.qty}; position kept open",
                    {"order_id": pos.signal_id},
                )
        elif pos is None:
            ex.position = self._position_from_broker(broker_pos)
        elif self._position_differs(pos, broker_pos):
            if pos.signal_id and pos.signal_id == broker_pos.order_id:
                self._update_local_position(pos, broker_pos)
            else:
                if not self._close_local_position(pos):
                    self._emit(
                        "ERROR",
                        "broker",
                        f"Broker has no exit fill for {pos.symbol} {pos.direction} {pos.qty}; replaced by broker position",
                        {"order_id": pos.signal_id},
                    )
                ex.position = self._position_from_broker(broker_pos)

    @staticmethod
    def _position_differs(pos: Position, broker_pos: BrokerPosition) -> bool:
        return (
            pos.symbol != broker_pos.symbol
            or pos.direction != broker_pos.direction
            or pos.qty != broker_pos.qty
            or pos.entry_price != broker_pos.entry_price
            or pos.stop != broker_pos.stop
            or pos.target != broker_pos.target
        )

    @staticmethod
    def _update_local_position(pos: Position, broker_pos: BrokerPosition) -> None:
        pos.qty = broker_pos.qty
        pos.entry_price = broker_pos.entry_price
        if broker_pos.stop is not None:
            pos.stop = broker_pos.stop
        if broker_pos.target is not None:
            pos.target = broker_pos.target
        if broker_pos.entry_ts is not None:
            pos.entry_ts = broker_pos.entry_ts

    def _close_local_position(self, pos: Position) -> bool:
        """Close the local position from the broker exit fill. False when no fill matches."""
        exit_fill = self._broker_exit(pos)
        if exit_fill is None:
            return False
        price, ts, reason = exit_fill
        self.execution.close(price, ts, reason)
        return True

    def _broker_exit(self, pos: Position) -> tuple[float, int, str] | None:
        """Price, time and reason from the broker exit fill, if there is one."""
        if self.broker is None:
            return None
        for fill in reversed(self.broker.fills()):
            if fill.order_id == pos.signal_id and fill.kind in ("stop", "target", "flatten"):
                reason = {
                    "stop": "stop_loss",
                    "target": "take_profit",
                    "flatten": "broker_flatten",
                }[fill.kind]
                return fill.price, fill.ts, reason
        return None

    def _position_from_broker(self, pos: BrokerPosition) -> Position:
        stop = pos.stop if pos.stop is not None else pos.entry_price
        target = pos.target if pos.target is not None else pos.entry_price
        ecfg = self.settings.execution
        risk = abs(pos.entry_price - stop) / ecfg.tick_size * ecfg.tick_value * pos.qty
        return Position(
            id=pos.order_id or uuid.uuid4().hex[:12],
            symbol=pos.symbol,
            direction=pos.direction,
            qty=pos.qty,
            entry_price=pos.entry_price,
            entry_ts=pos.entry_ts or int(time.time()),
            stop=stop,
            target=target,
            initial_stop=stop,
            risk_amount=round(risk, 2),
            signal_id=pos.order_id,
            signal_type="broker",
            entry_reason="reconciled",
            mode=self.execution.mode,
            meta={"reconciled": True},
        )

    def emergency(self, reason: str, close_positions: bool) -> tuple[bool, str]:
        self.risk.trigger_emergency(reason or "Intervención manual", int(time.time()))
        self.execution.cancel_all(f"Parada de emergencia: {reason}")
        if close_positions and self.execution.position:
            self.execution.close(self.last_price, int(time.time()), "emergency")
            self._persist_new_trades()
        if self.broker is not None:
            if close_positions:
                self.broker.stop()
            else:
                for order in self.broker.open_orders():
                    self.broker.cancel(order.order_id)
        self._emit("ERROR", "risk", f"PARADA DE EMERGENCIA: {reason}. Entradas bloqueadas.", {"close_positions": close_positions})
        self._persist_state()
        self._broadcast()
        return True, "Parada de emergencia activada"

    def clear_emergency(self) -> tuple[bool, str]:
        self.risk.clear_emergency()
        self._emit("WARNING", "risk", "Parada de emergencia desactivada manualmente")
        self._persist_state()
        self._broadcast()
        return True, "Emergencia desactivada"

    async def update_settings(self, patch: dict, force: bool = False) -> tuple[bool, str]:
        critical = {"strategy", "risk", "execution", "orb", "smt", "mode"}
        feed_patch = patch.get("feed") if isinstance(patch, dict) else None
        feed_data_change = isinstance(feed_patch, dict) and any(
            key in feed_patch for key in ("provider", "csv_path", "start_date")
        )
        if (
            self.execution.position
            and (critical.intersection(patch.keys()) or feed_data_change)
            and not force
        ):
            return False, (
                "Hay una posición abierta. Los cambios de estrategia/riesgo/datos no se aplican "
                "a una operación en curso sin confirmación explícita."
            )
        try:
            new = apply_settings(self.settings, patch)
        except Exception as exc:
            return False, f"Configuración inválida: {exc}"
        if new.mode == "live":
            ok, msg = self._live_ready()
            if not ok:
                return False, msg
        feed_changed = (
            new.feed.provider != self.settings.feed.provider
            or new.feed.csv_path != self.settings.feed.csv_path
            or new.feed.start_date != self.settings.feed.start_date
        )
        candidate = None
        if feed_changed:
            try:
                candidate = build_feed(new)
            except Exception as exc:
                return False, f"Configuración no aplicada: {exc}"
        try:
            new_strategy = ORBStrategy(effective_settings(new))
            new_news = ExecutionEngine._load_news(new)
        except Exception as exc:
            return False, f"Configuración inválida: {exc}"
        prop_changed = new.prop != self.settings.prop
        if candidate is not None and self.execution.position:
            # El feed nuevo trae otras velas: cerrar al último precio real
            # antes de soltar los datos viejos, nunca al open del feed nuevo.
            price = self.last_price or self.execution.position.entry_price
            ts = self.last_tick_ts or self.execution.position.entry_ts
            self.execution.close(price, ts, "feed_change")
            self._persist_new_trades()
        self.settings = new
        self.execution.set_settings(new, new_news)
        self.risk.settings = new
        if prop_changed:
            self.risk.prop_reset()
            self._prop_closed_day = None
        self.strategy = new_strategy
        save_settings(new)
        self.config_sha256 = self._config_file_sha256()
        self.config_broken = None
        if candidate is not None:
            self.feed = candidate
            self.feed_error = None
            self.nq.clear()
            self.mnq.clear()
            self.es.clear()
            self.chart_history.clear()
            self.session_date = None
            self.last_tick_ts = None
            self._last_received_wall = 0.0
            self.assess = Assess()
            self._reset_timeline()
            self._emit("INFO", "config", f"Proveedor de datos: {self.feed.label}")
        self._emit("INFO", "config", "Configuración actualizada")
        self._persist_state()
        self._broadcast()
        return True, "Configuración guardada"

    async def reset_settings(self) -> tuple[bool, str]:
        return await self.update_settings(Settings().model_dump(), force=True)

    async def reset_stats(self, delete_backtests: bool = False) -> tuple[bool, str]:
        """Borra operaciones, equidad y eventos; conserva backtests y configuración.

        Es una acción explícita del operador: detiene el motor si está activo
        y desactiva una parada de emergencia, pero nunca cierra una posición
        abierta. La equidad vuelve al capital inicial ya configurado, sin
        reescribir la configuración. Los backtests guardados solo se eliminan
        con ``delete_backtests=True``.
        """
        if self.execution.position:
            return False, (
                "Hay una posición abierta. Ciérrala antes de reiniciar las "
                "estadísticas."
            )
        emergency_was_active = self.risk.emergency
        if self.status in ("running", "paused"):
            await self.stop()
        self.execution.cancel_all("Reinicio de estadísticas")

        deleted = self.store.clear_history(delete_backtests=delete_backtests)
        self.execution.closed_trades.clear()
        self.execution.seen_signals.clear()
        self.execution.pending_entry = None
        self.execution.pending_orders.clear()
        self.execution.last_exit_ts = None
        self.execution.daily_realized = 0.0
        self.execution._day = None
        self.execution.ambiguous_bars.clear()
        self.execution.ambiguous_count = 0

        self._persisted.clear()
        self._traded_signals.clear()
        self._rejected.clear()
        self._stats_cache.clear()
        self._montecarlo_cache.clear()
        self._historical_cache.clear()
        self._paper_cache.clear()
        self._restored_day = None
        self._has_run = False
        self._entry_phases = []
        self._entry_signal_id = None
        self.nq.clear()
        self.mnq.clear()
        self.es.clear()
        self.chart_history.clear()
        self.session_date = None
        self.last_tick_ts = None
        self._last_received_wall = 0.0
        self.assess = Assess()
        self._reset_timeline()
        # Un reinicio de estadísticas también rebobina el replay. Si se dejara
        # el feed en su índice actual, al pulsar Iniciar el gráfico continuaría
        # por la sesión donde quedó en vez de empezar por la primera del CSV.
        try:
            if self.feed is None:
                self.feed = build_feed(self.settings)
            else:
                self.feed.rewind()
            self.feed_error = None
        except Exception as exc:
            self.feed_error = f"No se pudo rebobinar el feed: {exc}"
        initial_capital = self.settings.risk.initial_capital
        self.equity = initial_capital
        self.day_start_equity = initial_capital
        self.day_realized = 0.0
        self.trades_today = 0
        self.consecutive_losses = 0
        self.risk.clear_emergency()
        self.risk.clear_daily_brake()
        self.risk.prop_reset()
        self._prop_closed_day = None
        self.events.clear()
        capital_label = f"{initial_capital:,.0f}".replace(",", ".")
        message = (
            f"Estadísticas reiniciadas · {deleted['trades']} operaciones eliminadas · "
            f"equidad inicial {capital_label} USD"
        )
        if delete_backtests:
            message += f" · backtests eliminados: {deleted.get('backtests', 0)}"
        if deleted.get("vacuum_error"):
            message += " · la compactación de SQLite quedó pendiente; los datos ya se borraron"
        if emergency_was_active:
            message += " · parada de emergencia desactivada"
        self._persist_state()
        self._emit("INFO", "system", message)
        self._broadcast()
        return True, message

    # ------------------------------------------------------------------ events
    def _emit(self, level: str, category: str, message: str, meta: dict | None = None) -> None:
        payload = dict(meta or {})
        if getattr(self, "config_sha256", None):
            payload.setdefault("config_sha256", self.config_sha256)
        try:
            event = self.store.insert_event(level, category, message, payload)
        except Exception:
            event = {"id": int(time.time() * 1000), "ts": int(time.time() * 1000), "level": level, "category": category, "message": message, "meta": payload}
        self.events.append(event)
        if hasattr(self, "_subs"):
            payload = {"type": "event", "data": event}
            for q in list(self._subs):
                try:
                    q.put_nowait(payload)
                except asyncio.QueueFull:
                    pass
        notify.event(level, category, message)

    def _state_signature(self) -> tuple:
        pos = self.execution.position
        return (
            self.session_date,
            round(self.day_realized, 2),
            self.trades_today,
            self.consecutive_losses,
            round(self.day_start_equity, 2),
            round(self.equity, 2),
            self.execution.last_exit_ts,
            pos.id if pos else None,
            pos.qty if pos else None,
            pos.entry_price if pos else None,
            pos.stop if pos else None,
            pos.target if pos else None,
            self.status,
            self.risk.emergency,
            self.risk.emergency_reason,
            self.risk.emergency_ts,
            self.risk.daily_brake,
            self.risk.daily_brake_reason,
            self.risk.prop_floor,
            round(self.risk.prop_peak, 2),
            round(self.risk.prop_best_day_pnl, 2),
            self.risk.prop_failed,
            self.risk.prop_failed_reason,
            self.risk.prop_day,
            round(self.risk.prop_last_balance, 2),
            round(self.risk.prop_day_start_balance, 2),
        )

    def _persist_state(self, force: bool = True) -> None:
        signature = self._state_signature()
        now = time.monotonic()
        if (
            not force
            and signature == self._persist_signature
            and now - self._last_persist < PERSIST_MIN_INTERVAL
        ):
            return
        state = {
            "session_date": self.session_date,
            "has_run": self._has_run,
            "day_realized": round(self.day_realized, 2),
            "trades_today": self.trades_today,
            "consecutive_losses": self.consecutive_losses,
            "day_start_equity": round(self.day_start_equity, 2),
            "equity": round(self.equity, 2),
            "last_exit_ts": self.execution.last_exit_ts,
            "position": self.execution.position_dict(),
            "status": self.status,
            "emergency": self.risk.emergency,
            "emergency_reason": self.risk.emergency_reason,
            "emergency_ts": self.risk.emergency_ts,
            "daily_brake": self.risk.daily_brake,
            "daily_brake_reason": self.risk.daily_brake_reason,
            "prop_floor": self.risk.prop_floor,
            "prop_peak": round(self.risk.prop_peak, 2),
            "prop_best_day_pnl": round(self.risk.prop_best_day_pnl, 2),
            "prop_failed": self.risk.prop_failed,
            "prop_failed_reason": self.risk.prop_failed_reason,
            "prop_day": self.risk.prop_day,
            "prop_last_balance": round(self.risk.prop_last_balance, 2),
            "prop_day_start_balance": round(self.risk.prop_day_start_balance, 2),
        }
        try:
            self.store.set_kv("engine_state", state)
        except Exception:
            return
        self._persist_signature = signature
        self._last_persist = now

    # ----------------------------------------------------------------- pub/sub
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=8)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def _broadcast(self, force: bool | None = None) -> None:
        if force is None:
            force = self._broadcast_force
            self._broadcast_force = True
        if not self._subs:
            return
        now = time.monotonic()
        if not force and now - self._last_broadcast < BROADCAST_MIN_INTERVAL:
            return
        self._last_broadcast = now
        payload = {"type": "snapshot", "data": self.snapshot()}
        for q in list(self._subs):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                # Se descarta el snapshot viejo para no bloquear el motor.
                try:
                    q.get_nowait()
                    q.put_nowait(payload)
                except Exception:
                    pass

    # --------------------------------------------------------------- timeline
    def _reset_timeline(self) -> None:
        """Olvida los hitos al cambiar de sesión o de proveedor de datos."""
        self._phase_history = {}
        self._session_smt = None
        self._session_retest = None
        self._session_markers = []

    def _remember(self, assess: Assess) -> None:
        """Conserva lo que ya ocurrió en la sesión.

        ``ORBStrategy.evaluate`` parte de cero en cada vela. Cuando el setup
        expira, retorna antes de la fase SMT y las tarjetas retroceden a
        "esperando". Aquí se conservan los hitos: una fase confirmada no se
        degrada a pendiente y la SMT confirmada no se pierde cuando la
        divergencia deja de ser reciente.
        """
        if assess.smt:
            self._session_smt = assess.smt
        if assess.retest:
            self._session_retest = assess.retest
        self._remember_markers(assess.markers)
        for phase in assess.phases:
            key = phase.get("key")
            if not key:
                continue
            status = phase.get("status")
            previous = self._phase_history.get(key)
            if previous is not None:
                previous_status = previous.get("status")
                # La SMT y la entrada, una vez confirmadas, son un hecho de la
                # sesión: no se reescriben como pendientes ni como caducadas.
                if (
                    key in ("smt", "entry")
                    and previous_status == "confirmed"
                    and status != "confirmed"
                ):
                    continue
                if status in ("pending", "waiting") and previous_status not in (
                    "pending",
                    "waiting",
                ):
                    continue
            self._phase_history[key] = dict(phase)

    def _remember_markers(self, markers: list[dict]) -> None:
        known = {
            (marker.get("type"), marker.get("ts"), marker.get("direction"))
            for marker in self._session_markers
        }
        for marker in markers:
            key = (marker.get("type"), marker.get("ts"), marker.get("direction"))
            if key in known:
                continue
            self._session_markers.append(dict(marker))
            known.add(key)

    def _timeline_phases(self) -> list[dict]:
        if not self._phase_history:
            return [dict(phase) for phase in self.assess.phases]
        phases = []
        for key, label in PHASE_ORDER:
            phase = self._phase_history.get(key)
            if phase is None:
                phase = {
                    "key": key,
                    "label": label,
                    "status": "waiting" if key == "management" else "pending",
                    "detail": "",
                    "ts": None,
                }
            phases.append(dict(phase))
        return phases

    def _phases_for_position(self, position: dict) -> list[dict]:
        """Fases del setup ejecutado, congeladas al entrar.

        Mientras hay posición no se muestra el estado recalculado del día (que ya
        habrá expirado): se muestra la secuencia que produjo la operación.
        """
        if self._entry_phases and self._entry_signal_id == position.get("signal_id"):
            phases = [dict(p) for p in self._entry_phases]
        else:
            meta = position.get("meta") or {}
            signal_type = position.get("signal_type") or "ORB"
            phases = _pending_phases()
            detail = {
                "session": f"Sesión del {et_date_str(position['entry_ts'])}",
                "opening_range": (
                    f"H {meta.get('orb_high')} · L {meta.get('orb_low')} · Mid {meta.get('orb_mid')}"
                    if meta.get("orb_high") is not None
                    else "Opening Range confirmado"
                ),
                "breakout": "Ruptura confirmada según la señal",
                "smt": "Confirmada" if "SMT" in signal_type else "Desactivada en la señal",
                "retest": "Confirmado" if "Retest" in signal_type else "Entrada directa",
                "entry": f"{position.get('direction')} {position.get('qty')} @ {position.get('entry_price')}",
                "management": "Posición abierta",
            }
            stamps = {
                "session": meta.get("breakout_ts"),
                "opening_range": meta.get("breakout_ts"),
                "breakout": meta.get("breakout_ts"),
                "smt": meta.get("retest_ts"),
                "retest": meta.get("retest_ts"),
                "entry": position.get("entry_ts"),
                "management": position.get("entry_ts"),
            }
            for phase in phases:
                phase["detail"] = detail.get(phase["key"], "")
                phase["ts"] = stamps.get(phase["key"])
                phase["status"] = "confirmed" if phase["key"] != "management" else "in_progress"
        for phase in phases:
            if phase["key"] == "management":
                phase.update(
                    status="in_progress",
                    detail=f"Posición abierta {position['qty']} contratos · P&L {position['unrealized']:+.2f} USD",
                    ts=position["entry_ts"],
                )
        return phases

    # ---------------------------------------------------------------- snapshot
    def quote(self, symbol: str) -> dict:
        bars = {"MNQ": self.mnq, "NQ": self.nq, "ES": self.es}[symbol]
        if not bars:
            return {
                "symbol": symbol,
                "last": 0.0,
                "change": 0.0,
                "change_pct": 0.0,
                "ts": None,
                "volume": 0,
            }
        first = bars[0].open
        last_bar = bars[-1]
        last = last_bar.close
        return {
            "symbol": symbol,
            "last": round(last, 2),
            "change": round(last - first, 2),
            "change_pct": round((last - first) / first * 100, 3) if first else 0.0,
            "ts": last_bar.ts,
            "volume": round(sum(b.volume for b in bars)),
        }

    def stats(self) -> dict:
        return self.stats_for_filters({}, "all")

    def stats_for_filters(self, filters: dict[str, Any], cache_key: str) -> dict:
        """Estadísticas cacheadas por versión de datos, capital y filtro."""
        capital = self.settings.risk.initial_capital
        key = (self.store.trades_version(), capital, cache_key)
        cached = self._stats_cache.get(key)
        if cached is None:
            trades = self.store.stats_trades(filters)
            cached = compute_stats(trades, capital)
            if len(self._stats_cache) >= 16:
                self._stats_cache.clear()
            self._stats_cache[key] = cached
        return cached

    def montecarlo_sessions(
        self, filters: dict[str, Any], cache_key: str
    ) -> tuple[list[list[float]], int]:
        """Series de R por sesión cacheadas por versión de datos y filtro."""
        key = (self.store.trades_version(), cache_key)
        cached = self._montecarlo_cache.get(key)
        if cached is None:
            rows = self.store.montecarlo_trades(filters)
            cached = (session_r_series(rows), len(rows))
            if len(self._montecarlo_cache) >= 8:
                self._montecarlo_cache.clear()
            self._montecarlo_cache[key] = cached
        return cached

    @staticmethod
    def _config_file_sha256() -> str | None:
        try:
            return hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()
        except OSError:
            return None

    def paper_current(self) -> dict:
        """Métricas del paper atribuidas exactamente a la config viva.

        La identidad es el SHA-256 del archivo de configuración, guardado en el
        meta de cada operación nueva. Las operaciones de perfiles anteriores no
        tienen ese hash y nunca se suman a esta tarjeta.
        """
        sha = self.config_sha256
        capital = self.settings.risk.initial_capital
        key = (self.store.trades_version(), sha or "", capital)
        cached = self._paper_cache.get(key)
        if cached is None:
            current = self.store.paper_trades_for_config(sha) if sha else []
            cached = {
                "config_sha256": sha,
                "trades": len(current),
                "stats": compute_stats(current, capital),
            }
            if len(self._paper_cache) >= 8:
                self._paper_cache.clear()
            self._paper_cache[key] = cached
        return cached

    def historical_series_data(self) -> dict[str, Any]:
        """Serie histórica cacheada por versión de datos y costes de ejecución."""
        execution = self.settings.execution
        key = (
            self.store.trades_version(),
            float(execution.tick_size),
            float(execution.tick_value),
            float(execution.point_value),
            int(execution.slippage_ticks),
        )
        cached = self._historical_cache.get(key)
        if cached is None:
            cached = historical_series(self.store.historical_trades(), self.settings)
            if len(self._historical_cache) >= 8:
                self._historical_cache.clear()
            self._historical_cache[key] = cached
        return cached

    def _blocked_reason(self) -> str | None:
        if self.risk.emergency:
            return f"Parada de emergencia: {self.risk.emergency_reason}"
        if self.risk.daily_brake:
            return self.risk.daily_brake_reason or "Límite de pérdida diaria alcanzado"
        if self.risk.prop_failed:
            return f"Cuenta de prop firm fallida: {self.risk.prop_failed_reason}"
        if self.status == "paused":
            return "Motor pausado"
        if self.status == "stopped":
            return "Motor detenido"
        if self.trades_today >= self.settings.risk.max_trades_per_day:
            return "Máximo de operaciones diarias alcanzado"
        position = self.execution.position
        unrealized = (
            position.unrealized(self.last_price, self.settings.execution.point_value)
            if position and self.last_price
            else 0.0
        )
        if self.risk.daily_loss_hit(self.day_realized + unrealized, self.day_start_equity):
            return "Límite de pérdida diaria alcanzado"
        if self.settings.prop.enabled:
            now_ts = self.last_tick_ts or int(time.time())
            if self.risk.in_news_window(now_ts):
                return "Ventana de noticias activa"
            limit = self.risk.prop_consistency_limit()
            if limit > 0 and self.day_realized >= limit:
                return "Regla de consistencia: mejor día alcanzado"
        if self.execution.position:
            return "Posición abierta; esperando gestión"
        return None

    def snapshot(self) -> dict[str, Any]:
        now_ms = int(time.time() * 1000)
        position = self.execution.position_dict(self.last_price) if self.execution.position else None
        unrealized = position["unrealized"] if position else 0.0
        equity_now = self.equity + unrealized
        open_drawdown = float(position.get("open_drawdown") or 0.0) if position else 0.0
        stats = self.stats()
        day_trades = list(self.store.list_trades({"date_from": _day_start_ts(self.last_tick_ts)}, limit=500)) if self.last_tick_ts else []
        day_stats = compute_stats(day_trades, self.settings.risk.initial_capital)
        feed = self.feed.describe() if self.feed else {
            "kind": "none",
            "label": "SIN CONEXIÓN",
            "quality": "offline",
            "connected": False,
            "detail": self.feed_error or "Sin proveedor de datos",
        }
        feed.update(
            {
                "last_bar_ts": self.last_tick_ts,
                "last_update_ms": int(self._last_received_wall * 1000) if self._last_received_wall else None,
                "stale": bool(self._last_received_wall and time.time() - self._last_received_wall > 20 and self.status == "running"),
                "delayed": False,
            }
        )
        phases = self._timeline_phases()
        if position:
            phases = self._phases_for_position(position)
        if not phases:
            # Motor detenido antes de procesar velas: se muestra el pipeline pendiente.
            phases = _pending_phases()
        markers = (
            list(self._session_markers)
            if self._session_markers
            else list(self.assess.markers)
        )
        for trade in day_trades[:12]:
            markers.append(
                {
                    "ts": trade["entry_ts"],
                    "price": trade["entry_price"],
                    "type": "trade_entry",
                    "direction": trade["direction"],
                    "label": f"Entrada {trade['direction']}",
                }
            )
            markers.append(
                {
                    "ts": trade["exit_ts"],
                    "price": trade["exit_price"],
                    "type": "trade_exit",
                    "direction": trade["direction"],
                    "label": f"Salida {'TP' if trade['pnl'] > 0 else 'SL'}",
                }
            )
        markers.sort(key=lambda m: m["ts"])
        risk_cfg = self.settings.risk
        strategy_cfg = effective_settings(self.settings).strategy
        daily_pnl = self.day_realized + unrealized
        daily_loss_limit = self.risk.daily_loss_limit(self.day_start_equity)
        daily_loss_remaining = self.risk.daily_loss_remaining(daily_pnl, self.day_start_equity)
        daily_loss_hit = self.risk.daily_loss_hit(daily_pnl, self.day_start_equity)
        vol_scale = self._vol_scale()
        session = {
            "date": self.session_date,
            "or_start": self.settings.orb.start,
            "or_end": self.settings.orb.end,
            "timezone": self.settings.orb.timezone,
            "trade_window_start": risk_cfg.trade_window_start,
            "trade_window_end": risk_cfg.trade_window_end,
            "close_time": risk_cfg.session_close_time,
        }
        return {
            "server_time": now_ms,
            "status": self.status,
            "has_run": self._has_run or self.status in ("running", "paused") or self.session_date is not None,
            "mode": self.settings.mode,
            "instrument": self.settings.instrument,
            "reference_symbol": self.settings.reference_symbol,
            "comparison_symbol": self.settings.comparison_symbol,
            "data": feed,
            "session": session,
            "quotes": {s: self.quote(s) for s in ("MNQ", "NQ", "ES")},
            "opening_range": self.assess.opening_range,
            "assessment": {
                "phases": phases,
                "breakout": self.assess.breakout,
                "smt": self.assess.smt or self._session_smt,
                "retest": self.assess.retest or self._session_retest,
                "reject": None if position else self.assess.reject,
                "signal": self.assess.signal.as_dict() if self.assess.signal else None,
                "reference_level": self.assess.reference_level,
                "atr": self.assess.atr,
            },
            "position": position,
            "orders": self.execution.orders_snapshot(),
            "broker": self.broker_status(),
            "risk": {
                "equity": round(equity_now, 2),
                "day_start_equity": round(self.day_start_equity, 2),
                "daily_pnl": round(daily_pnl, 2),
                "daily_pnl_pct": round(daily_pnl / self.day_start_equity * 100, 2) if self.day_start_equity else 0.0,
                "open_pnl": round(unrealized, 2),
                "cum_pnl": round(equity_now - self.settings.risk.initial_capital, 2),
                "risk_per_trade_pct": risk_cfg.risk_per_trade_pct,
                "risk_open_pct": self.risk.open_risk_pct(self.execution.open_risk(), equity_now),
                "risk_open_amount": round(self.execution.open_risk(), 2),
                "trades_today": self.trades_today,
                "max_trades_per_day": risk_cfg.max_trades_per_day,
                "daily_loss_limit": round(daily_loss_limit, 2),
                "daily_loss_remaining": round(daily_loss_remaining, 2),
                "daily_loss_hit": daily_loss_hit,
                "daily_brake": self.risk.daily_brake,
                "daily_brake_reason": self.risk.daily_brake_reason or None,
                "daily_profit_limit": self.risk.daily_profit_limit(),
                "max_daily_loss_pct": risk_cfg.max_daily_loss_pct,
                "vol_sizing_enabled": risk_cfg.vol_sizing_enabled,
                "vol_scale": round(vol_scale, 3),
                "prop": self.risk.prop_status(day_pnl=daily_pnl),
                "max_drawdown_pct": stats.get("max_drawdown_pct", 0.0),
                "open_drawdown": round(open_drawdown, 2),
                "open_drawdown_pct": round(open_drawdown / equity_now * 100, 2) if equity_now else 0.0,
                "max_open_drawdown": stats.get("max_open_drawdown", 0.0),
                "emergency": self.risk.emergency,
                "emergency_reason": self.risk.emergency_reason or None,
                "blocked_reason": self._blocked_reason(),
                "initial_capital": self.settings.risk.initial_capital,
            },
            "stats": stats,
            "historical_series": self.historical_series_data(),
            "config_sha256": self.config_sha256,
            "config_broken": self.config_broken,
            "paper_current": self.paper_current(),
            "day_stats": day_stats,
            "recent_trades": self.store.list_trades(limit=6),
            "ambiguous_bars": {
                "count": self.execution.ambiguous_count,
                "recent": self.execution.ambiguous_bars[-10:],
            },
            "events": self.store.list_events(limit=40),
            "chart": {
                "bars": [b.as_dict() for b in self.mnq],
                "nq": [{"t": b.ts, "c": round(b.close, 2)} for b in self.nq],
                "es": [{"t": b.ts, "c": round(b.close, 2)} for b in self.es],
                "markers": markers,
                "smt": self.assess.smt or self._session_smt,
            },
            "config": {
                "confirm_tf": strategy_cfg.confirm_tf,
                "entry_reference": strategy_cfg.entry_reference,
                "or_retracement_pct": strategy_cfg.or_retracement_pct,
                "retr33_enabled": strategy_cfg.retr33_enabled,
                "use_smt": strategy_cfg.use_smt,
                "sl_mode": strategy_cfg.sl_mode,
                "tp_rr": strategy_cfg.tp_rr,
                "risk_per_trade_pct": risk_cfg.risk_per_trade_pct,
                "daily_loss_limit": round(daily_loss_limit, 2),
                "vol_sizing_enabled": risk_cfg.vol_sizing_enabled,
                "prop_profile": self.settings.prop.profile if self.settings.prop.enabled else None,
                "max_trades_per_day": risk_cfg.max_trades_per_day,
                "tick_size": self.settings.execution.tick_size,
                "tick_value": self.settings.execution.tick_value,
                "point_value": self.settings.execution.point_value,
                "provider": self.settings.feed.provider,
                "replay_speed": self.settings.feed.replay_speed,
                "broker": self.settings.live.broker,
                "live_enabled": self.settings.live.live_enabled,
            },
            "settings": self.settings.model_dump(),
        }


def _pending_phases() -> list[dict]:
    return [
        {
            "key": key,
            "label": label,
            "status": "waiting" if key == "management" else "pending",
            "detail": "Esperando datos de mercado",
            "ts": None,
        }
        for key, label in PHASE_ORDER
    ]


def _day_start_ts(ts: int | None) -> int:
    if not ts:
        return 0
    d = local_dt(ts)
    return int(d.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
