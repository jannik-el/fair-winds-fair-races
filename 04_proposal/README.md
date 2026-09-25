# Project proposal

The Data in the Wild proposal, written in [Typst](https://typst.app/docs/).
`proposal.typ` is the source; `proposal.pdf` is built from it and committed so
teammates can read it without a Typst toolchain.

**If you edit `proposal.typ`, rebuild and commit the PDF too**, otherwise the
two drift apart and whoever opens the PDF reads a stale draft.

## Install

First install and set it up and then go from there. 

## Build

From this directory:

```bash
typst compile --root .. proposal.typ
```

Writes `proposal.pdf` next to the source. Takes about 3 seconds.

While editing, let it rebuild on every save instead:

```bash
typst watch --root .. proposal.typ
```

**`--root ..` is required, not optional.** Typst sandboxes file access to the
project root, which defaults to the directory of the source file. The banner
image lives in `__assets/` at the repo root, so without the flag the build dies
with *"path would escape the project root"*.

## Editing in VS Code

Install the **Tinymist Typst** extension (search the marketplace for
"Tinymist"). It gives syntax highlighting, errors inline, and a live preview
pane that tracks your cursor position in the PDF — much better than running
`typst watch` and refreshing a viewer by hand.

## Syntax, as used in this document

Typst splits into *markup* (plain prose) and *code* (prefixed with `#`).
Everything in this proposal is one of these:

| What | How |
|---|---|
| Section heading | `= Motivation` — one `=` per level |
| Bold / italic | `*corrected time*` / `_like this_` |
| Inline code | `` `pdfplumber` `` |
| Em dash | `---` (three hyphens; `--` gives an en dash) |
| Bullet list | lines starting with `- ` |
| Link | `#link("https://...")[text]` |
| Image | `#image("../__assets/x.jpg", width: 100%, height: 5.5cm, fit: "cover")` |

The top five lines are global styling, applied to the whole document:

```typst
#set page(paper: "a4", margin: (x: 1.8cm, y: 1.6cm))
#set text(font: "New Computer Modern", size: 9.5pt)
#set par(justify: true, leading: 0.55em)
#show heading: set text(size: 10pt)
#show heading: set block(above: 0.9em, below: 0.45em)
```

`#set` changes a default from that point on. `#show heading: set ...` is a rule
that restyles every heading in the document. To make the whole thing bigger or
smaller, change `size` on line 2 — everything else is relative to it.

One-off overrides use `#text(...)[...]`, as in the title block, and `#v(0.4em)`
inserts vertical space (a negative value pulls things closer together).

## Page limit

The proposal is meant to fit **one page**. It currently does, but only just —
the tight `leading`, the 9.5pt body and the narrow margins are all load-bearing.
If you add a paragraph, something else has to give. Check with:

```bash
typst compile --root .. proposal.typ && pdfinfo proposal.pdf | grep Pages
```

The banner is the easiest thing to trade away for space: it is
`height: 5.5cm` on line 21, and 5.5 cm is the **maximum that still fits on one
page** (5.6 cm spills to two). Shrink it before you start cutting prose.
