# PocketOption Gap Arbitrage Bot — Safety Update

This repository monitors the EURUSD and EURUSD_otc price streams and calculates their price gap. A gap is only a strategy signal; it does **not** prove that a profitable correction will occur.

## Important limitations

- Binary options are high risk and can lose the full stake.
- A displayed signal or confidence score is not a guarantee of a win.
- This project uses an unofficial third-party connection library. It is not an official Pocket Option API integration, may stop working, and may conflict with platform terms.
- Never share your SSID/session token. Treat it like a password.
- The bot cannot guarantee profits. Test only with a demo account first.

## Install

Use Python 3.11 (recommended for compatibility with binary wheels), create a virtual environment, then install the dependency specified by the upstream BinaryOptionsTools V2 project. The upstream project currently documents its own wheel and compatibility requirements; check that project's release page rather than installing a random wheel.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Install the BinaryOptionsTools V2 wheel from its official release page:
https://github.com/ChipaDevTeam/BinaryOptionsTools-v2/releases

## Run safely (default)

```powershell
python run.py
```

The default is **signal-only mode**: the bot connects and prints paper signals but sends no trade orders.

## Real order mode (not recommended)

Real-money orders are disabled unless the operator explicitly passes `--live` and types the confirmation phrase. Start on a demo account and verify the installed library and platform rules first.

```powershell
python run.py --live
```

Risk controls include a daily trade-count cap (default 20), a consecutive-loss circuit breaker (default 3), a cooldown, and a maximum stake of $5 by default. These controls reduce some operational risks but do not prevent losses or guarantee a daily loss limit because payout and settlement details depend on the broker response.

## Configuration examples

```powershell
python run.py --threshold 0.0015 --amount 1 --duration 60 --cooldown 60
python run.py --max-trades-per-day 10 --max-consecutive-losses 2
```

Results are appended to `trade_results.csv`.

## License

See [LICENSE](LICENSE).
