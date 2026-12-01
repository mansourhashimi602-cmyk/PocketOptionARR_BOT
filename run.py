import asyncio
import argparse

from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync
from BinaryOptionsToolsV2.tracing import start_logs

from bot.config import BotConfig
from bot.price_tracker import PriceTracker
from bot.strategy import GapStrategy, Signal
from bot.trader import Trader
from bot.stats import TradeLogger


async def run_bot(ssid: str, cfg: BotConfig):
    """Connect, stream prices, and monitor gap signals."""
    cfg.validate()
    if cfg.log_level:
        start_logs(cfg.log_dir, cfg.log_level, terminal=cfg.log_to_terminal)

    api = PocketOptionAsync(ssid)
    await asyncio.sleep(5)

    balance = await api.balance()
    print(f"[*] Connected — Balance: {balance}")
    print(f"\n{'=' * 55}\n  PocketOption Gap Bot\n{cfg.summary()}\n{'=' * 55}\n")

    tracker = PriceTracker()
    strategy = GapStrategy(cfg.gap_threshold)
    logger = TradeLogger(cfg.results_file)
    trader = Trader(
        api,
        otc_asset=cfg.otc_asset,
        amount=cfg.amount,
        duration=cfg.duration,
        cooldown=cfg.cooldown,
        logger=logger,
        live_trading=cfg.live_trading,
        max_trades_per_day=cfg.max_trades_per_day,
        max_consecutive_losses=cfg.max_consecutive_losses,
    )

    async def trade_loop():
        await tracker.wait_for_prices(cfg.real_asset, cfg.otc_asset)
        print("[*] Both price feeds are active. Monitoring...")

        while True:
            real = tracker.get(cfg.real_asset)
            otc = tracker.get(cfg.otc_asset)
            if real is None or otc is None:
                await asyncio.sleep(0.5)
                continue

            signal = strategy.evaluate(real, otc)
            tag = " <<< SIGNAL" if signal.signal is not Signal.NONE else ""
            print(
                f"{cfg.real_asset}: {real:.5f} | {cfg.otc_asset}: {otc:.5f} "
                f"| Gap: {signal.gap:+.5f}{tag}",
                end="\r",
            )
            await trader.execute(signal)
            await asyncio.sleep(0.25)

    await asyncio.gather(
        tracker.watch(api, cfg.real_asset),
        tracker.watch(api, cfg.otc_asset),
        trade_loop(),
    )


def parse_args():
    p = argparse.ArgumentParser(description="PocketOption Gap Arbitrage Bot")
    p.add_argument("--ssid", default="", help="Pocket Option session ID")
    p.add_argument("--threshold", type=float)
    p.add_argument("--amount", type=float)
    p.add_argument("--duration", type=int)
    p.add_argument("--cooldown", type=float)
    p.add_argument("--results")
    p.add_argument("--log-level")
    p.add_argument("--max-trades-per-day", type=int, default=20)
    p.add_argument("--max-consecutive-losses", type=int, default=3)
    p.add_argument(
        "--live", action="store_true",
        help="Enable real-money order placement. Omit for signal-only safe mode.",
    )
    return p.parse_args()


def main():
    args = parse_args()
    cfg = BotConfig()
    for arg, field in (
        ("threshold", "gap_threshold"),
        ("amount", "amount"),
        ("duration", "duration"),
        ("cooldown", "cooldown"),
        ("results", "results_file"),
        ("log_level", "log_level"),
    ):
        value = getattr(args, arg)
        if value is not None:
            setattr(cfg, field, value)

    cfg.max_trades_per_day = args.max_trades_per_day
    cfg.max_consecutive_losses = args.max_consecutive_losses
    cfg.live_trading = args.live

    ssid = args.ssid or input("Enter Pocket Option SSID: ").strip()
    if not ssid:
        raise SystemExit("SSID is required.")
    if cfg.live_trading:
        print("\nWARNING: LIVE MODE ENABLED. Real-money orders may be placed.\n")
        confirm = input('Type "I UNDERSTAND" to continue: ').strip()
        if confirm != "I UNDERSTAND":
            raise SystemExit("Live mode cancelled.")
    asyncio.run(run_bot(ssid, cfg))


if __name__ == "__main__":
    main()
