from bot.config import BotConfig
from bot.strategy import GapStrategy, Signal


def test_default_configuration_is_safe():
    cfg = BotConfig()
    cfg.validate()
    assert cfg.live_trading is False
    assert cfg.max_trades_per_day == 20
    assert cfg.max_consecutive_losses == 3


def test_config_rejects_zero_stake():
    cfg = BotConfig(amount=0)
    try:
        cfg.validate()
    except ValueError:
        return
    raise AssertionError("zero stake should be rejected")


def test_gap_strategy_call_put_and_wait():
    strategy = GapStrategy(0.001)
    assert strategy.evaluate(1.102, 1.100).signal is Signal.CALL
    assert strategy.evaluate(1.099, 1.101).signal is Signal.PUT
    assert strategy.evaluate(1.1005, 1.100).signal is Signal.NONE
