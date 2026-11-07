"""Write the bar chart of competitors per class at every event (fig-class-competitors).

Counts distinct vessels per event, not race entries, so a ship that sailed three
legs counts once. Each vessel is put in the class it raced in most often at that
event (11 vessels changed class within an event). Race legs only: the overall
series reports would repeat the same ships. A tick on each bar marks the vessels that finished
at least one leg (did not retire from, or miss the start of, every leg). Everything comes from tallships.db.
Writes 07_report/generated/class_competitors.svg, which report.typ includes, and
class_competitors.typ with the numbers the text quotes.

    uv run python 07_report/scripts/class_competitors.py
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated" / "class_competitors.svg"

# categorical slots 1-4 of the reference palette, in fixed order; grey for no class printed
CLASSES = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baf7a", "D": "#eda100", "?": "#b5b3ad"}
INK, INK_2, GRID, AXIS = "#0b0b0b", "#52514e", "#e6e5e1", "#8a8984"
FONT = "New Computer Modern"
MAIN_SERIES: set[str] = set()  # labels of The Tall Ships Races editions, filled by load()


def short_name(name: str, year: int) -> str:
    """'The Tall Ships Races Baltic 2007' -> '2007 Baltic'; the main series is just the year."""
    rest = re.sub(r"\s*\d{4}$", "", name)
    rest = re.sub(r"^The (50th Anniversary )?Tall Ships Races\s*", "", rest)
    rest = re.sub(r"^Tall Ships |\s*Tall Ships Regatta$", "", rest).replace("SCF ", "")
    return f"{year} {rest}".strip()


def load() -> list[tuple[str, Counter, int]]:
    """(event label, vessels per class, vessels that finished a leg) for every event, oldest first."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("""
        SELECT ev.event_id, ev.year, ev.name, e.vessel_id, COALESCE(e.class, '?'), e.status
        FROM race_entry e JOIN race r USING (race_id) JOIN event ev USING (event_id)
        WHERE r.kind = 'leg'
        ORDER BY ev.year, ev.name
    """).fetchall()
    con.close()

    labels: dict[int, str] = {}
    seen: dict[tuple[int, int], Counter] = defaultdict(Counter)
    finished: dict[int, set[int]] = defaultdict(set)
    for event_id, year, name, vessel_id, cls, status in rows:
        labels[event_id] = short_name(name, year)
        if "Tall Ships Races" in name:
            MAIN_SERIES.add(labels[event_id])
        seen[event_id, vessel_id][cls] += 1
        if status == "finished":
            finished[event_id].add(vessel_id)
    per_event: dict[int, Counter] = defaultdict(Counter)
    for (event_id, _), classes in seen.items():
        # the class raced in most often; a known class beats '?' on a tie
        per_event[event_id][max(classes, key=lambda c: (classes[c], c != "?"))] += 1
    return [(labels[e], per_event[e], len(finished[e])) for e in labels]


def main() -> None:
    # Typst draws the text in this font; matplotlib only needs it for sizing, so a fallback is fine
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    # a fixed hashsalt and no date keep the SVG byte-identical when the plot has not changed
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "seal-team", "font.family": FONT, "font.size": 8})

    events = load()
    # one column of the report, one horizontal bar per event, oldest at the top
    fig, ax = plt.subplots(figsize=(3.3, 0.15 * len(events) + 0.5))
    y = range(len(events))
    left = [0] * len(events)
    for cls, colour in CLASSES.items():
        counts = [c[cls] for _, c, _ in events]
        if not any(counts):
            continue
        ax.barh(y, counts, left=left, height=0.72, color=colour, edgecolor="white", linewidth=0.5,
                label=cls, zorder=2)
        left = [a + n for a, n in zip(left, counts)]
    for yi, total in zip(y, left):
        ax.text(total + 1.5, yi, str(total), ha="left", va="center", fontsize=6, color=INK_2)
    # vessels that finished at least one leg, as a tick across each bar. Not joined into one line:
    # neighbouring events are unrelated fleets, and a line would zigzag like a trend
    ax.plot([f for _, _, f in events], list(y), ls="none", color=INK, marker="|", markersize=7,
            markeredgewidth=1.4, label="finished", zorder=3)

    # share of the fleet that finished, as a column between the event names and the bars
    trans = ax.get_yaxis_transform()  # x in axes fraction, y in data
    for yi, (_, _, fin), total in zip(y, events, left):
        ax.text(-0.015, yi, f"{100 * fin / total:.0f}%", transform=trans, ha="right", va="center",
                fontsize=6, color=INK_2)
    ax.text(-0.015, -0.9, "% fin.", transform=trans, ha="right", va="bottom", fontsize=6, color=INK_2)

    ax.set_yticks(list(y), [label for label, _, _ in events], fontsize=6.5, color=INK)
    ax.invert_yaxis()
    ax.set_ylim(len(events) - 0.5, -0.5)
    ax.set_xlim(0, max(left) * 1.08)
    ax.set_xlabel("vessels", color=INK_2, fontsize=7)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5, zorder=0)
    ax.tick_params(axis="x", colors=INK_2, length=2, labelsize=6.5)
    ax.tick_params(axis="y", length=0, pad=23)  # room for the % column
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(0.6)
    # compact: class letters only, "?" for no class printed (explained in the caption)
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncols=6, frameon=False, fontsize=6.5,
              handlelength=0.9, handletextpad=0.4, columnspacing=0.9, borderaxespad=0.2,
              title="Class", title_fontsize=6.5, alignment="left", labelcolor=INK)
    ax.get_legend()._legend_box.align = "left"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02, transparent=True,
                metadata={"Date": None})
    print(f"wrote {OUT.relative_to(ROOT)}: {len(events)} events, {sum(left)} vessel-events")
    write_summary(events)


def write_summary(events: list[tuple[str, Counter, int]]) -> None:
    """The numbers the report text quotes about this figure, in class_competitors.typ."""
    def fleet(c: Counter) -> int:
        return sum(c.values())

    def class_share(group: list[tuple[str, Counter, int]]) -> str:
        total = Counter()
        for _, c, _ in group:
            total += c
        n = sum(total.values())
        return "(" + ", ".join(f"{k}: {round(100 * total[k] / n)}" for k in "ABCD") + ")"

    main = [e for e in events if e[0] in MAIN_SERIES]
    other = [e for e in events if e not in main]
    before = [e for e in main if int(e[0][:4]) < 2020]
    since = [e for e in main if int(e[0][:4]) >= 2020]
    done = sorted((100 * f / fleet(c), label) for label, c, f in events)
    biggest = max(events, key=lambda e: fleet(e[1]))
    lines = [
        "// Generated by 07_report/scripts/class_competitors.py. Do not edit by hand.",
        "",
        "#let competitors = (",
        f"  n-events: {len(events)},",
        f"  n-main: {len(main)}, n-other: {len(other)},",
        f"  biggest: \"{biggest[0]}\", biggest-n: {fleet(biggest[1])},",
        f"  main-before-min: {min(fleet(c) for _, c, _ in before)}, main-before-max: {max(fleet(c) for _, c, _ in before)},",
        f"  main-since-min: {min(fleet(c) for _, c, _ in since)}, main-since-max: {max(fleet(c) for _, c, _ in since)},",
        f"  other-min: {min(fleet(c) for _, c, _ in other)}, other-max: {max(fleet(c) for _, c, _ in other)},",
        f"  share-main: {class_share(main)},",
        f"  share-other: {class_share(other)},",
        f"  fin-median: {sorted(p for p, _ in done)[len(done) // 2]:.0f},",
        f"  fin-min: {done[0][0]:.0f}, fin-min-event: \"{done[0][1]}\",",
        f"  fin-all: {sum(p == 100 for p, _ in done)},",
        ")",
        "",
    ]
    (OUT.parent / "class_competitors.typ").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
