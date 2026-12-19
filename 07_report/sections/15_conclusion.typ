// Conclusion section. Included from report.typ.
#import "tcf_common.typ": te, tx
#import "tp_common.typ": tp
#import "../generated/data_overview.typ": data-overview as dov

We collected the results of #dov.n-events Tall Ships Races events from #dov.first-year to #dov.last-year, #dov.n-entries entries in total, annotated the vessels that raced most often, and asked whether the TCF levels the playing field.

It does not, quite. The TCF knows which ships are fast ($C("elapsed") = #te.c-elapsed$), but its scale is about twice as wide as the differences in speed (calibration slope #te.b, robust to outlying finishes), so the ship with the lower TCF finishes ahead on corrected time in about two of every three pairs ($C("corrected") = #te.c-corrected$). The over-correction holds in every class and shows in who wins: class D won #tx.wins-D of #tx.n-prize-legs legs against #tx.wins-exp-D expected. Rescaling the TCF with the fitted slope brings the results close to fair ($C("corrected") = #te.c-recal$), but would change the class winner in #te.pct-class-winner% of the class results. The square-riggers keep an advantage of about #te.rig-square-tcf% beyond the over-correction.

From the annotated characteristics alone we rank the ships nearly as well as the TCF ($C = #tp.c-best$ against #tp.c-tcf), and our predictions over-correct much less. Adding the rig type to the TCF improves the ranking further, to #tp.c-tcf-rig, so the TCF does not fully capture the rig. The TCF is a good measure of which ships are fast; its scale, not its order, tilts the races against the faster, modern yachts.
