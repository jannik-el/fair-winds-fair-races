// Conclusion section. Included from report.typ.
#import "tcf_common.typ": te
#import "tp_common.typ": tp
#import "../generated/data_overview.typ": data-overview as dov

We collected the results of #dov.n-events Tall Ships Races events from #dov.first-year to #dov.last-year, #dov.n-entries entries in total, and annotated the characteristics of the vessels that raced most often. With this dataset we evaluated whether the time correction factor corrects fairly.

Our main finding is that the TCF knows which ships are fast, but corrects too much. It orders the ships by elapsed time well, with $C("elapsed") = #te.c-elapsed$, but on corrected time the ship with the lower TCF finishes ahead in about two of every three pairs, with $C("corrected") = #te.c-corrected$ instead of the fair 0.5. The calibration slope of #te.b shows that the TCF scale is about twice as wide as the differences in speed: a ship rated 10% faster is only about #te.speedup% faster on the water. The over-correction holds in every class, is strongest in classes A and B, and has weakened in the legs since 2022. Rescaling the TCF with the fitted slope raises $C("corrected")$ from #te.c-official to #te.c-recal, close to fair, but would change the class winner in #te.pct-class-winner% of the class results.

The over-correction favours the ships with a low TCF, i.e. the slower traditional ships. Gaff and topsail rigs finish about #te.rig-gaff% better on corrected time than Bermudan rigs, which the over-correction explains entirely, while the square-riggers keep an advantage of about #te.rig-square-tcf% even with the TCF in the model. The weather on a leg does not change the over-correction.

From the annotated characteristics alone we can rank the ships nearly as well as the TCF ($C = #tp.c-best$ against #tp.c-tcf), and our predictions over-correct much less. Adding the rig type to the TCF improves the ranking further, to #tp.c-tcf-rig, so the TCF does not fully capture the rig. Overall, the TCF is a good measure of which ships are fast, but it does not yet level the playing field: its scale, not its order, tilts the Tall Ships Races against the faster, modern yachts.
