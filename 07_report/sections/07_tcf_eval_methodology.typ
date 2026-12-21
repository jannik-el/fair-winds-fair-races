// Stage 4: evaluating the TCF, methodology. Included from report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

== TCF Evaluation <sec-tcf-eval>

A rule of rating levels the playing field if it does two things: it ranks the ships by their speed, and after the correction a ship's rating no longer predicts how it places. We test both with the concordance index, measure the size of the correction with a calibration slope, and then ask which ships and groups gain. We provide more detail in @sec-app-tcf in the appendix.

=== Concordance

The concordance index (Harrell's C) @harrell-1982 measures the share of pairs of ships in the same leg that a score puts in the right order. Against elapsed time, $C("elapsed")$ measures whether the TCF knows which ships are fast. $C("elapsed")$ = 1 is a perfect ranking, 0.5 no better than random. Then using the concordance index on corrected time, $C("corrected")$, we measure whether the correction is fair. Ideally, a fair TCF leaves no order behind, so the target is 0.5. Below 0.5 the ships with a low TCF finish ahead and the correction is too strong, above 0.5 it is too weak. We pool C over legs by summing pairs, and take 95% intervals from a bootstrap over whole events (2,000 resamples), since the legs of an event share ships and ratings.

=== Censoring <sec-tcf-censoring>

About a third of the finishes stopped at the time limit (@sec-race-times). Dropping them would remove mostly slow ships, so we treat them as right-censored. A censored ship can be the slower ship of a pair but never the faster one. On corrected time we censor it at TCF $times$ its elapsed time, the lowest corrected time it could have reached. We never estimate when a stopped ship would have finished, because the concordance needs only the order within each pair. A ship that finished before the limit is faster than one still racing, whatever the latter's true time. A pair in which the clean ship's time exceeds the stopped ship's lower bound has no known order and is left out. The concordance thus uses #te.n-clean clean and #te.n-censored censored finishes on #te.n-legs legs of #te.n-events events. To test its robustness, we repeat it without the censored ships, with the retired ships as censored, within and between classes, and leaving out one event at a time.

=== Calibration Slope <sec-tcf-slope>

The concordance shows whether the TCF over-corrects, but not by how much. We use a calibration slope to find this. An exact TCF would give every ship in a leg the same corrected time apart from noise, so the elapsed time would be inversely proportional to the TCF. Within each leg $r$ we therefore fit

$ log("elapsed"_(i r)) = alpha_r + b log("TCF"_i) + epsilon_(i r) , $ <eq-slope>

where $alpha_r$ absorbs the length and weather of the leg and $b$ is the calibration slope. An exact TCF gives $b = -1$. A slope between $-1$ and 0 means the TCF spreads the ships further apart than their speeds differ (over-correction), and a slope below $-1$ means not far enough (under-correction). We fit $b$ by least squares on the clean finishes, with standard errors clustered by event, and in two variants: with a fixed effect per leg and class, and as a censored (Tobit) regression that keeps the stopped ships. We also fit it per class, per period and per leg. If $b$ differs from $-1$, the TCF with the right scale is $"TCF"^(-b)$, so we rescale every TCF this way, with $b$ fitted on the other events only, and count how often the winners change.

A least-squares slope is sensitive to single unusual finishes, such as a ship that caught a wind shift, which is why handicap systems guard against them (@sec-evaluating-handicaps). We therefore also fit the slope by least absolute deviations, after trimming outlying finishes, without the legs with the widest spread, and as the median of the per-leg slopes. Finally, to test whether the over-correction depends on the conditions, we let the slope vary with the mean wind, the mean wave height and the log course distance of the leg, which gives the change in $b$ per standard deviation of each condition.

=== Advantaged and Disadvantaged Vessels <sec-tcf-ships>

We call a ship's _advantage_ how far ahead of the mean of its leg it finishes on log corrected time, so it is positive when the ship finishes ahead. If the TCF levels the field, no ship and no type of ship should have an advantage on average. We measure it at two levels, and at each we separate the part that comes from the scale of the TCF from the part that does not.

For types of ship, we regress the log corrected time on rig family (square-rigged, gaff or topsail, with Bermudan as reference) and log LOA, with a fixed effect per leg, once without and once with log TCF. If a group's advantage disappears once the TCF is in the model, it comes only from the group's low TCFs and the over-correction of those, not from the rig itself.

For single ships, following the boat-type statistics of World Sailing @nordenstrom-2002, we average the advantage over each ship's events, both as published and net of the scale of the TCF (on the residuals of @eq-slope). We shrink it towards zero for ships with few events, test whether it persists over time, and report the ships with at least #tx.ship-min-events events. An advantage mixes the rating with the crew, so it shows which ships keep doing better or worse than the rule expects, but not why.

=== Prize Share <sec-tcf-prizes>

If the TCF levels the field, a group of ships should win in proportion to its share of the entries. For every leg we count the wins and top-three places (_podiums_) of each class and rig family, in the official ranking of the whole fleet and within the class, where STI awards the prizes, and divide them by the number expected if the order within each leg were random. We repeat the podium count on the clean finishes with the rescaled TCF. A group can also win more because its crews are better, so a ratio above 1 is not by itself proof of an unfair rating.
