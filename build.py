"""
Parts prices vs the car they go on: US CPI, 2019 to November 2026.

Inputs : four BLS CPI series, saved as JSON from the BLS public API v2
         (data/raw/bls_<series id>_<label>.json), retrieved 20 December 2026.
Outputs: us_autoparts_prices_vs_used_cars_2019_2026.csv
         chart_1_index.png, chart_2_annual_change.png,
         chart_3_parts_vs_car.png, chart_4_total_change.png
"""

import json
import os
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")

SERIES = {
    "Motor vehicle parts and equipment": ("bls_CUSR0000SETD03_parts.json", "CUSR0000SETD03", "#1f4e79"),
    "Motor vehicle maintenance and repair": ("bls_CUUR0000SETD01_repair.json", "CUUR0000SETD01", "#c00000"),
    "Used cars and trucks": ("bls_CUSR0000SETA02_used_cars.json", "CUSR0000SETA02", "#6d6d6d"),
    "All items": ("bls_CUUR0000SA0_all_items.json", "CUUR0000SA0", "#b0b0b0"),
}

BASE_YEAR = 2019


def load_series(filename):
    """Monthly values from a BLS API v2 response, as {date: value}. '-' means no value."""
    with open(os.path.join(RAW, filename)) as fh:
        payload = json.load(fh)
    rows = payload["Results"]["series"][0]["data"]
    out = {}
    for row in rows:
        period = row["period"]
        if not period.startswith("M") or period == "M13":
            continue
        try:
            value = float(row["value"])
        except ValueError:
            continue
        out[date(int(row["year"]), int(period[1:]), 1)] = value
    return dict(sorted(out.items()))


def main():
    frames = []
    for label, (filename, series_id, colour) in SERIES.items():
        series = load_series(filename)
        df = pd.DataFrame({"date": list(series.keys()), "value": list(series.values())})
        df["series"] = label
        df["series_id"] = series_id
        frames.append(df)
    monthly = pd.concat(frames, ignore_index=True)
    monthly["date"] = pd.to_datetime(monthly["date"])

    # Index each series to its own 2019 average, so levels of different
    # index bases can be compared as percentage change.
    base = (
        monthly[monthly["date"].dt.year == BASE_YEAR]
        .groupby("series")["value"]
        .mean()
        .rename("base_2019")
    )
    monthly = monthly.merge(base, on="series")
    monthly["index_2019"] = monthly["value"] / monthly["base_2019"] * 100

    # Trailing 12-month mean of the index: smooths the monthly noise and
    # carries the repair series across the months BLS did not publish.
    monthly = monthly.sort_values(["series", "date"])
    monthly["rolling12_index"] = (
        monthly.groupby("series")["index_2019"]
        .transform(lambda s: s.rolling(12, min_periods=9).mean())
    )

    wide = monthly.pivot_table(index="date", columns="series", values="rolling12_index")
    annual = (
        monthly.groupby(["series", monthly["date"].dt.year])["index_2019"]
        .mean()
        .unstack()
    )

    out_csv = os.path.join(HERE, "us_autoparts_prices_vs_used_cars_2019_2026.csv")
    monthly[
        ["date", "series", "series_id", "value", "index_2019", "rolling12_index"]
    ].to_csv(out_csv, index=False, float_format="%.3f")

    plt.rcParams.update({
        "font.size": 12,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.labelsize": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 150,
    })

    # Chart 1: the four indices, 2019 = 100.
    fig, ax = plt.subplots(figsize=(8, 5))
    for label, (_, _, colour) in SERIES.items():
        if label not in wide:
            continue
        ax.plot(wide.index, wide[label], color=colour, linewidth=2.4, label=label)
        last = wide[label].dropna()
        if len(last) and label in ("Motor vehicle parts and equipment", "Motor vehicle maintenance and repair"):
            ax.annotate(f"{last.iloc[-1]:.0f}", (last.index[-1], last.iloc[-1]),
                        xytext=(6, 0), textcoords="offset points",
                        color=colour, fontsize=12, fontweight="bold", va="center")
    ax.axhline(100, color="#999999", linewidth=1, linestyle=":")
    ax.set_title("US prices since 2019: parts outran the car they go on")
    ax.set_ylabel("Index, 2019 average = 100")
    ax.legend(frameon=False, loc="upper left", fontsize=10)
    ax.set_xlim(wide.index.min(), pd.Timestamp("2027-06-01"))
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "chart_1_index.png"))
    plt.close(fig)

    # Chart 2: annual average change, year on year.
    years = [y for y in annual.columns if y > BASE_YEAR]
    yoy = pd.DataFrame({
        y: (annual[y] / annual[y - 1] - 1) * 100 for y in years
    })
    fig, ax = plt.subplots(figsize=(8, 5))
    plot_labels = ["Motor vehicle parts and equipment", "Motor vehicle maintenance and repair", "Used cars and trucks"]
    width = 0.26
    positions = range(len(years))
    for offset, label in zip((-width, 0, width), plot_labels):
        vals = [yoy.loc[label, y] for y in years]
        bars = ax.bar([p + offset for p in positions], vals, width=width,
                      color=SERIES[label][2], label=label)
        for rect, val in zip(bars, vals):
            ax.annotate(f"{val:.0f}", (rect.get_x() + rect.get_width() / 2, val),
                        xytext=(0, 3 if val >= 0 else -12), textcoords="offset points",
                        ha="center", fontsize=9, color="#333333")
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_xticks(list(positions))
    ax.set_xticklabels([str(y) for y in years])
    ax.set_title("Parts prices kept rising after the car stopped")
    ax.set_ylabel("Change on the year before, %")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "chart_2_annual_change.png"))
    plt.close(fig)

    # Chart 3: the ratio that matters to a service centre.
    parts = wide["Motor vehicle parts and equipment"]
    cars = wide["Used cars and trucks"]
    ratio = (parts / cars).dropna()
    ratio = ratio / ratio.iloc[0] * 100
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(ratio.index, ratio, color="#1f4e79", linewidth=2.6)
    ax.fill_between(ratio.index, 100, ratio, color="#1f4e79", alpha=0.12)
    ax.axhline(100, color="#999999", linewidth=1, linestyle=":")
    ax.annotate(f"{ratio.iloc[-1]:.0f}", (ratio.index[-1], ratio.iloc[-1]),
                xytext=(6, 0), textcoords="offset points", color="#1f4e79",
                fontsize=13, fontweight="bold", va="center")
    ax.set_title("Parts cost, measured in used cars")
    ax.set_ylabel("Parts index ÷ used-car index, 2019 = 100")
    ax.set_xlim(ratio.index.min(), pd.Timestamp("2027-06-01"))
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "chart_3_parts_vs_car.png"))
    plt.close(fig)

    # Chart 4: total change, 2019 average to the latest month.
    latest = monthly.sort_values("date").groupby("series").tail(1).set_index("series")
    totals = (latest["index_2019"] - 100).sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colours = [SERIES[s][2] for s in totals.index]
    bars = ax.barh(totals.index, totals.values, color=colours, height=0.55)
    for rect, val in zip(bars, totals.values):
        ax.annotate(f"+{val:.0f}%", (val, rect.get_y() + rect.get_height() / 2),
                    xytext=(5, 0), textcoords="offset points", va="center",
                    fontsize=12, fontweight="bold", color="#333333")
    ax.set_title("Total price change since 2019", loc="left")
    ax.set_xlabel("%")
    ax.set_xlim(0, totals.max() * 1.18)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "chart_4_total_change.png"))
    plt.close(fig)

    # Console summary used to check the numbers before writing the README.
    last_date = monthly["date"].max()
    print(f"data through {last_date:%B %Y}")
    for label in SERIES:
        row = latest.loc[label]
        print(f"{label:40s} {row['value']:8.2f}  index {row['index_2019']:6.1f}  change {row['index_2019']-100:+6.1f}%")
    print("\nannual average index (2019 = 100):")
    print(annual.round(1).to_string())
    print("\nyear-on-year, annual averages (%):")
    print(yoy.round(1).to_string())
    print(f"\nparts in used cars: {ratio.iloc[0]:.1f} -> {ratio.iloc[-1]:.1f} ({ratio.iloc[-1]-100:+.1f}%)")


if __name__ == "__main__":
    main()
