
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

market = pd.read_csv(DATA / "crypto_market_data.csv", parse_dates=["date"])
traders = pd.read_csv(DATA / "crypto_simulation_results.csv")

# Проверки качества и простые новые показатели
market = market.sort_values("date").reset_index(drop=True)
market["drawdown_percent"] = (market["price_index"] / market["price_index"].cummax() - 1) * 100
traders["recalculated_profit_percent"] = (
    (traders["final_balance"] / traders["starting_balance"] - 1) * 100
)

n_days = len(market)
n_traders = len(traders)
price_change = (market["price_index"].iloc[-1] / market["price_index"].iloc[0] - 1) * 100
positive_days = int((market["daily_return_percent"] > 0).sum())
negative_days = int((market["daily_return_percent"] < 0).sum())
profitable = int((traders["profit_percent"] > 0).sum())
losing = int((traders["profit_percent"] < 0).sum())
beat_bh = int((traders["profit_percent"] > traders["buy_and_hold_profit_percent"]).sum())

# NumPy используется для агрегатов и сравнения доходностей
returns = market["daily_return_percent"].dropna().to_numpy()
profits = traders["profit_percent"].to_numpy()
profit_mean = float(np.mean(profits))
profit_median = float(np.median(profits))
profit_std = float(np.std(profits, ddof=1))
q1, q3 = np.percentile(profits, [25, 75])

summary = f"""АНАЛИЗ CRYPTONIT — УЧЕБНЫЕ СИНТЕТИЧЕСКИЕ ДАННЫЕ

Объём данных
- Рынок: {n_days} дневных наблюдений, {market.date.min().date()} — {market.date.max().date()}.
- Симуляция: {n_traders} виртуальных участников.
- Пропуск в daily_return_percent: {market.daily_return_percent.isna().sum()} (первая дата не имеет предыдущего дня).

Условный ценовой ряд
- Изменение индекса от первой до последней даты: {price_change:.2f}%.
- Минимальный индекс: {market.price_index.min():.2f}; максимальный: {market.price_index.max():.2f}.
- Среднее дневное изменение из CSV: {np.mean(returns):.2f}%; стандартное отклонение: {np.std(returns, ddof=1):.2f}%.
- Положительных / отрицательных дней: {positive_days} / {negative_days}.
- Наибольшая просадка от предыдущего максимума: {market.drawdown_percent.min():.2f}%.

Виртуальные участники
- Положительный результат / убыток: {profitable} ({profitable/n_traders:.1%}) / {losing} ({losing/n_traders:.1%}).
- Средняя доходность: {profit_mean:.2f}%; медианная: {profit_median:.2f}%; стандартное отклонение: {profit_std:.2f}%.
- Межквартильный диапазон (25–75%): {q1:.2f}% — {q3:.2f}%.
- Минимум / максимум: {profits.min():.2f}% / {profits.max():.2f}%.
- Buy and Hold в файле: {traders.buy_and_hold_profit_percent.iloc[0]:.2f}%.
- Результат выше Buy and Hold: {beat_bh} из {n_traders} ({beat_bh/n_traders:.1%}).
- Сделок на участника: в среднем {traders.trades_count.mean():.1f}, диапазон {traders.trades_count.min()}–{traders.trades_count.max()}.
- Корреляция количества сделок с доходностью: {np.corrcoef(traders.trades_count, profits)[0,1]:.2f} (слабая линейная связь в этой выборке).

Вывод и ограничения
Это описание одной искусственно созданной траектории и одного набора модельных участников. Оно подходит для демонстрации загрузки, проверки, преобразования и визуализации данных в NumPy/pandas/matplotlib. Оно не оценивает реальную торговую стратегию: котировки синтетические, участники смоделированы, а комиссии, проскальзывание и реалистичное правило сделок в CSV не раскрыты. Нельзя переносить эти проценты на реальный рынок или считать их доказательством прибыльности.
"""
(OUT / "summary.txt").write_text(summary, encoding="utf-8")

plt.style.use("seaborn-v0_8-whitegrid")
fig, axes = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle("Cryptonit: анализ синтетических данных", fontsize=16, fontweight="bold")

ax = axes[0, 0]
ax.plot(market.date, market.price_index, color="#276EF1", linewidth=1.7)
ax.set_title("Условный индекс цены")
ax.set_ylabel("Индекс")
ax.set_xlabel("Дата")

ax = axes[0, 1]
ax.hist(returns, bins=24, color="#7B61FF", edgecolor="white")
ax.axvline(np.mean(returns), color="#E4572E", linestyle="--", label=f"Среднее {np.mean(returns):.2f}%")
ax.set_title("Распределение дневных изменений")
ax.set_xlabel("Изменение за день, %")
ax.set_ylabel("Число дней")
ax.legend()

ax = axes[1, 0]
ax.hist(profits, bins=28, color="#15A675", edgecolor="white")
ax.axvline(0, color="#333333", linewidth=1)
ax.axvline(profit_mean, color="#E4572E", linestyle="--", label=f"Среднее {profit_mean:.2f}%")
ax.axvline(profit_median, color="#276EF1", linestyle=":", label=f"Медиана {profit_median:.2f}%")
ax.set_title("Распределение доходности участников")
ax.set_xlabel("Доходность, %")
ax.set_ylabel("Число участников")
ax.legend()

ax = axes[1, 1]
colors = np.where(traders.underperformed_buy_and_hold, "#E4572E", "#15A675")
ax.scatter(traders.trades_count, traders.profit_percent, c=colors, alpha=0.65, s=24)
ax.axhline(traders.buy_and_hold_profit_percent.iloc[0], color="#276EF1", linestyle="--", label="Buy and Hold")
ax.axhline(0, color="#333333", linewidth=0.8)
ax.set_title("Сделки и результат участников")
ax.set_xlabel("Количество сделок")
ax.set_ylabel("Доходность, %")
ax.legend()

fig.text(0.5, 0.01, "Синтетические учебные данные; графики не описывают реальный рынок.", ha="center", fontsize=9)
fig.tight_layout(rect=[0, 0.035, 1, 0.95])
fig.savefig(OUT / "cryptonit_analysis.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# Отдельный график просадки помогает увидеть риск изменения траектории.
fig, ax = plt.subplots(figsize=(11, 4.5))
ax.fill_between(market.date, market.drawdown_percent, 0, color="#E4572E", alpha=0.22)
ax.plot(market.date, market.drawdown_percent, color="#E4572E", linewidth=1.5)
ax.set_title("Просадка условного ценового индекса от предыдущего максимума")
ax.set_ylabel("Просадка, %")
ax.set_xlabel("Дата")
ax.text(0.01, 0.05, f"Максимальная просадка: {market.drawdown_percent.min():.2f}%", transform=ax.transAxes)
fig.text(0.5, 0.01, "Синтетические учебные данные.", ha="center", fontsize=9)
fig.tight_layout(rect=[0, 0.04, 1, 1])
fig.savefig(OUT / "market_drawdown.png", dpi=180, bbox_inches="tight")
plt.close(fig)

print(summary)
print(f"\nГрафики сохранены в {OUT}")
