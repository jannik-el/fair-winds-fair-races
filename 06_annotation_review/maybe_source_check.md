# Source check: Maybe (vessel_id 279)

Written 2026-11-07. Triggered by the annotation note on Adam's row for Maybe:
*"Claude flagged the Sail Area to be way too large for a ship this size. Also
uncertainty if the length is with or without the bowsprit."* Both doubts are
justified. Acting on this check, `sail_area_m2` for Maybe is now NULL: a
re-annotation was appended to `__data_store/__annotations/jannik.jsonl` and the
database rebuilt. Adam's original row is kept in `vessel_annotation` with
`is_current = 0`, so the 680 figure and where it came from stay on record.

## What the annotation claimed (Adam's row, before this check)

| field | value | source recorded in `vessel_annotation` |
|---|---|---|
| rig | Ketch | rig tree + windseeker |
| loa_m | 22.000463966559 | maybe-sailing.com |
| sail_area_m2 | 680 | windseeker.org |
| displacement_t | 88 | windseeker.org |
| beam_m | 6.0 | windseeker.org |
| draught_m | 3.2 | windseeker.org |
| gt | NULL | — |

## Verdict per field

| field | verdict |
|---|---|
| rig = Ketch | **correct** — gaff ketch, unanimous across every source and visible in our own image |
| beam = 6.0 m | **correct** — WoodenBoat's register gives 20'0" = 6.10 m independently |
| draught = 3.2 m | **correct** — WoodenBoat gives 10'6" = 3.20 m independently |
| displacement = 88 t | **plausible, one source** — WoodenBoat gives "Gross Displacement 103", so the right order of magnitude but not confirmed; it may also be a tonnage rather than a displacement |
| loa_m = 22.0 m | **mislabelled** — this is the *hull* length, not length over all |
| sail_area = 680 m² | **almost certainly wrong** — single uncorroborated source, and roughly 1.5–2× what the ship can carry |

## 1. The sail area

680 m² traces back to one spec block, which windseeker.org and an Alamy stock-photo
caption reproduce word for word (same list, same "Date built: 1933", same
"Height of mast: 24,7m"). No independent source gives a sail area at all:
maybe-sailing.com (the operator) says only that she has 7 sails, Sail Training
International, National Historic Ships, WoodenBoat, Tall Ships Network and
shipspottersteve all omit it. So this is one claim, not a consensus.

It is also out of range. Against our own annotated fleet:

* sail area / hull-length² puts Maybe at 1.40, versus 0.38–0.89 for every other
  ketch of 18–27 m in the set (Vahine 0.89, Alba Explorer 0.80, Jens Krogh 0.38).
* sail area / displacement^(2/3) — the power-to-weight number that actually
  limits a sail plan — puts her at 34.4. The comparable heavy classic gaff
  ketches sit at 16–17: **Wyvern** (1897, 18.2 m, 59 t, 253 m²) at 16.7 and
  **Urania** (26.9 m, 80 t, 305 m²) at 16.4. The only vessels above 30 in our
  table are light modern hulls (Vahine, Alba Explorer), which Maybe is not.
* 680 m² would be more canvas than *Shtandart*, a 34.5 m full-rigged ship of
  220 t (660 m²), and 76% of *Oosterschelde*'s 891 m² on 24% of her displacement.

Scaling Wyvern's ratio to Maybe's 88 t gives ≈ 340 m²; a sail-plan estimate from
her 25 m main mast and seven sails gives ≈ 400–450 m². **The true figure is
likely 350–450 m².** Until a real source turns up, the honest value is NULL,
not 680.

## 2. The length

`loa_m` for Maybe is 22.000463966559 — that is Sail Training International's
**"Length of hull"** field verbatim (72.18 ft converted), and
`vessel_metrics.csv` even records the source as `sti_hull_length`. Her length
over all is longer:

* shipspottersteve: "Overall she is 22m long **(+ bowsprit)**"
* sail.nl: total length **30 m**
* Tall Ships Network: LOA **24 m**
* WoodenBoat: LOA 72'0" (21.95 m), LWL 63'8" — i.e. hull again

maybe-sailing.com's "22m in length overall" (the source we cited) is the odd one
out and conflicts with the other operator-adjacent listings. So the stored number
is defensible as a hull length but is mislabelled as LOA, and the real LOA is
somewhere around 28–30 m with the bowsprit.

This is not only Maybe: **66 of the vessels in `vessel_metrics.csv` have
`loa_m_source = sti_hull_length`**, while 33 come from Wikipedia, which generally
*does* mean length over all. The column mixes two different measurements, which
matters for any model that uses length as a size proxy.

## 3. Other inconsistencies found in passing

* **Build year.** 1929 (National Historic Ships, sail.nl, Tall Ships Network,
  shipspottersteve, maybe-sailing's history text) vs 1933 (Sail Training
  International, windseeker, WoodenBoat, Sail Training Ireland, and
  maybe-sailing's own spec box). Our `year_built` is NULL, so nothing is wrong
  yet — but 1929 has the better sources, and the 1933 cluster looks like it
  descends from the same spec block as the 680 m².
* **Mast height.** maybe-sailing 25 m, shipspottersteve 25.7 m, windseeker/Alamy
  24.7 m, STI 20.000975969598 m (= 65.62 ft, their "Height" field). We do not
  store this, but STI's height field is not the mast height if we ever want it.
* **National Historic Ships register (entry 3600)** gives length 9.42 m and beam
  0.05 m. Those are plainly broken; do not use that page for dimensions.

## Recommendation

1. ~~Set `sail_area_m2` to NULL for Maybe~~ — **done**, see the note at the top.
   Maybe is no longer one of the vessels carrying a sail area figure.
2. Rename or re-source the length: either call the column `hull_length_m`, or
   keep `loa_m` and add the ~28–30 m sparred length where a source supports it.
   Decide this fleet-wide, not just for Maybe.
3. Treat `displacement_t = 88` as single-source.

## Sources

* https://www.maybe-sailing.com/ship/maybe/ (operator)
* https://www.windseeker.org/ship/maybe/ (origin of the 680 m²)
* https://sailtraininginternational.org/vessel/maybe/ (hull length 22.0004 m, class B, 1933)
* https://www.shipspottersteve.com/blog/maybe-1929 (22 m + bowsprit, 6 m, 3.2 m, mast 25.7 m)
* https://www.woodenboat.com/register-wooden-boats/maybe (LOA 72'0", LWL 63'8", beam 20'0", draft 10'6", disp 103)
* https://www.nationalhistoricships.org.uk/register/3600/maybe (built 1929, De Vries Lentsch; dimensions unusable)
* https://sail.nl/en/ships/maybe-sailing (total length 30 m)
* https://tallshipsnetwork.com/?p=1180 (LOA 24 m, 1929, class B)
* https://www.sailtrainingireland.com/vessels/ (1933, 12 trainees)
