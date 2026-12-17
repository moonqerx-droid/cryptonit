import database
from market import get_prices
from trading import make_trade


db = database.init_db()
user_id = db.execute(
    "SELECT id FROM users WHERE username = ?", ("demo",)
).fetchone()["id"]

trade_count = db.execute(
    "SELECT COUNT(*) FROM trades WHERE user_id = ?", (user_id,)
).fetchone()[0]
if trade_count:
    print("На демо-счёте уже есть история. Примеры не добавлены.")
else:
    prices = {
        asset["symbol"]: asset["price"]
        for asset in get_prices()["assets"]
    }
    make_trade(db, user_id, "BTC", "buy", 0.004, prices["BTC"])
    make_trade(db, user_id, "ETH", "buy", 0.08, prices["ETH"])
    make_trade(db, user_id, "SOL", "buy", 0.8, prices["SOL"])
    make_trade(db, user_id, "BTC", "sell", 0.001, prices["BTC"])
    print("В демо-счёт добавлены учебные сделки.")
