// Conclusion section. Included from report.typ.
#import "tcf_common.typ": te, tx
#import "tp_common.typ": tp
#import "../generated/data_overview.typ": data-overview as dov

Our main recommendation to STI is to check the scale of the TCF against the race results and narrow it, for example by raising every TCF to the power #te.b-neg, which keeps the order of the ratings but removes the over-correction we find. Since adding the rig type to the TCF improves the ranking of the ships, STI could also consider taking the rig into account more directly in the rule.

We collected the results of #dov.n-events Tall Ships Races events from #dov.first-year to #dov.last-year, #dov.n-entries entries in total, annotated the vessels that raced most often, and asked whether the TCF levels the playing field.

Largely, it does. Across a fleet from small yachts to the largest square-riggers, a ship with a higher TCF is usually the faster ship on the water ($C("elapsed") = #te.c-elapsed$). The problem is how much the TCF corrects. Its scale is about twice as wide as the differences in speed (calibration slope #te.b, robust to outlying finishes), so the ship with the lower TCF finishes ahead on corrected time in about two of every three pairs ($C("corrected") = #te.c-corrected$). We find the over-correction in every class and in #te.n-legs-over of the #te.n-legs-slope legs with enough finishers to test. It also affects who wins. Class D won #tx.wins-D of the #tx.n-prize-legs legs in the whole fleet, where its share of the entries would give about #tx.wins-exp-D. The square-riggers keep an advantage of about #te.rig-square-tcf% even after the over-correction is removed.

The fix is simple, and its effect is large. Rescaling the TCF with the fitted slope, so that a TCF of 0.80 becomes about #te.tcf80-recal, brings the results close to fair ($C("corrected") = #te.c-recal$). Under the rescaled TCF, #te.n-class-winner of the #te.n-class-groups class wins would go to a different ship, about one in three, and the class podium would change in #te.pct-class-podium% of them. The overall winner of the fleet would change on #te.n-fleet-winner of the #te.n-fleet legs. The class D yachts, which reached the podium only #tx.clean-pod-D-official times as often as their share of the entries, would reach it #tx.clean-pod-D-recal times as often, close to their fair share.

From the annotated characteristics alone we rank the ships nearly as well as the TCF ($C = #tp.c-best$ against #tp.c-tcf), and our predictions over-correct much less. Adding the rig type to the TCF improves the ranking further, to #tp.c-tcf-rig, so the TCF does not fully capture the rig. The TCF is a good measure of which ships are fast; its scale, not its order, tilts the races against the faster, modern yachts.
