import io
from datetime import datetime, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, MaxNLocator


def chart_png(fig):
    output = io.BytesIO()
    fig.savefig(output, format="png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    output.seek(0)
    return output.getvalue()


def price_chart(asset):
    values = asset["history"]
    fig, ax = plt.subplots(figsize=(9, 3.2))
    x = list(range(len(values)))

    ax.plot(x, values, color=asset["color"], linewidth=1.8)
    ax.fill_between(x, values, min(values), color=asset["color"], alpha=0.12)
    ax.grid(axis="y", color="#dde1e6", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#dde1e6")
    ax.tick_params(axis="both", labelsize=9, colors="#6c757d", length=0)

    ticks = [round(index * (len(values) - 1) / 6) for index in range(7)]
    now = datetime.now()
    dates = [now - timedelta(hours=len(values) - 1 - index) for index in ticks]
    ax.set_xticks(ticks)
    ax.set_xticklabels([date.strftime("%d.%m") for date in dates])
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"{value:,.0f}".replace(",", " "))
    )
    ax.set_xlim(0, len(values) - 1)
    fig.tight_layout()
    return chart_png(fig)


def research_chart(market):
    fig, ax = plt.subplots(figsize=(9, 3.1))
    ax.plot(market["date"], market["price_index"], color="#0064e6", linewidth=1.8)
    ax.grid(axis="y", color="#dde1e6", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#dde1e6")
    ax.tick_params(axis="both", labelsize=9, colors="#6c757d", length=0)
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"{value:,.0f}".replace(",", " "))
    )
    ax.set_ylabel("Индекс", fontsize=9, color="#6c757d")
    fig.tight_layout()
    return chart_png(fig)


def simulation_chart(results):
    profits = results["profit_percent"]
    average_profit = profits.mean()
    median_profit = profits.median()
    buy_hold = results["buy_and_hold_profit_percent"].mean()

    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.hist(profits, bins=25, color="#276EF1", edgecolor="white")
    ax.axvline(0, color="#333333", linewidth=1, label="Нулевой результат")
    ax.axvline(
        average_profit,
        color="#E4572E",
        linestyle="--",
        label=f"Среднее {average_profit:.2f}%",
    )
    ax.axvline(
        median_profit,
        color="#15A675",
        linestyle=":",
        label=f"Медиана {median_profit:.2f}%",
    )
    ax.axvline(
        buy_hold,
        color="#7B61FF",
        linestyle="-.",
        label=f"Купить и держать: {buy_hold:.2f}%",
    )
    ax.set_title("Доходность виртуальных участников")
    ax.set_xlabel("Результат, %")
    ax.set_ylabel("Число участников")
    ax.legend()
    fig.tight_layout()
    return chart_png(fig)

