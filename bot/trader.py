from __future__ import annotations

import asyncio
from datetime import date
from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync
from bot.strategy import GapSignal, Signal
from bot.stats import TradeLogger


class Trader:
    """Executes only when explicitly enabled; otherwise emits paper signals."""

    def __init__(
        self,
        api: PocketOptionAsync,
        otc_asset: str,
        amount: float,
        duration: int,
        cooldown: float,
        logger: TradeLogger,
        *,
        live_trading: bool = False,
        max_trades_per_day: int = 20,
        max_consecutive_losses: int = 3,
    ):
        self._api = api
        self._otc_asset = otc_asset
        self._amount = amount
        self._duration = duration
        self._cooldown = cooldown
        self._logger = logger
        self._live_trading = live_trading
        self._max_trades_per_day = max_trades_per_day
        self._max_consecutive_losses = max_consecutive_losses
        self._last_trade_time = 0.0
        self._trade_day = date.today()
        self._trades_today = 0
        self._consecutive_losses = 0
        self._pending: set[asyncio.Task] = set()

    def _now(self) -> float:
        return asyncio.get_running_loop().time()

    def _reset_day_if_needed(self) -> None:
        today = date.today()
        if today != self._trade_day:
            self._trade_day = today
            self._trades_today = 0
            self._consecutive_losses = 0

    @property
    def on_cooldown(self) -> bool:
        return (self._now() - self._last_trade_time) < self._cooldown

    async def execute(self, signal: GapSignal) -> None:
        if signal.signal is Signal.NONE:
            return

        self._reset_day_if_needed()
        if self.on_cooldown:
            return
        if self._trades_today >= self._max_trades_per_day:
            print("\n[SAFETY] Daily trade limit reached; no more entries today.")
            return
        if self._consecutive_losses >= self._max_consecutive_losses:
            print("\n[SAFETY] Consecutive-loss circuit breaker active; entries paused.")
            return

        direction = signal.signal.value
        if not self._live_trading:
            print(
                f"\n[PAPER SIGNAL] {direction} | gap={signal.gap:+.5f} "
                f"| amount=${self._amount:.2f} | no order was sent"
            )
            self._last_trade_time = self._now()
            return

        self._last_trade_time = self._now()
        try:
            if signal.signal is Signal.CALL:
                trade_id, _ = await self._api.buy(
                    asset=self._otc_asset, amount=self._amount,
                    time=self._duration, check_win=False,
                )
            else:
                trade_id, _ = await self._api.sell(
                    asset=self._otc_asset, amount=self._amount,
                    time=self._duration, check_win=False,
                )

            self._trades_today += 1
            print(f"\n[TRADE] {direction} | gap {signal.gap:+.5f} | ID {trade_id}")
            task = asyncio.create_task(self._track_result(trade_id, signal))
            self._pending.add(task)
            task.add_done_callback(self._pending.discard)
        except Exception as exc:
            print(f"\n[ERR] Failed {direction}: {exc}")

    async def _track_result(self, trade_id: str, signal: GapSignal) -> None:
        try:
            result = await self._api.check_win(trade_id)
            outcome = str(result.get("result", "unknown")).lower()
            if outcome == "win":
                self._consecutive_losses = 0
            elif outcome == "loss":
                self._consecutive_losses += 1

            print(f"\n[RESULT] {signal.signal.value} -> {outcome.upper()}")
            self._logger.record(
                trade_id=str(trade_id),
                direction=signal.signal.value,
                gap=signal.gap,
                real_price=signal.real_price,
                otc_price=signal.otc_price,
                outcome=outcome,
                amount=self._amount,
                duration=self._duration,
            )
        except Exception as exc:
            print(f"\n[ERR] Could not check result for {trade_id}: {exc}")
