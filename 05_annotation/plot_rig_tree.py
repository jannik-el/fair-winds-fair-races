"""Draw the rig decision tree (rig_tree.TREE) as an SVG figure for the report.

    uv run --project 05_annotation python 05_annotation/plot_rig_tree.py

Writes 05_annotation/rig-tree.svg. The tree is drawn top-down with every rig on one
bottom row. Nodes reached by two paths (the schooner sail question, the topsail
schooner leaf) are drawn once per path, so the figure is a plain tree. The
"I can't tell" answer that every question offers is left out; put it in the caption.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from rig_tree import ROOT, TREE, is_leaf

OUT = Path(__file__).resolve().parent / "rig-tree.svg"

# Short labels for the figure. Anything missing falls back to the app's full text.
QUESTIONS = {
    "masts": "How many masts?",
    "one_mainsail": "Mainsail shape?",
    "two_square": "Any square sails?",
    "two_both_square": "Square sails on both masts?",
    "two_fore_full": "Front mast square to the deck?",
    "two_fa_heights": "Rear mast as tall as the front?",
    "mizzen_position": "Where is the rear mast?",
    "schooner_sails": "Shape of the main sails?",
    "many_square": "Any square sails?",
    "many_all_square": "Square sails on every mast?",
    "many_which_square": "Which masts are square?",
    "many_fore_full": "Front mast square to the deck?",
}
ANSWERS = {  # (question, next node) -> label
    ("masts", "one_mainsail"): "1",
    ("masts", "two_square"): "2",
    ("masts", "many_square"): "3+",
    ("one_mainsail", "Bermuda sloop"): "triangle",
    ("one_mainsail", "Gaff sloop/cutter"): "gaff",
    ("two_square", "two_both_square"): "yes",
    ("two_square", "two_fa_heights"): "no",
    ("two_both_square", "Brig"): "yes",
    ("two_both_square", "two_fore_full"): "front only",
    ("two_fore_full", "Brigantine"): "yes",
    ("two_fore_full", "Topsail schooner"): "topsails only",
    ("two_fa_heights", "schooner_sails"): "yes",
    ("two_fa_heights", "mizzen_position"): "shorter",
    ("mizzen_position", "Ketch"): "ahead of rudder",
    ("mizzen_position", "Yawl"): "at the stern",
    ("schooner_sails", "Gaff schooner"): "gaff",
    ("schooner_sails", "Bermuda/staysail schooner"): "triangle / staysail",
    ("many_square", "many_all_square"): "yes",
    ("many_square", "schooner_sails"): "no",
    ("many_all_square", "Full-rigged ship"): "yes",
    ("many_all_square", "many_which_square"): "no",
    ("many_which_square", "Barque"): "all but the last",
    ("many_which_square", "many_fore_full"): "front only",
    ("many_fore_full", "Barquentine"): "yes",
    ("many_fore_full", "Topsail schooner"): "topsails only",
}
# Leaf fill by how much of the rig is square: mostly, partly, or not at all.
FAMILIES = [
    ("Mostly square sails", "#dbe7f5", "#4a6f9c", {"Full-rigged ship", "Barque", "Brig"}),
    ("Some square sails", "#f6e6c8", "#a07a2e", {"Barquentine", "Brigantine", "Topsail schooner"}),
    ("No square sails", "#dcefdc", "#4f8a4f", None),  # everything else
]

FONT, LINE = 10.0, 12.0  # font size and line height, SVG units
CHAR = 0.5 * FONT        # rough average glyph width for New Computer Modern
BOLD_CHAR = 0.58 * FONT  # the same for the bold leaf names
PAD_X, PAD_Y = 6.0, 4.0  # inside boxes
GAP = 6.0                # between neighbouring subtrees
BUS = 10.0               # from a box's bottom edge to the horizontal connector
MARGIN = 6.0

# Sail plans for the small drawings under each rig: (position along the hull,
# mast height, how the mast is rigged), stern to bow. Positions and heights are in
# icon units: the hull runs from x=2 (stern) to x=38 (bow), the deck is y=0.
#   square   rectangles on yards from low down to the masthead
#   topsail  a gaff sail with two small square topsails above it
#   gaff     four-sided sail with a spar along its head
#   bermuda  triangle up to the masthead
SAIL_PLANS = {
    "Full-rigged ship": [(10, 28, "square"), (20, 32, "square"), (30, 30, "square")],
    "Barque": [(10, 26, "gaff"), (20, 32, "square"), (30, 30, "square")],
    "Barquentine": [(10, 28, "gaff"), (20, 30, "gaff"), (30, 32, "square")],
    "Brig": [(14, 32, "square"), (27, 31, "square")],
    "Brigantine": [(14, 32, "gaff"), (27, 31, "square")],
    "Topsail schooner": [(15, 32, "gaff"), (27, 29, "topsail")],
    "Gaff schooner": [(15, 32, "gaff"), (27, 28, "gaff")],
    "Bermuda/staysail schooner": [(15, 32, "bermuda"), (27, 28, "bermuda")],
    "Ketch": [(9, 21, "bermuda"), (24, 32, "bermuda")],
    "Yawl": [(4, 15, "bermuda"), (24, 32, "bermuda")],
    "Bermuda sloop": [(24, 32, "bermuda")],
    "Gaff sloop/cutter": [(24, 30, "gaff")],
}
# Rigs that also turn up on the 3+ masts branch, drawn with three masts there.
SAIL_PLANS_3 = {
    "Topsail schooner": [(10, 31, "gaff"), (20, 31, "gaff"), (30, 29, "topsail")],
    "Gaff schooner": [(10, 31, "gaff"), (20, 31, "gaff"), (30, 28, "gaff")],
    "Bermuda/staysail schooner": [(10, 31, "bermuda"), (20, 31, "bermuda"), (30, 28, "bermuda")],
}
ICON_W, ICON_H = 48.0, 40.0  # one drawing, including the bowsprit


def wrap(text: str, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]


def balanced_wrap(text: str, width: int) -> list[str]:
    """Wrap to as few lines as `wrap` needs, but with lines of even length."""
    n = len(wrap(text, width))
    return next(wrap(text, w) for w in range(1, width + 1) if len(wrap(text, w)) == n)


def text_w(lines: list[str], char: float = CHAR) -> float:
    return max(len(line) for line in lines) * char


def build(node: str, answer: str = "", depth: int = 0, masts: str = "") -> dict:
    """Unfold the tree from `node` into nested dicts, one per drawn box. `masts` is
    the answer to the first question on the way here."""
    if is_leaf(node):
        lines = wrap(node.replace("/", "/ "), 10)
        plan = SAIL_PLANS_3.get(node) if masts == "3+" else None
        plan = plan or SAIL_PLANS.get(node)
        return {"id": node, "lines": [l.replace("/ ", "/") for l in lines], "plan": plan,
                "answer": wrap(answer, 12) if answer else [], "depth": depth, "kids": []}
    spec = TREE[node]
    kids = []
    for label, nxt in spec["answers"]:
        answer_label = ANSWERS.get((node, nxt), label)
        kids.append(build(nxt, answer_label, depth + 1, masts or answer_label))
    return {"id": node, "lines": balanced_wrap(QUESTIONS.get(node, spec["question"]), 18),
            "answer": wrap(answer, 12) if answer else [], "depth": depth, "kids": kids}


def size_leaves(nodes: list[dict]) -> None:
    """Card each leaf: the rig's name on top, its sail plan below. All cards share one
    height so the drawings line up; each is only as wide as its name or drawing."""
    leaves = [t for t in nodes if not t["kids"]]
    h = max(len(t["lines"]) for t in leaves) * LINE + ICON_H + 2 * PAD_Y
    for t in leaves:
        t["box_w"] = max(text_w(t["lines"], BOLD_CHAR) + 2 * PAD_X, ICON_W + PAD_X)
        t["box_h"] = h


def measure(t: dict) -> float:
    if t["kids"]:  # leaves were sized by size_leaves
        t["box_w"] = text_w(t["lines"]) + 2 * PAD_X
        t["box_h"] = len(t["lines"]) * LINE + 2 * PAD_Y
    own = max(t["box_w"], text_w(t["answer"]) + 4 if t["answer"] else 0)
    kids = sum(measure(k) for k in t["kids"]) + GAP * (len(t["kids"]) - 1)
    t["w"] = max(own, kids)
    return t["w"]


def place(t: dict, left: float, row: float, leaf_y: float) -> None:
    if not t["kids"]:
        t["x"], t["y"] = left + t["w"] / 2, leaf_y
        return
    kids_w = sum(k["w"] for k in t["kids"]) + GAP * (len(t["kids"]) - 1)
    x = left + (t["w"] - kids_w) / 2
    for k in t["kids"]:
        place(k, x, row, leaf_y)
        x += k["w"] + GAP
    t["x"] = (t["kids"][0]["x"] + t["kids"][-1]["x"]) / 2
    t["y"] = MARGIN + t["depth"] * row


def walk(t: dict):
    yield t
    for k in t["kids"]:
        yield from walk(k)


def family(rig: str) -> tuple[str, str]:
    for _, fill, stroke, members in FAMILIES:
        if members is None or rig in members:
            return fill, stroke
    raise AssertionError


def text_block(lines: list[str], x: float, top: float, **attrs: str) -> str:
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    spans = "".join(f'<tspan x="{x:.1f}" dy="{LINE if i else 0:.1f}">{escape(l)}</tspan>'
                    for i, l in enumerate(lines))
    # Baseline of the first line sits roughly 0.8 em below the block's top.
    return f'<text x="{x:.1f}" y="{top + 0.8 * FONT:.1f}" text-anchor="middle"{extra}>{spans}</text>'


def icon(masts: list[tuple[float, float, str]], cx: float, top: float) -> str:
    """Side view of a sail plan (see SAIL_PLANS), bow to the right, centred on cx."""
    ox, base = cx - ICON_W / 2, top + ICON_H - 7  # icon origin and deck line

    def pt(x: float, y: float) -> str:
        return f"{ox + x:.1f},{base - y:.1f}"

    def poly(*pts: tuple[float, float]) -> str:
        return (f'<polygon points="{" ".join(pt(x, y) for x, y in pts)}" '
                f'fill="white" stroke="#555" stroke-width="0.5" stroke-linejoin="round"/>')

    fore_x, fore_h = masts[-1][0], masts[-1][1]
    tip = 46.0  # end of the bowsprit
    parts = [poly((fore_x + 1, fore_h * 0.82), (tip, 3), (fore_x + 2, 2))]  # jib
    for i, (x, h, kind) in enumerate(masts):
        # Room aft of this mast; a mast at the very stern (yawl) overhangs it.
        reach = max(0.85 * (x - (masts[i - 1][0] if i else 2)), 6)
        if kind in ("gaff", "topsail"):
            throat = h * (0.5 if kind == "topsail" else 0.68)
            peak = (x - reach, throat + h * 0.3)
            parts.append(poly((x, 2.5), (x, throat), peak, (x - reach, 2.5)))
            parts.append(f'<line x1="{ox + x:.1f}" y1="{base - throat:.1f}" x2="{ox + peak[0]:.1f}" '
                         f'y2="{base - peak[1]:.1f}" stroke="#333" stroke-width="0.8"/>')
        if kind == "bermuda":
            parts.append(poly((x, 2.5), (x, h * 0.96), (x - reach, 2.5)))
        if kind in ("square", "topsail"):
            yards = [0.22, 0.42, 0.6, 0.77, 0.93] if kind == "square" else [0.6, 0.77, 0.93]
            for lo, hi in zip(yards, yards[1:]):
                w_lo, w_hi = 6.0 - 3.5 * lo, 6.0 - 3.5 * hi  # yards shorten towards the top
                parts.append(poly((x - w_lo, h * lo), (x + w_lo, h * lo),
                                  (x + w_hi, h * hi), (x - w_hi, h * hi)))
        parts.insert(0, f'<line x1="{ox + x:.1f}" y1="{base:.1f}" x2="{ox + x:.1f}" '
                        f'y2="{base - h:.1f}" stroke="#333" stroke-width="0.8"/>')
    hull = (f'<path d="M{pt(2, 1)} L{pt(39, 2)} L{pt(35, -6)} L{pt(6, -6)} Z" fill="#555"/>'
            f'<line x1="{ox + 38:.1f}" y1="{base - 2:.1f}" x2="{ox + tip:.1f}" y2="{base - 3:.1f}" '
            f'stroke="#333" stroke-width="0.8"/>')
    return f'<g>{hull}{"".join(parts)}</g>'


def render(root: dict) -> str:
    nodes = list(walk(root))
    size_leaves(nodes)
    measure(root)
    # One level = tallest question box, the connector, the tallest answer label, some air.
    questions = [t for t in nodes if t["kids"]]
    row = (max(t["box_h"] for t in questions) + BUS
           + max(len(t["answer"]) for t in nodes) * LINE + 6)
    leaf_y = MARGIN + (max(t["depth"] for t in questions) + 1) * row
    place(root, MARGIN, row, leaf_y)
    width = root["w"] + 2 * MARGIN
    height = leaf_y + max(t["box_h"] for t in nodes if not t["kids"]) + MARGIN
    # Top-right corner, which the tree leaves empty.
    legend_x = width - MARGIN - 19 - max(len(name) for name, *_ in FAMILIES) * CHAR
    legend_y = MARGIN + 10

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
           f'width="{width:.0f}" height="{height:.0f}" font-family="New Computer Modern, serif" '
           f'font-size="{FONT}">',
           f'<rect width="{width:.0f}" height="{height:.0f}" fill="white"/>']

    for t in nodes:  # edges first, so boxes and labels sit on top
        if not t["kids"]:
            continue
        bottom = t["y"] + t["box_h"]
        bus = bottom + BUS
        xs = [k["x"] for k in t["kids"]]
        out.append(f'<path d="M{t["x"]:.1f},{bottom:.1f} V{bus:.1f} M{min(xs):.1f},{bus:.1f} '
                   f'H{max(xs):.1f}" fill="none" stroke="#888" stroke-width="0.8"/>')
        for k in t["kids"]:
            out.append(f'<line x1="{k["x"]:.1f}" y1="{bus:.1f}" x2="{k["x"]:.1f}" y2="{k["y"]:.1f}" '
                       f'stroke="#888" stroke-width="0.8"/>')
            label_h = len(k["answer"]) * LINE
            top = bus + 4
            out.append(f'<rect x="{k["x"] - text_w(k["answer"]) / 2 - 2:.1f}" y="{top - 1:.1f}" '
                       f'width="{text_w(k["answer"]) + 4:.1f}" height="{label_h + 2:.1f}" fill="white"/>')
            out.append(text_block(k["answer"], k["x"], top, font_style="italic", fill="#555"))

    for t in nodes:
        x0 = t["x"] - t["box_w"] / 2
        if t["kids"]:
            fill, stroke, rx = "white", "#333", 3
        else:
            (fill, stroke), rx = family(t["id"]), 6
        out.append(f'<rect x="{x0:.1f}" y="{t["y"]:.1f}" width="{t["box_w"]:.1f}" height="{t["box_h"]:.1f}" '
                   f'rx="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>')
        if t["kids"]:
            out.append(text_block(t["lines"], t["x"], t["y"] + PAD_Y))
            continue
        # Centre the name in the space above the drawing, which sits on the card's floor.
        icon_top = t["y"] + t["box_h"] - PAD_Y - ICON_H
        name_top = (t["y"] + icon_top - len(t["lines"]) * LINE) / 2
        out.append(text_block(t["lines"], t["x"], name_top, font_weight="bold"))
        if t["plan"]:
            out.append(icon(t["plan"], t["x"], icon_top))

    for i, (name, fill, stroke, _) in enumerate(FAMILIES):
        y = legend_y + i * (LINE + 2)
        out.append(f'<rect x="{legend_x:.1f}" y="{y - 8:.1f}" width="14" height="10" rx="3" '
                   f'fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>')
        out.append(f'<text x="{legend_x + 19:.1f}" y="{y:.1f}">{escape(name)}</text>')

    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    OUT.write_text(render(build(ROOT)))
    print(f"wrote {OUT}")
