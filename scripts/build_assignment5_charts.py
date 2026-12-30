"""Build evidence-limited charts without inventing daily Trello history.

Run: uv run --with matplotlib python scripts/build_assignment5_charts.py
"""

import csv
from datetime import date
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/assignment5"


def velocity():
    with (DATA / "velocity.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    labels = [row["sprint"] for row in rows]
    committed = [int(row["committed_sp"]) for row in rows]
    done = [int(row["verified_done_sp"]) for row in rows]
    x = list(range(len(rows)))
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=180)
    fig.patch.set_facecolor("white")
    ax.bar([v - .17 for v in x], committed, width=.34, color="#adc2d7", label="Committed SP")
    ax.bar([v + .17 for v in x], done, width=.34, color="#1d5c91", label="Verified Done SP")
    ax.set_xticks(x, labels)
    ax.set_ylabel("Story points")
    ax.set_ylim(0, max(committed) + 4)
    ax.grid(axis="y", color="#e2e8ef")
    ax.set_axisbelow(True)
    ax.set_title("Velocity - verified board status", loc="left", color="#123057", weight="bold")
    for i, row in enumerate(rows):
        ax.text(i, committed[i] + .3, f'as of {row["as_of"]}', ha="center", fontsize=8, color="#52657a")
    ax.legend(frameon=False)
    fig.text(.12, .01, "Board checked 30 Dec: Sprint 2 still has 0 Done; Sprint 3 has 13 carryover + 7 new SP in progress.", fontsize=8, color="#52657a")
    fig.tight_layout(rect=(0, .05, 1, 1))
    fig.savefig(DATA / "velocity.png")
    plt.close(fig)


def burndown():
    with (DATA / "sprint3_burndown.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    start, end = date(2026, 12, 30), date(2027, 1, 12)
    actual_dates = [date.fromisoformat(row["date"]) for row in rows]
    actual = [int(row["remaining_sp"]) for row in rows]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=180)
    fig.patch.set_facecolor("white")
    starting_points = actual[0]
    ax.plot([start, end], [starting_points, 0], "--", color="#9cb2c9", label="Ideal")
    ax.plot(actual_dates, actual, "o-", color="#c46d3c", linewidth=2.5, label="Observed")
    ax.set_xlim(start, end)
    ax.set_xticks([date(2026, 12, 30), date(2027, 1, 2), date(2027, 1, 5),
                   date(2027, 1, 8), date(2027, 1, 12)],
                  ["30 Dec", "2 Jan", "5 Jan", "8 Jan", "12 Jan"])
    ax.set_ylim(-1, starting_points + 2)
    ax.set_ylabel("Remaining story points")
    ax.grid(axis="y", color="#e2e8ef")
    ax.set_axisbelow(True)
    ax.set_title("Sprint 3 burndown - observed points only", loc="left", color="#123057", weight="bold")
    ax.legend(frameon=False)
    fig.text(.12, .01, "20 SP = 13 carried from Sprint 2 + 7 new. Later days are blank until checked.", fontsize=8, color="#52657a")
    fig.tight_layout(rect=(0, .05, 1, 1))
    fig.savefig(DATA / "sprint3_burndown.png")
    plt.close(fig)


if __name__ == "__main__":
    velocity()
    burndown()
    print(DATA / "velocity.png", DATA / "sprint3_burndown.png")
