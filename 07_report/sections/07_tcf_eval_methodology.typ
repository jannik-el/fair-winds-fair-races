// Stage 4: evaluating the TCF, methodology. Included from report.typ.
#import "tcf_common.typ": te, tx, xref, xcite

The fourth stage answers our first research question: does the TCF level the playing field?

== TCF Evaluation <sec-tcf-eval>

A rule of rating levels the playing field if it knows which ships are fast and, after the correction, leaves no trace of that knowledge. We test both with the concordance index, measure the size of the correction with a calibration slope, and then ask which ships and groups gain. @sec-app-tcf in the appendix gives the details.

=== Concordance

The concordance index (Harrell's C) @harrell-1982 is the share of pairs of ships in the same leg that a score puts in the right order, with ties counting half. Against elapsed time, $C("elapsed")$ measures whether the TCF knows which ships are fast: 1 is a perfect ranking, 0.5 no better than chance. Against corrected time, $C("corrected")$ measures whether the correction is fair: a fair TCF leaves no order behind, so the target is 0.5. Below 0.5 the ships with a low TCF finish ahead and the correction is too strong (_over-correction_), above 0.5 it is too weak. We pool C over legs by summing pairs, and take 95% intervals from a bootstrap over whole events (2,000 resamples), since the legs of an event share ships and ratings.

=== Censoring <sec-tcf-censoring>

About a third of the finishes stopped at the time limit (@sec-race-times). Dropping them would remove mostly slow ships, so we treat them as right-censored: a censored ship can be the slower ship of a pair but never the faster one. On corrected time we censor it at TCF $times$ its elapsed time, the lowest corrected time it could have reached. We never estimate when a stopped ship would have finished, because the concordance needs only the order within each pair: a ship that finished before the limit is faster than one still racing, whatever the latter's true time. A pair in which the clean ship's time exceeds the stopped ship's lower bound has no known order and is left out. The concordance thus uses #te.n-clean clean and #te.n-censored censored finishes on #te.n-legs legs of #te.n-events events. To test its robustness, we repeat it without the censored ships, with the retired ships as censored, on the text-layer rows only, within and between classes, and leaving out one event at a time.

=== Calibration Slope <sec-tcf-slope>

The concordance shows whether the TCF over-corrects, the calibration slope by how much. An exact TCF would give every ship in a leg the same corrected time apart from noise, so the elapsed time would be inversely proportional to the TCF. Within each leg $r$ we therefore fit

$ log("elapsed"_(i r)) = alpha_r + b log("TCF"_i) + epsilon_(i r) , $ <eq-slope>

where $alpha_r$ absorbs the length and weather of the leg and $b$ is the calibration slope. An exact TCF gives $b = -1$. A slope between $-1$ and 0 means the TCF spreads the ships further apart than their speeds differ (over-correction), a slope below $-1$ not far enough (@fig-tcf-eval-slope-explainer). We fit $b$ by least squares on the clean finishes, with standard errors clustered by event, and in two variants: with a fixed effect per leg and class, and as a censored (Tobit) regression that keeps the stopped ships. We also fit it per class, per period and per leg. If $b$ differs from $-1$, the TCF with the right scale is $"TCF"^(-b)$, so we rescale every TCF this way, with $b$ fitted on the other events only, and count how often the winners change.

#figure(
  image("../generated/tcf_eval_slope_explainer.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [The calibration slope. Each grey dot is a clean finish, with log TCF and log time relative to the average of its leg. (a) Log elapsed time: an exact TCF ($b = -1$, dashed) would put the ships on the line where a 10% higher TCF means 10% less time. Our fitted slope ($b = #te.b$) is flatter, so high-TCF ships are not as much faster as their TCF assumes: over-correction. A steeper slope ($b = -1.5$, illustrative) would be under-correction. (b) The same on log corrected time, which adds log TCF to log elapsed, so each slope becomes $b + 1$.],
) <fig-tcf-eval-slope-explainer>

Single finishes, such as a ship that caught a wind shift, can pull a least-squares slope, which is why handicap systems guard against them (@sec-evaluating-handicaps). We therefore also fit the slope by least absolute deviations, after trimming outlying finishes, without the legs with the widest spread, and as the median of the per-leg slopes.

=== Advantaged and Disadvantaged Vessels

To see which ships gain, we regress the log corrected time on rig family (square-rigged, gaff or topsail, with Bermudan as reference) and log LOA, with a fixed effect per leg, once without and once with log TCF. An advantage that disappears once the TCF is in the model is the over-correction acting through that group's low TCFs. Finally we interact log TCF with the mean wind and wave height on the leg and its log course distance, which gives the change in $b$ per standard deviation of each condition.

=== Ship Effects <sec-tcf-ships>

Following the boat-type statistics of World Sailing @nordenstrom-2002, we compare each ship's performance on corrected time with what its rating expects. A ship's _advantage_ is how far ahead of the mean of its leg it finishes on log corrected time, averaged over its events, so it is positive when the ship finishes ahead. We compute it as published and net of the scale of the TCF (on the residuals of @eq-slope), shrink it towards zero for ships with few events, and test whether it persists over time. We report the ships with at least #tx.ship-min-events events. An advantage mixes the rating with the crew, so it shows which ships keep doing better or worse than the rule expects, but not why.

=== Prize Share <sec-tcf-prizes>

If the TCF levels the field, a group of ships should win in proportion to its share of the entries. For every leg we count the wins and top-three places (_podiums_) of each class and rig family, in the official ranking of the whole fleet and within the class, where STI awards the prizes, and divide them by the number expected if the order within each leg were random. We repeat the podium count on the clean finishes with the rescaled TCF. A group can also win more because its crews are better, so a ratio above 1 is not by itself proof of an unfair rating.
