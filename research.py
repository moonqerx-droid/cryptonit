from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
PERIODS = (30, 90, 365)


def price_history(days=365):
    if days not in PERIODS:
        days = 365
    market = pd.read_csv(
        ROOT / "data" / "crypto_market_data.csv", parse_dates=["date"]
    )
    return market.sort_values("date").tail(days).copy()


def research_stats(days=365):
    market = price_history(days)
    returns = market["daily_return_percent"].dropna().to_numpy()
    drawdown = (market["price_index"] / market["price_index"].cummax() - 1) * 100
    positive_days = int(np.sum(returns > 0))

    first_price = market["price_index"].iloc[0]
    last_price = market["price_index"].iloc[-1]

    return {
        "days": len(market),
        "date_start": market["date"].min().strftime("%d.%m.%Y"),
        "date_end": market["date"].max().strftime("%d.%m.%Y"),
        "price_change": (last_price / first_price - 1) * 100,
        "max_drawdown": float(drawdown.min()),
        "positive_days": positive_days,
        "negative_days": int(np.sum(returns < 0)),
        "counted_days": len(returns),
        "positive_share": positive_days / len(returns) * 100,
    }


def simulation_results():
    return pd.read_csv(
        ROOT / "data" / "crypto_simulation_results.csv"
    )


def simulation_stats():
    results = simulation_results()
    profits = results["profit_percent"]
    buy_hold = results["buy_and_hold_profit_percent"]

    return {
        "participants": len(results),
        "profitable": int((profits > 0).sum()),
        "losing": int((profits < 0).sum()),
        "profitable_share": (profits > 0).mean() * 100,
        "average_profit": profits.mean(),
        "median_profit": profits.median(),
        "profit_min": profits.min(),
        "profit_max": profits.max(),
        "buy_hold": buy_hold.mean(),
        "beat_buy_hold": int((profits > buy_hold).sum()),
        "average_trades": results["trades_count"].mean(),
    }
