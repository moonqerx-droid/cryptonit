import math


def format_money(value):
    return f"{value:,.2f} ₽".replace(",", " ").replace(".", ",")


def format_number(value):
    return f"{value:.1f}".replace(".", ",")


def analyze_trades(trades):
    # комиссия входит в среднюю цену
    positions = {}
    closed_sales = []
    assets = {}

    # Идём от старой сделки к новой, чтобы правильно восстановить себестоимость.
    for trade in sorted(trades, key=lambda item: item["id"]):
        symbol = trade["symbol"]
        position = positions.setdefault(symbol, {"quantity": 0.0, "cost": 0.0})
        asset = assets.setdefault(symbol, {
            "symbol": symbol,
            "trade_count": 0,
            "buy_count": 0,
            "sell_count": 0,
            "turnover": 0.0,
            "fees": 0.0,
            "realized_result": 0.0,
        })
        asset["trade_count"] += 1
        asset["turnover"] += trade["total"]
        asset["fees"] += trade["fee"]
        quantity = trade["quantity"]

        if trade["side"] == "buy":
            asset["buy_count"] += 1
            position["quantity"] += quantity
            position["cost"] += trade["total"] + trade["fee"]
            continue

        asset["sell_count"] += 1

        owned = position["quantity"]
        if owned <= 0:
            continue
        quantity = min(quantity, owned)
        # Себестоимость проданной части равна средней стоимости одной монеты.
        average_cost = position["cost"] / owned
        cost_basis = average_cost * quantity
        proceeds = trade["total"] - trade["fee"]
        # Прибыль/убыток после продажи: фактическое зачисление минус себестоимость.
        result = proceeds - cost_basis
        asset["realized_result"] += result
        closed_sales.append({
            "id": trade["id"],
            "created_at": trade["created_at"],
            "symbol": symbol,
            "quantity": quantity,
            "cost_basis": cost_basis,
            "proceeds": proceeds,
            "result": result,
            "result_percent": result / cost_basis * 100 if cost_basis else 0.0,
        })
        position["quantity"] -= quantity
        position["cost"] -= cost_basis

    total_fees = sum(trade["fee"] for trade in trades)
    turnover = sum(trade["total"] for trade in trades)
    return {
        "total_fees": total_fees,
        "turnover": turnover,
        "average_trade": turnover / len(trades) if trades else 0.0,
        "realized_result": sum(sale["result"] for sale in closed_sales),
        "closed_sales": list(reversed(closed_sales)),
        "asset_stats": sorted(assets.values(), key=lambda item: item["symbol"]),
        "buy_count": sum(trade["side"] == "buy" for trade in trades),
        "sell_count": sum(trade["side"] == "sell" for trade in trades),
    }


def portfolio_notes(portfolio, trade_analysis):
    equity = portfolio["equity"]
    positions = portfolio["positions"]
    largest = max(positions, key=lambda item: item["value"], default=None)
    largest_share = largest["value"] / equity * 100 if largest and equity else 0.0
    cash_share = portfolio["cash"] / equity * 100 if equity else 0.0
    observations = []

    if trade_analysis["closed_sales"]:
        result = trade_analysis["realized_result"]
        observations.append({
            "kind": "good" if result >= 0 else "warning",
            "title": "Закрытые продажи",
            "text": (
                f"После всех комиссий завершённые продажи дали "
                f"{'прибыль' if result >= 0 else 'убыток'} "
                f"{format_money(abs(result))}. "
                "Это не включает изменение открытых позиций."
            ),
        })
    elif trade_analysis["buy_count"]:
        observations.append({
            "kind": "neutral",
            "title": "Продаж пока нет",
            "text": (
                "Результат пока зависит от текущих цен открытых позиций. "
                "Он станет окончательным только после продажи."
            ),
        })

    if largest:
        observations.append({
            "kind": "warning" if largest_share > 50 else "neutral",
            "title": "Зависимость от одного актива",
            "text": (
                f"{largest['symbol']} занимает {format_number(largest_share)}% "
                "всей стоимости счёта. "
                f"Денежная часть составляет {format_number(cash_share)}% "
                "и не меняется при колебании монет."
            ),
        })

    if trade_analysis["total_fees"]:
        observations.append({
            "kind": "neutral",
            "title": "Цена торговых действий",
            "text": (
                f"Комиссии составили {format_money(trade_analysis['total_fees'])} "
                f"при обороте {format_money(trade_analysis['turnover'])}. "
                "Каждая дополнительная покупка и продажа увеличивает эти расходы."
            ),
        })

    return {
        "largest_position": largest,
        "largest_share": largest_share,
        "cash_share": cash_share,
        "observations": observations,
    }


def make_scenario(portfolio, change_percent):
    if not math.isfinite(change_percent):
        raise ValueError("Введите конечное числовое значение.")
    if change_percent < -100:
        raise ValueError("Цена не может снизиться больше чем на 100 %.")
    difference = portfolio["assets_value"] * change_percent / 100
    return {
        "difference": difference,
        "future_equity": portfolio["equity"] + difference,
        "change_percent": change_percent,
    }
