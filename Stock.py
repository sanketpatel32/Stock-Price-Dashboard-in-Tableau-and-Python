"""Refresh the daily price history used by Book1.twb."""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

OUTPUT = Path(__file__).with_name("MarksData.csv")
PRICES = ["Open", "High", "Low", "Close", "Volume"]
COLUMNS = [*PRICES, "Dividends", "Stock Splits"]


def export_history(history, output):
    if history.empty or not set(COLUMNS).issubset(history.columns):
        raise ValueError("Expected daily prices, volume, dividends and stock splits")
    if not isinstance(history.index, pd.DatetimeIndex) or history.index.hasnans:
        raise ValueError("Expected trading dates")
    data = history[COLUMNS].sort_index().apply(pd.to_numeric, errors="raise")
    # Use exchange-local dates, including action-only dates without market prices.
    data.index = data.index.strftime("%Y-%m-%d")
    if not data.index.is_unique:
        raise ValueError("Duplicate trading dates")
    if data.isin([float("inf"), float("-inf")]).any().any():
        raise ValueError("Non-finite history value")
    missing = data[PRICES].isna()
    action = data["Dividends"].fillna(0).ne(0) | data["Stock Splits"].fillna(0).ne(0)
    incomplete = missing.any(axis=1)
    action_only = missing.all(axis=1) & action
    if incomplete.all() or (incomplete & ~action_only).any():
        raise ValueError("Missing daily prices or volume")

    output = Path(output)
    with NamedTemporaryFile(dir=output.parent, suffix=".csv", delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        data.to_csv(pending, index_label="Date")
        pending.replace(output)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="NVDA")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".csv":
        parser.error("Choose a .csv output file")

    import yfinance as yf

    symbol = args.symbol.strip().upper()
    if not symbol:
        parser.error("Enter a ticker symbol")
    history = yf.Ticker(symbol).history(
        period="max", interval="1d", auto_adjust=True, actions=True
    )
    try:
        export_history(history, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not refresh {symbol}: {error}\n")
    print(f"Wrote {len(history)} daily rows for {symbol} to {args.output}")


if __name__ == "__main__":
    main()
