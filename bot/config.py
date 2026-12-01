from dataclasses import dataclass


@dataclass
class BotConfig:
    """Runtime configuration. Safe mode is the default."""

    real_asset: str = "EURUSD"
    otc_asset: str = "EURUSD_otc"

    # Strategy
    gap_threshold: float = 0.00150
    cooldown: float = 60.0

    # Risk controls
    amount: float = 1.0
    duration: int = 60
    max_trades_per_day: int = 20
    max_consecutive_losses: int = 3
    max_trade_amount: float = 5.0
    live_trading: bool = False  # Must be explicitly enabled from CLI.

    # Logging
    log_level: str = "INFO"
    log_to_terminal: bool = True
    log_dir: str = "."
    results_file: str = "trade_results.csv"

    def validate(self) -> None:
        if self.gap_threshold <= 0:
            raise ValueError("threshold must be greater than zero")
        if self.amount <= 0 or self.amount > self.max_trade_amount:
            raise ValueError(f"amount must be between 0 and {self.max_trade_amount}")
        if self.duration <= 0:
            raise ValueError("duration must be greater than zero")
        if self.cooldown < 0:
            raise ValueError("cooldown cannot be negative")
        if self.max_trades_per_day < 1:
            raise ValueError("max_trades_per_day must be at least 1")
        if self.max_consecutive_losses < 1:
            raise ValueError("max_consecutive_losses must be at least 1")

    def summary(self) -> str:
        mode = "LIVE (real orders enabled)" if self.live_trading else "SAFE / SIGNAL-ONLY"
        return (
            f"  Mode       : {mode}\n"
            f"  Pair       : {self.real_asset} vs {self.otc_asset}\n"
            f"  Threshold  : ±{self.gap_threshold}\n"
            f"  Amount     : ${self.amount}\n"
            f"  Duration   : {self.duration}s\n"
            f"  Cooldown   : {self.cooldown}s\n"
            f"  Daily cap  : {self.max_trades_per_day} trades\n"
            f"  Loss stop  : {self.max_consecutive_losses} consecutive losses\n"
            f"  Results CSV: {self.results_file}"
        )
