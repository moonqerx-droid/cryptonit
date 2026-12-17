from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"


def load_data():
    market = pd.read_csv(DATA / "crypto_market_data.csv", parse_dates=["date"])
    traders = pd.read_csv(DATA / "crypto_simulation_results.csv")
    market = market.sort_values("date").reset_index(drop=True)
    market["drawdown_percent"] = (
        market["price_index"] / market["price_index"].cummax() - 1
    ) * 100
    return market, traders


def get_metrics(market, traders):
    returns = market["daily_return_percent"].dropna().to_numpy()
    profits = traders["profit_percent"].to_numpy()
    first_price = market["price_index"].iloc[0]
    last_price = market["price_index"].iloc[-1]
    buy_hold = traders["buy_and_hold_profit_percent"]

    return {
        "days": len(market),
        "traders": len(traders),
        "date_min": market["date"].min().date(),
        "date_max": market["date"].max().date(),
        "missing_returns": int(market["daily_return_percent"].isna().sum()),
        "price_change": (last_price / first_price - 1) * 100,
        "price_min": market["price_index"].min(),
        "price_max": market["price_index"].max(),
        "return_mean": float(np.mean(returns)),
        "return_std": float(np.std(returns, ddof=1)),
        "positive_days": int((returns > 0).sum()),
        "negative_days": int((returns < 0).sum()),
        "max_drawdown": market["drawdown_percent"].min(),
        "profitable": int((profits > 0).sum()),
        "losing": int((profits < 0).sum()),
        "profit_mean": float(np.mean(profits)),
        "profit_median": float(np.median(profits)),
        "profit_std": float(np.std(profits, ddof=1)),
        "q1": float(np.percentile(profits, 25)),
        "q3": float(np.percentile(profits, 75)),
        "profit_min": float(np.min(profits)),
        "profit_max": float(np.max(profits)),
        "buy_hold": float(buy_hold.iloc[0]),
        "beat_buy_hold": int((profits > buy_hold).sum()),
        "trades_mean": traders["trades_count"].mean(),
        "trades_min": traders["trades_count"].min(),
        "trades_max": traders["trades_count"].max(),
        "correlation": float(
            np.corrcoef(traders["trades_count"], profits)[0, 1]
        ),
    }


def make_summary(metrics):
    m = metrics
    return f"""АНАЛИЗ CRYPTONIT — УЧЕБНЫЕ СИНТЕТИЧЕСКИЕ ДАННЫЕ

Объём данных
- Рынок: {m['days']} дневных наблюдений, {m['date_min']} — {m['date_max']}.
- Симуляция: {m['traders']} виртуальных участников.
- Пропусков в daily_return_percent: {m['missing_returns']} (у первой даты нет предыдущего дня).

Условный ценовой ряд
- Изменение индекса: {m['price_change']:.2f}%.
- Минимум / максимум: {m['price_min']:.2f} / {m['price_max']:.2f}.
- Среднее дневное изменение: {m['return_mean']:.2f}%; волатильность: {m['return_std']:.2f}%.
- Положительных / отрицательных дней: {m['positive_days']} / {m['negative_days']}.
- Максимальная просадка: {m['max_drawdown']:.2f}%.

Виртуальные участники
- Прибыль / убыток: {m['profitable']} ({m['profitable']/m['traders']:.1%}) / {m['losing']} ({m['losing']/m['traders']:.1%}).
- Средняя доходность: {m['profit_mean']:.2f}%; медиана: {m['profit_median']:.2f}%.
- Стандартное отклонение: {m['profit_std']:.2f} процентного пункта.
- Межквартильный диапазон: {m['q1']:.2f}% — {m['q3']:.2f}%.
- Минимум / максимум: {m['profit_min']:.2f}% / {m['profit_max']:.2f}%.
- Buy and Hold: {m['buy_hold']:.2f}%; выше него {m['beat_buy_hold']} из {m['traders']} участников.
- Сделок на участника: в среднем {m['trades_mean']:.1f}, диапазон {m['trades_min']}–{m['trades_max']}.
- Корреляция числа сделок и доходности: {m['correlation']:.2f}.

Вывод
Средняя доходность не описывает результат каждого участника: велики разброс и просадка.
Поэтому Cryptonit полезен как безопасная учебная среда, а не как обещание прибыли.
Все данные синтетические; выводы нельзя переносить на реальный рынок.
"""


def make_charts(market, traders):
    OUT.mkdir(exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    returns = market["daily_return_percent"].dropna().to_numpy()
    profits = traders["profit_percent"].to_numpy()
    profit_mean = float(np.mean(profits))
    profit_median = float(np.median(profits))

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    fig.suptitle(
        "Cryptonit: анализ синтетических данных",
        fontsize=16,
        fontweight="bold",
    )

    ax = axes[0, 0]
    ax.plot(
        market["date"], market["price_index"],
        color="#276EF1", linewidth=1.7,
    )
    ax.set_title("Условный индекс цены")
    ax.set_ylabel("Индекс")
    ax.set_xlabel("Дата")

    ax = axes[0, 1]
    ax.hist(returns, bins=24, color="#7B61FF", edgecolor="white")
    ax.axvline(
        np.mean(returns),
        color="#E4572E",
        linestyle="--",
        label=f"Среднее {np.mean(returns):.2f}%",
    )
    ax.set_title("Распределение дневных изменений")
    ax.set_xlabel("Изменение за день, %")
    ax.set_ylabel("Число дней")
    ax.legend()

    ax = axes[1, 0]
    ax.hist(profits, bins=28, color="#15A675", edgecolor="white")
    ax.axvline(0, color="#333333", linewidth=1)
    ax.axvline(
        profit_mean,
        color="#E4572E",
        linestyle="--",
        label=f"Среднее {profit_mean:.2f}%",
    )
    ax.axvline(
        profit_median,
        color="#276EF1",
        linestyle=":",
        label=f"Медиана {profit_median:.2f}%",
    )
    ax.set_title("Распределение доходности участников")
    ax.set_xlabel("Доходность, %")
    ax.set_ylabel("Число участников")
    ax.legend()

    ax = axes[1, 1]
    colors = np.where(
        traders["underperformed_buy_and_hold"], "#E4572E", "#15A675"
    )
    ax.scatter(traders["trades_count"], profits, c=colors, alpha=0.65, s=24)
    ax.axhline(
        traders["buy_and_hold_profit_percent"].iloc[0],
        color="#276EF1",
        linestyle="--",
        label="Buy and Hold",
    )
    ax.axhline(0, color="#333333", linewidth=0.8)
    ax.set_title("Сделки и результат участников")
    ax.set_xlabel("Количество сделок")
    ax.set_ylabel("Доходность, %")
    ax.legend()

    fig.text(
        0.5, 0.01,
        "Синтетические учебные данные; графики не описывают реальный рынок.",
        ha="center", fontsize=9,
    )
    fig.tight_layout(rect=[0, 0.035, 1, 0.95])
    fig.savefig(OUT / "cryptonit_analysis.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.fill_between(
        market["date"], market["drawdown_percent"], 0,
        color="#E4572E", alpha=0.22,
    )
    ax.plot(
        market["date"], market["drawdown_percent"],
        color="#E4572E", linewidth=1.5,
    )
    ax.set_title("Просадка условного ценового индекса от предыдущего максимума")
    ax.set_ylabel("Просадка, %")
    ax.set_xlabel("Дата")
    ax.text(
        0.01, 0.05,
        f"Максимальная просадка: {market['drawdown_percent'].min():.2f}%",
        transform=ax.transAxes,
    )
    fig.text(
        0.5, 0.01, "Синтетические учебные данные.",
        ha="center", fontsize=9,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(OUT / "market_drawdown.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    market, traders = load_data()
    metrics = get_metrics(market, traders)
    summary = make_summary(metrics)
    OUT.mkdir(exist_ok=True)
    (OUT / "summary.txt").write_text(summary, encoding="utf-8")
    make_charts(market, traders)
    print(summary)
    print(f"\nГрафики сохранены в {OUT}")


if __name__ == "__main__":
    main()
