import math

from database import INITIAL_BALANCE
from market import ASSETS


COMMISSION_RATE = 0.002  # комиссия 0,2 %


class TradeError(ValueError):
    pass


def make_trade(db, user_id, symbol, side, quantity, price):
    # with db отменяет изменения при ошибке
    if symbol not in ASSETS or side not in {"buy", "sell"}:
        raise TradeError("Неизвестный актив или тип сделки.")
    if not math.isfinite(quantity) or not math.isfinite(price) or quantity <= 0 or price <= 0:
        raise TradeError("Количество и цена должны быть положительными числами.")

    # Базовый расчёт сделки: цена умножается на количество, затем считается комиссия.
    quantity = round(quantity, 8)
    if quantity <= 0:
        raise TradeError("Количество должно быть не меньше 0,00000001.")
    total = quantity * price
    fee = total * COMMISSION_RATE

    with db:
        user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        position = db.execute(
            "SELECT * FROM portfolio WHERE user_id = ? AND symbol = ?",
            (user_id, symbol),
        ).fetchone()

        if side == "buy":
            # При покупке со счёта списывается стоимость монет и комиссия.
            required = total + fee
            if required > user["cash"] + 1e-8:
                raise TradeError("Недостаточно виртуальных рублей с учётом комиссии.")

            old_quantity = position["quantity"] if position else 0.0
            old_average = position["average_price"] if position else 0.0
            new_quantity = old_quantity + quantity
            average_price = (
                old_quantity * old_average + total + fee
            ) / new_quantity
            db.execute(
                "UPDATE users SET cash = cash - ? WHERE id = ?",
                (required, user_id),
            )
            if position:
                db.execute(
                    """UPDATE portfolio
                       SET quantity = ?, average_price = ?
                       WHERE user_id = ? AND symbol = ?""",
                    (new_quantity, average_price, user_id, symbol),
                )
            else:
                db.execute(
                    """INSERT INTO portfolio
                       (user_id, symbol, quantity, average_price)
                       VALUES (?, ?, ?, ?)""",
                    (user_id, symbol, new_quantity, average_price),
                )
        else:
            # При продаже пользователь получает сумму за вычетом комиссии.
            owned = position["quantity"] if position else 0.0
            if quantity > owned + 1e-8:
                raise TradeError("Нельзя продать больше монет, чем есть в портфеле.")
            quantity = min(quantity, owned)
            total = quantity * price
            fee = total * COMMISSION_RATE
            remaining = owned - quantity
            db.execute("UPDATE users SET cash = cash + ? WHERE id = ?", (total - fee, user_id))
            if remaining < 1e-8:
                db.execute(
                    "DELETE FROM portfolio WHERE user_id = ? AND symbol = ?",
                    (user_id, symbol),
                )
            else:
                db.execute(
                    "UPDATE portfolio SET quantity = ? WHERE user_id = ? AND symbol = ?",
                    (remaining, user_id, symbol),
                )

        cursor = db.execute(
            """INSERT INTO trades
               (user_id, symbol, side, quantity, price, total, fee)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, symbol, side, quantity, price, total, fee),
        )
        cash_after = db.execute(
            "SELECT cash FROM users WHERE id = ?", (user_id,)
        ).fetchone()["cash"]

    return {
        "id": cursor.lastrowid,
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
        "price": price,
        "total": total,
        "fee": fee,
        "cash_after": cash_after,
    }


def get_portfolio(db, user_id, assets):
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    rows = db.execute(
        "SELECT * FROM portfolio WHERE user_id = ? ORDER BY symbol", (user_id,)
    ).fetchall()
    prices = {asset["symbol"]: asset["price"] for asset in assets}
    positions = []

    for row in rows:
        current_price = prices[row["symbol"]]
        value = row["quantity"] * current_price
        unrealized = (current_price - row["average_price"]) * row["quantity"]
        positions.append({
            "symbol": row["symbol"],
            "name": ASSETS[row["symbol"]]["name"],
            "color": ASSETS[row["symbol"]]["color"],
            "quantity": row["quantity"],
            "average_price": row["average_price"],
            "current_price": current_price,
            "value": value,
            "unrealized": unrealized,
        })

    assets_value = sum(position["value"] for position in positions)
    equity = user["cash"] + assets_value
    profit = equity - INITIAL_BALANCE
    return {
        "cash": user["cash"],
        "positions": positions,
        "assets_value": assets_value,
        "equity": equity,
        "profit": profit,
        "profit_percent": profit / INITIAL_BALANCE * 100,
    }


def trade_history(db, user_id, symbol=None, side=None):
    query = "SELECT * FROM trades WHERE user_id = ?"
    parameters = [user_id]
    if symbol in ASSETS:
        query += " AND symbol = ?"
        parameters.append(symbol)
    if side in {"buy", "sell"}:
        query += " AND side = ?"
        parameters.append(side)
    query += " ORDER BY id DESC"
    return db.execute(query, parameters).fetchall()


def reset_account(db, user_id):
    with db:
        db.execute("UPDATE users SET cash = ? WHERE id = ?", (INITIAL_BALANCE, user_id))
        db.execute("DELETE FROM portfolio WHERE user_id = ?", (user_id,))
        db.execute("DELETE FROM trades WHERE user_id = ?", (user_id,))
