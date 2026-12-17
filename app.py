import csv
import io
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import charts
import database
import market
from database import get_db
from insights import analyze_trades, make_scenario, portfolio_notes
from learning import QUIZ_QUESTIONS, learning_progress, check_answers
from research import (
    PERIODS,
    price_history,
    research_stats,
    simulation_results,
    simulation_stats,
)
from trading import (
    COMMISSION_RATE,
    TradeError,
    make_trade,
    get_portfolio,
    trade_history,
    reset_account,
)


ROOT = Path(__file__).resolve().parent


def money(value):
    if round(value, 2) == 0:
        value = 0
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " ₽"


def coin(value):
    return f"{value:.8f}".rstrip("0").rstrip(".")


def percent(value, digits=2, signed=True):
    sign = "+" if signed else ""
    return f"{value:{sign}.{digits}f}%".replace(".", ",")


app = FastAPI(title="Cryptonit", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")
templates.env.filters["money"] = money
templates.env.filters["coin"] = coin
templates.env.filters["percent"] = percent


def get_demo_id():
    row = get_db().execute(
        "SELECT id FROM users WHERE username = ?", ("demo",)
    ).fetchone()
    return row["id"]


def show_page(request, template_name, **values):
    message = request.query_params.get("message", "")
    category = request.query_params.get("category", "success")
    messages = [(category, message)] if message else []
    context = {
        "request": request,
        "endpoint": request.scope["route"].name,
        "messages": messages,
        "asset_meta": market.ASSETS,
        "commission": COMMISSION_RATE * 100,
    }
    context.update(values)
    return templates.TemplateResponse(
        request=request, name=template_name, context=context
    )



@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    market_data = market.get_prices(
        force=request.query_params.get("refresh") == "1"
    )
    symbol = request.query_params.get("symbol", "BTC").upper()
    selected = market.find_coin(market_data, symbol)
    if selected is None:
        selected = market_data["assets"][0]

    db = get_db()
    account = get_portfolio(db, get_demo_id(), market_data["assets"])
    recent_trades = trade_history(db, get_demo_id())[:6]
    side = request.query_params.get("side", "buy")
    if side not in ("buy", "sell"):
        side = "buy"

    owned = 0.0
    for position in account["positions"]:
        if position["symbol"] == selected["symbol"]:
            owned = position["quantity"]

    if side == "buy":
        maximum = account["cash"] / (selected["price"] * (1 + COMMISSION_RATE))
    else:
        maximum = owned

    quick_amounts = []
    for share in (25, 50, 75, 100):
        quantity = int(maximum * share / 100 * 100_000_000) / 100_000_000
        quick_amounts.append((share, f"{quantity:.8f}"))

    amount_text = request.query_params.get("quantity", "")
    preview = None
    try:
        quantity = float(amount_text.replace(",", "."))
        if quantity > 0:
            total = quantity * selected["price"]
            fee = total * COMMISSION_RATE
            preview = {
                "total": total,
                "fee": fee,
                "grand_total": total + fee if side == "buy" else total - fee,
            }
    except ValueError:
        pass

    return show_page(
        request,
        "dashboard.html",
        market_data=market_data,
        assets=market_data["assets"],
        selected=selected,
        portfolio=account,
        recent_trades=recent_trades,
        side=side,
        amount_text=amount_text,
        preview=preview,
        quick_amounts=quick_amounts,
        owned=owned,
        return_to=(
            request.query_params.get("return_to", "")
            if request.query_params.get("return_to", "") in ("learn", "report")
            else ""
        ),
    )


@app.post("/trade")
def trade(
    request: Request,
    symbol: str = Form(),
    side: str = Form(),
    quantity: str = Form(),
    return_to: str = Form(default=""),
):
    symbol = symbol.upper()
    amount_text = quantity.replace(",", ".")
    category = "success"
    message = ""
    try:
        quantity = float(amount_text)
        market_data = market.get_prices()
        asset = market.find_coin(market_data, symbol)
        if asset is None:
            raise TradeError("Неизвестный актив.")
        result = make_trade(
            get_db(), get_demo_id(), symbol, side, quantity, asset["price"]
        )
        action = "Покупка" if side == "buy" else "Продажа"
        message = (
            f"{action} выполнена: {coin(result['quantity'])} {symbol}. "
            f"Комиссия: {money(result['fee'])}."
        )
    except TradeError as error:
        category = "error"
        message = str(error)
    except ValueError:
        category = "error"
        message = "Введите корректное количество монет."

    if return_to in ("learn", "report"):
        url = str(request.url_for(return_to))
    else:
        if side not in ("buy", "sell"):
            side = "buy"
        if symbol not in market.ASSETS:
            symbol = "BTC"
        url = f"/?symbol={symbol}&side={side}"
    url += "&" if "?" in url else "?"
    url += urlencode({"message": message, "category": category})
    return RedirectResponse(url, status_code=303)


@app.get("/learn", response_class=HTMLResponse)
def learn(request: Request):
    db = get_db()
    trades = trade_history(db, get_demo_id())
    state = learning_progress(trades)
    market_data = market.get_prices()
    account = get_portfolio(db, get_demo_id(), market_data["assets"])
    return show_page(
        request,
        "learn.html",
        learning=state,
        portfolio=account,
        market_data=market_data,
        quiz_questions=QUIZ_QUESTIONS,
        quiz=None,
    )


@app.post("/learn", response_class=HTMLResponse)
def submit_quiz(
    request: Request,
    commission: str = Form(default=""),
    cash: str = Form(default=""),
    diversification: str = Form(default=""),
):
    form = {
        "commission": commission,
        "cash": cash,
        "diversification": diversification,
    }
    db = get_db()
    trades = trade_history(db, get_demo_id())
    state = learning_progress(trades)
    market_data = market.get_prices()
    account = get_portfolio(db, get_demo_id(), market_data["assets"])
    return show_page(
        request,
        "learn.html",
        learning=state,
        portfolio=account,
        market_data=market_data,
        quiz_questions=QUIZ_QUESTIONS,
        quiz=check_answers(form),
    )


@app.get("/portfolio", response_class=HTMLResponse)
def portfolio(request: Request):
    market_data = market.get_prices()
    account = get_portfolio(get_db(), get_demo_id(), market_data["assets"])
    return show_page(request, "portfolio.html", portfolio=account, market_data=market_data)


@app.get("/report", response_class=HTMLResponse)
def report(request: Request):
    db = get_db()
    trades = trade_history(db, get_demo_id())
    state = learning_progress(trades)
    market_data = market.get_prices()
    account = get_portfolio(db, get_demo_id(), market_data["assets"])
    analysis = analyze_trades(trades)
    notes = portfolio_notes(account, analysis)
    return show_page(
        request,
        "report.html",
        learning=state,
        portfolio=account,
        trades=trades,
        trade_analysis=analysis,
        portfolio_insights=notes,
        total_fees=analysis["total_fees"],
        risk_loss=account["assets_value"] * 0.2,
    )


@app.get("/scenarios", response_class=HTMLResponse)
def scenarios(request: Request):
    market_data = market.get_prices()
    account = get_portfolio(get_db(), get_demo_id(), market_data["assets"])
    change_input = request.query_params.get("change", "-20")
    scenario = None
    positions = []
    error = None
    try:
        change = float(change_input.replace(",", "."))
        scenario = make_scenario(account, change)
        for position in account["positions"]:
            positions.append(
                {
                    "symbol": position["symbol"],
                    "name": position["name"],
                    "value": position["value"],
                    "future_value": position["value"] * (1 + change / 100),
                }
            )
    except ValueError as exception:
        error = str(exception) or "Введите корректный процент."
    return show_page(
        request,
        "scenarios.html",
        market_data=market_data,
        portfolio=account,
        change_input=change_input,
        account_scenario=scenario,
        scenario_positions=positions,
        error=error,
    )


@app.get("/history", response_class=HTMLResponse)
def history(request: Request):
    symbol = request.query_params.get("symbol", "").upper()
    side = request.query_params.get("side", "")
    trades = trade_history(get_db(), get_demo_id(), symbol or None, side or None)
    return show_page(
        request,
        "history.html",
        trades=trades,
        selected_symbol=symbol,
        selected_side=side,
    )


@app.get("/analytics", response_class=HTMLResponse)
def analytics(request: Request):
    try:
        days = int(request.query_params.get("days", "365"))
    except ValueError:
        days = 365
    if days not in PERIODS:
        days = 365
    return show_page(
        request,
        "analytics.html",
        stats=research_stats(days),
        simulation=simulation_stats(),
        periods=PERIODS,
    )


@app.get("/analytics/price.png")
def stats_chart(request: Request):
    try:
        days = int(request.query_params.get("days", "365"))
    except ValueError:
        days = 365
    history = price_history(days)
    return Response(
        content=charts.research_chart(history), media_type="image/png"
    )


@app.get("/analytics/simulation.png")
def simulation_chart():
    results = simulation_results()
    return Response(
        content=charts.simulation_chart(results), media_type="image/png"
    )


@app.get("/terminal/price/{symbol}.png")
def coin_chart(symbol: str):
    market_data = market.get_prices()
    asset = market.find_coin(market_data, symbol.upper())
    if asset is None:
        return Response("Актив не найден", status_code=404)
    return Response(content=charts.price_chart(asset), media_type="image/png")


@app.get("/export/trades.csv")
def export_trades():
    trades = trade_history(get_db(), get_demo_id())
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Дата", "Тип", "Актив", "Количество", "Цена RUB", "Сумма RUB", "Комиссия RUB"])
    for trade_row in trades:
        writer.writerow(
            [
                trade_row["created_at"],
                trade_row["side"],
                trade_row["symbol"],
                trade_row["quantity"],
                trade_row["price"],
                trade_row["total"],
                trade_row["fee"],
            ]
        )
    return Response(
        content="\ufeff" + output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=cryptonit_trades.csv"
        },
    )


@app.get("/reset/confirm", response_class=HTMLResponse)
def confirm_reset(request: Request):
    return show_page(request, "reset.html")


@app.post("/reset")
def reset():
    reset_account(get_db(), get_demo_id())
    return RedirectResponse("/learn", status_code=303)


@app.get("/api/prices")
def prices_api():
    data = market.get_prices()
    assets = []
    for asset in data["assets"]:
        item = asset.copy()
        item.pop("history", None)
        assets.append(item)
    return JSONResponse(
        {
            "source": data["source"],
            "is_live": data["is_live"],
            "updated_at": data["updated_at"],
            "assets": assets,
        }
    )


database.init_db()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=7110)

