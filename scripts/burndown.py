"""Draw the Sprint 2 burndown chart from docs/sprint2/burndown.csv.

Each CSV row is the story points still open at the end of that day, read from the
Trello board: a story only burns down when its card reaches Done - Sprint 2
(acceptance tests pass and the sprint2 pull request is merged). Add a row each day.
Requires matplotlib.
"""

import csv
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "sprint2" / "burndown.csv"
OUTPUT = ROOT / "docs" / "sprint2" / "burndown.png"
SPRINT_START, SPRINT_END = date(2026, 12, 26), date(2026, 12, 29)
COMMITTED_SP = 13


def build() -> Path:
    with DATA.open(encoding="utf-8") as handle:
        rows = [(date.fromisoformat(row["date"]), int(row["remaining_sp"])) for row in csv.DictReader(handle)]
    days = [SPRINT_START + timedelta(days=i) for i in range((SPRINT_END - SPRINT_START).days + 1)]
    ideal = [COMMITTED_SP * (1 - i / (len(days) - 1)) for i in range(len(days))]

    fig, ax = plt.subplots(figsize=(7.6, 3.6), dpi=200)
    ax.plot(days, ideal, color="#9aaabb", linestyle="--", linewidth=1.6, label="Ideal")
    ax.plot([d for d, _ in rows], [sp for _, sp in rows], color="#c46d3c", linewidth=2.4,
            marker="o", markersize=6, label="Actual (Trello Done)")
    last_day, last_sp = rows[-1]
    ax.annotate(f"{last_sp} SP open on {last_day:%d %b}\n(no card in Done - Sprint 2)" if last_sp else f"0 SP on {last_day:%d %b}",
                (last_day, last_sp), textcoords="offset points", xytext=(10, -34),
                fontsize=8.5, color="#c46d3c")
    ax.set_xlim(SPRINT_START - timedelta(hours=8), SPRINT_END + timedelta(hours=8))
    ax.set_ylim(0, COMMITTED_SP + 2)
    ax.set_ylabel("Story points remaining")
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e3e9ef", linewidth=0.8)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title(f"Sprint 2 burndown ({SPRINT_START:%d %b} - {SPRINT_END:%d %b %Y}, {COMMITTED_SP} SP)",
                 loc="left", fontsize=11, color="#123057")
    fig.tight_layout()
    fig.savefig(OUTPUT)
    plt.close(fig)
    return OUTPUT


if __name__ == "__main__":
    print(build())
