from flask import Flask, render_template_string

import numpy as np
import pandas as pd


app = Flask(__name__)

# Начальное состояние симулятора (пока хранится в памяти программы).
cash = 100_000.0
prices = {"BTC": 6_000_000.0, "ETH": 300_000.0}
portfolio = {"BTC": 0.0, "ETH": 0.0}
trade_history = pd.DataFrame(
    columns=["Действие", "Актив", "Количество", "Цена"]
)


PAGE = """
<!doctype html>
<html lang="ru">
  <head>
    <meta charset="utf-8">
    <title>КриптоЛаб — симулятор биржи</title>
  </head>
  <body>
    <h1>КриптоЛаб</h1>
    <p>Учебный симулятор торговли криптовалютой на виртуальные средства.</p>
    <h2>Виртуальный баланс</h2>
    <p>Доступно: {{ cash }} ₽</p>
    <h2>Текущие цены</h2>
    <ul>
      {% for symbol, price in prices.items() %}
        <li>{{ symbol }}: {{ price }} ₽</li>
      {% endfor %}
    </ul>
  </body>
</html>
"""


@app.route("/")
def home():
    """Показывает главную страницу симулятора."""
    return render_template_string(PAGE, cash=round(cash, 2), prices=prices)


if __name__ == "__main__":
    # debug=True автоматически перезапускает сервер после изменений кода.
    app.run(debug=True)
