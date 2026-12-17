import math
import time
from datetime import datetime

import requests


ASSETS = {
    "BTC": {"id": "bitcoin", "name": "Bitcoin", "color": "#fbbf24", "fallback": 3_700_000.0},
    "ETH": {"id": "ethereum", "name": "Ethereum", "color": "#22d3ee", "fallback": 135_000.0},
    "SOL": {"id": "solana", "name": "Solana", "color": "#34d399", "fallback": 13_000.0},
}

API_URL = "https://api.coingecko.com/api/v3/coins/markets"
CACHE_SECONDS = 60
cache = {"expires": 0.0, "data": None}


def fallback_history(symbol, price):
    number = sum(ord(letter) for letter in symbol)
    history = []
    for index in range(168):
        wave = 0.025 * math.sin((index + number) / 10)
        wave += 0.012 * math.cos((index + number) / 5)
        history.append(round(price * (1 + wave), 2))
    history[-1] = price
    return history


def fallback_data(message=""):
    assets = []
    for symbol, meta in ASSETS.items():
        price = meta["fallback"]
        history = fallback_history(symbol, price)
        change = (history[-1] / history[-25] - 1) * 100
        assets.append({
            "symbol": symbol,
            "name": meta["name"],
            "color": meta["color"],
            "price": price,
            "change_24h": change,
            "high_24h": max(history[-24:]),
            "low_24h": min(history[-24:]),
            "volume_24h": 0,
            "history": history,
        })
    return {
        "assets": assets,
        "is_live": False,
        "source": "Учебный резерв",
        "updated_at": datetime.now().strftime("%H:%M:%S"),
        "message": message or "Не удалось связаться с CoinGecko. Показаны учебные цены, сделки остаются виртуальными.",
    }


def get_prices(force=False):
    now = time.monotonic()
    if not force and cache["data"] is not None and now < cache["expires"]:
        return cache["data"]

    try:
        response = requests.get(
            API_URL,
            params={
                "vs_currency": "rub",
                "ids": ",".join(meta["id"] for meta in ASSETS.values()),
                "sparkline": "true",
                "price_change_percentage": "24h",
            },
            timeout=10,
        )
        response.raise_for_status()
        rows = response.json()
        by_id = {row["id"]: row for row in rows}
        assets = []

        for symbol, meta in ASSETS.items():
            row = by_id[meta["id"]]
            history = [
                value for value in row.get("sparkline_in_7d", {}).get("price", [])
                if value is not None
            ]
            if len(history) < 2:
                raise ValueError("API вернул недостаточно точек для графика")
            current_price = float(row["current_price"])
            # приводим историю к текущей цене
            history_scale = current_price / history[-1]
            history = [value * history_scale for value in history]
            assets.append({
                "symbol": symbol,
                "name": meta["name"],
                "color": meta["color"],
                "price": current_price,
                "change_24h": float(row.get("price_change_percentage_24h") or 0),
                "high_24h": float(row.get("high_24h") or row["current_price"]),
                "low_24h": float(row.get("low_24h") or row["current_price"]),
                "volume_24h": float(row.get("total_volume") or 0),
                "history": history,
            })

        data = {
            "assets": assets,
            "is_live": True,
            "source": "CoinGecko API",
            "updated_at": datetime.now().strftime("%H:%M:%S"),
            "message": "Котировки получены из CoinGecko. Торговля виртуальная, без реальных денег.",
        }
    except (requests.RequestException, ValueError, KeyError, TypeError):
        data = fallback_data()

    cache["data"] = data
    cache["expires"] = now + CACHE_SECONDS
    return data


def find_coin(market_data, symbol):
    for asset in market_data["assets"]:
        if asset["symbol"] == symbol:
            return asset
    return None
