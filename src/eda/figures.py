"""Exploratory figures. Event rates use 2015 to 2023 only, so the test years stay unseen.

  python src/eda/figures.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from common import sumatra_regencies  # noqa: E402

FIG = Path("reports/figures")
INK, MUTED, GRID, BLUE = "#191919", "#666666", "#e6e6e6", "#257de0"
SPECIES = {"tiger": ("Tiger", "#257de0"), "elephant": ("Elephant", "#f47230"),
           "sun_bear": ("Sun bear", "#00b894"), "crocodile": ("Crocodile", "#f2a600")}
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.axisbelow": True,
                     "axes.titlelocation": "left", "axes.titlesize": 12, "axes.titleweight": "bold"})


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def rate_bars(ax, stats):
    bars = ax.bar(stats.index.astype(str), stats["mean"] * 100, width=0.6, color=BLUE)
    ax.bar_label(bars, [f"{r['mean']:.1%}\n({int(r['sum'])} of {int(r['count']):,})" for _, r in stats.iterrows()],
                 padding=4, color=INK, fontsize=9)
    ax.set_ylim(0, stats["mean"].max() * 125)
    ax.set_yticks([])
    ax.tick_params(length=0)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    ev = pd.read_csv("data/processed/events.csv", parse_dates=["incident_date"])
    ev["year"] = ev["incident_date"].dt.year
    ev = ev[ev["year"].between(2015, 2025)]
    panel = pd.read_parquet("data/processed/panel.parquet")
    dev = panel[panel["year"] <= 2023]

    counts = ev.groupby(["year", "species"]).size().unstack(fill_value=0)[list(SPECIES)]
    fig, ax = plt.subplots(figsize=(8, 4))
    bottom = pd.Series(0, index=counts.index)
    for sp, (label, color) in SPECIES.items():
        ax.bar(counts.index, counts[sp], bottom=bottom, width=0.65, color=color, label=label,
               edgecolor="white", linewidth=1.2)
        bottom += counts[sp]
    for x, total in bottom.items():
        ax.text(x, total + 0.5, total, ha="center", color=INK, fontsize=9)
    ax.set_xticks(counts.index)
    ax.grid(axis="y", color=GRID)
    ax.tick_params(length=0)
    ax.set_ylabel("Reported events")
    ax.set_title("Reported conflict events in Sumatra by year")
    ax.legend(frameon=False, ncols=4, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    save(fig, "events_by_year")

    regs = sumatra_regencies().to_crs("EPSG:4326")
    regs["n"] = regs["GID_2"].map(ev["GID_2"].value_counts())
    cmap = LinearSegmentedColormap.from_list("blues", ["#cfe2fa", "#257de0", "#0b2f5c"])
    fig, ax = plt.subplots(figsize=(8, 8))
    regs.plot(ax=ax, color="#f0f0f0", edgecolor="white", linewidth=0.4)
    regs.dropna(subset=["n"]).plot(ax=ax, column="n", cmap=cmap, edgecolor="white", linewidth=0.4, legend=True,
                                   legend_kwds={"shrink": 0.45, "label": "Reported events, 2015 to 2025"})
    regs[regs["NAME_1"] == "Bengkulu"].dissolve().boundary.plot(ax=ax, color=INK, linewidth=1.3)
    ax.set_xlim(94.8, 109)
    ax.set_ylim(-6.1, 6.2)
    ax.set_axis_off()
    ax.set_title("Reported events by regency (Bengkulu outlined, grey = none)")
    save(fig, "events_map")

    share = dev["pa_share"] + dev["pa_band_share"]
    near = pd.cut(share, [-0.01, 0.1, 0.5, 0.9, 1.01], labels=["Under 10%", "10 to 50%", "50 to 90%", "Over 90%"])
    fig, ax = plt.subplots(figsize=(7, 4))
    rate_bars(ax, dev.groupby(near, observed=True)["y"].agg(["mean", "sum", "count"]))
    ax.set_xlabel("Share of regency inside or within 10 km of a protected area")
    ax.set_title("Share of regency-quarters with an event, 2015 to 2023")
    save(fig, "rate_by_protected_area")

    fig, ax = plt.subplots(figsize=(7, 4))
    s = dev.groupby("quarter_of_year")["y"].agg(["mean", "sum", "count"])
    s.index = ["Jan to Mar", "Apr to Jun", "Jul to Sep", "Oct to Dec"]
    rate_bars(ax, s)
    ax.set_title("Share of regency-quarters with an event by season, 2015 to 2023")
    save(fig, "rate_by_season")

    top = regs.nlargest(8, "n")[["NAME_2", "NAME_1", "n"]]
    print("Regencies with the most events:\n" + top.to_string(index=False, float_format="%.0f"))
    print(f"\nTop 10 regencies hold {regs['n'].nlargest(10).sum() / regs['n'].sum():.0%} of all events")
    print("4 figures saved in", FIG)
