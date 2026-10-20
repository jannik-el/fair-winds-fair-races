"""Rig types and the yes/no question tree that leads a non-sailor to one of them.

A node is either a question (a key in TREE) or a leaf (a value in RIGS). Each
question lists its answers as (label, next node). Every question also gets an
"I can't tell" answer in the app, which leads to UNSURE.
"""

from __future__ import annotations

RIGS = [
    "Full-rigged ship",
    "Barque",
    "Barquentine",
    "Brig",
    "Brigantine",
    "Topsail schooner",
    "Gaff schooner",
    "Bermuda/staysail schooner",
    "Ketch",
    "Yawl",
    "Bermuda sloop",
    "Gaff sloop/cutter",
    "Other",
    "Unsure",
]
UNSURE = "Unsure"

ROOT = "masts"

# Square sails hang from horizontal spars (yards) across the mast and look like
# stacked rectangles from the side. Fore-and-aft sails run along the length of
# the ship: triangles, or four-sided sails with a spar (gaff) at the top.
TREE: dict[str, dict] = {
    "masts": {
        "question": "How many masts does the vessel have?",
        "help": "Count the vertical poles. The bowsprit sticking out of the front does not count.",
        "answers": [("One", "one_mainsail"), ("Two", "two_square"), ("Three or more", "many_square")],
    },
    # ---- one mast
    "one_mainsail": {
        "question": "What shape is the mainsail (the sail behind the mast)?",
        "help": "Bermuda: a triangle running up to the top of the mast, like most modern yachts. "
                "Gaff: four-sided, with a spar (gaff) along its top edge, often with a topsail above it.",
        "answers": [("Triangular (Bermuda)", "Bermuda sloop"),
                    ("Four-sided with a top spar (gaff)", "Gaff sloop/cutter")],
    },
    # ---- two masts
    "two_square": {
        "question": "Does either mast carry square sails (rectangular sails hung from horizontal yards)?",
        "help": "Look for horizontal spars across the mast with rectangular sails stacked on them.",
        "answers": [("Yes", "two_both_square"), ("No, all sails run along the ship", "two_fa_heights")],
    },
    "two_both_square": {
        "question": "Are BOTH masts square-rigged (yards on the front and the rear mast)?",
        "help": "A brig has stacks of rectangles on both masts. If only the front mast has yards, answer no.",
        "answers": [("Yes, both", "Brig"), ("No, only the front mast", "two_fore_full")],
    },
    "two_fore_full": {
        "question": "Is the front mast square-rigged all the way down, or only near the top?",
        "help": "Brigantine: rectangles from the deck up. Topsail schooner: a large fore-and-aft "
                "(gaff) sail low down, with only one or two square sails above it.",
        "answers": [("All the way down", "Brigantine"), ("Only topsails, gaff sail below", "Topsail schooner")],
    },
    "two_fa_heights": {
        "question": "Is the rear mast as tall as or taller than the front mast?",
        "help": "Schooners have the taller mast at the back (or equal). Ketches and yawls have a "
                "short mast at the back (the mizzen).",
        "answers": [("Yes, rear is as tall or taller", "schooner_sails"), ("No, rear is shorter", "mizzen_position")],
    },
    "mizzen_position": {
        "question": "Where is the short rear mast: ahead of the steering wheel/rudder, or right at the stern behind it?",
        "help": "Ketch: the rear mast stands well inside the deck and its sail is fairly big. "
                "Yawl: it is a small mast right at the back, often with a tiny sail overhanging the stern.",
        "answers": [("Ahead of the rudder, fair-sized sail", "Ketch"), ("Right at the stern, tiny sail", "Yawl")],
    },
    "schooner_sails": {
        "question": "What shape are the main sails?",
        "help": "Gaff: four-sided sails with a spar along the top edge. Bermuda/staysail: triangles "
                "running up to the masthead, or sails set on stays between the masts.",
        "answers": [("Four-sided with a top spar (gaff)", "Gaff schooner"),
                    ("Triangular / staysails", "Bermuda/staysail schooner")],
    },
    # ---- three or more masts
    "many_square": {
        "question": "Does any mast carry square sails (rectangular sails hung from horizontal yards)?",
        "help": "Look for horizontal spars across the masts with rectangular sails stacked on them.",
        "answers": [("Yes", "many_all_square"), ("No, all sails run along the ship", "schooner_sails")],
    },
    "many_all_square": {
        "question": "Are ALL masts square-rigged, including the rearmost one?",
        "help": "A full-rigged ship has yards on every mast. Check the last mast carefully: "
                "it often carries a gaff sail (spanker) low down, but also yards above it.",
        "answers": [("Yes, all of them", "Full-rigged ship"), ("No", "many_which_square")],
    },
    "many_which_square": {
        "question": "Which masts are square-rigged?",
        "help": "Barque: every mast except the last. Barquentine: only the front mast.",
        "answers": [("All except the rearmost", "Barque"), ("Only the front mast", "many_fore_full")],
    },
    "many_fore_full": {
        "question": "Is the front mast square-rigged all the way down, or only near the top?",
        "help": "Barquentine: rectangles from the deck up. Topsail schooner: a large gaff sail low "
                "down, with only one or two square sails above it.",
        "answers": [("All the way down", "Barquentine"), ("Only topsails, gaff sail below", "Topsail schooner")],
    },
}


def is_leaf(node: str) -> bool:
    return node not in TREE


def to_dot(path: list[str] | None = None) -> str:
    """Graphviz source of the whole tree; nodes on `path` are highlighted."""
    on_path = set(path or [])
    lines = ['digraph rig {', '  rankdir=LR; node [fontname="Helvetica", fontsize=10];',
             '  edge [fontname="Helvetica", fontsize=9];']
    leaves = set()
    for node, spec in TREE.items():
        style = ', style=filled, fillcolor="#ffe8a3"' if node in on_path else ""
        lines.append(f'  "{node}" [shape=box, label="{_wrap(spec["question"])}"{style}];')
        for label, nxt in spec["answers"]:
            lines.append(f'  "{node}" -> "{nxt}" [label="{_wrap(label, 20)}"];')
            if is_leaf(nxt):
                leaves.add(nxt)
    for leaf in sorted(leaves):
        fill = "#9be59b" if leaf in on_path else "#dff5df"
        lines.append(f'  "{leaf}" [shape=ellipse, style=filled, fillcolor="{fill}"];')
    lines.append("}")
    return "\n".join(lines)


def _wrap(text: str, width: int = 28) -> str:
    words, lines, line = text.replace('"', "'").split(), [], ""
    for word in words:
        if line and len(line) + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return "\\n".join(lines + [line])
