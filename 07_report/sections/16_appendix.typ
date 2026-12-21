// Appendix section. Included from report.typ.

#import "../generated/vessel_examples.typ": vessel-examples
#import "tcf_common.typ": te, tx, xref
#import "../generated/class_competitors.typ": competitors
#import "../generated/vessel_events.typ": vessel-events
#import "../generated/elapsed_distribution.typ": elapsed
#import "../generated/tcf_method.typ": tcf-method as tm

== Details of the TCF Evaluation <sec-app-tcf>

*Concordance.* We compute C against a time $T$, either the elapsed or the corrected time, over the pairs of ships $i, j$ in one leg. A pair is comparable when we know that ship $i$'s time is shorter than ship $j$'s,

$ w_(i j)(T) = delta_i thin bb(1)[T_i < T_j] , $ <eq-comparable>

where $bb(1)[dot]$ is 1 when the condition holds and 0 otherwise, and $delta_i = 1$ when ship $i$'s time is observed and 0 when it is censored (see below). A comparable pair is concordant when the faster ship $i$ also has the higher TCF.

$ n_"comparable" (T) &= sum_(i, j) w_(i j)(T) , \
  n_"concordant" (T) &= sum_(i, j) w_(i j)(T) thin bb(1)["TCF"_i > "TCF"_j] , \
  n_"tied" (T) &= sum_(i, j) w_(i j)(T) thin bb(1)["TCF"_i = "TCF"_j] . $

C is then the share of comparable pairs that the TCF puts in the right order, with a tie in TCF counting half:

$ C(T) = (n_"concordant" (T) + 1/2 thin n_"tied" (T)) / (n_"comparable" (T)) . $ <eq-concordance>

*Censoring.* A stopped ship enters the concordance only when it has a TCF, i.e. a printed rating or a clean finish in another leg of the same event. We never compare two censored ships, and we do not use a stopped ship's official corrected time, which STI computes from the distance still to go @sti-rules-2025[rule 20.3].

*Robust slopes.* Least squares lets single finishes pull the slope, for example a ship that caught a wind shift or took a penalty. Nordenstrøm removes such finishes before rating boats @nordenstrom-2002, and the RYA has moved the Portsmouth Yardstick to medians for the same reason @rya-py-2025. We therefore also fit @eq-slope by least absolute deviations (a median regression with a fixed effect per leg, by iteratively reweighted least squares), after removing in two rounds the finishes more than #tx.trim-k robust standard deviations (1.4826 times the median absolute deviation of the leg) from their leg's fit, without the 10% of legs with the widest spread of residuals, and as the median of the per-leg slopes. The intervals come from the event bootstrap (#tx.n-boot resamples) for the median-based fits, and from standard errors clustered by event otherwise.

*Rig families.* The families group the rig types by their main sails, so they differ from the groups in #xref(<fig-rig-tree>, [the annotation]), which go by how many square sails a ship carries: the brigantine and barquentine count as square-rigged, the topsail schooner, whose main sails are gaff sails, as gaff, and the ketch and yawl as Bermudan, although a few of them carry gaff sails.

*Ship effects.* The handicap statistics of World Sailing compare each boat type's average performance on the water with its rating @nordenstrom-2002. We do the same per ship. For every clean finish on a leg with at least three clean finishes, we take the log corrected time relative to the mean of its leg and average it per ship and event, since the legs of an event share a rating, a crew and a season. A ship's _advantage_ is minus the mean of its ship-event values, so it is positive when the ship finishes ahead of the fleet on corrected time. We compute it twice: as published, and net of the scale of the TCF, where we replace the corrected time by the residual of @eq-slope, i.e. the elapsed time relative to what the leg and the fitted slope predict. The standard error of an advantage comes from the spread of the ship-event values, pooled over all ships with at least two events. Because the average of a ship with few events is noisy, we shrink each advantage towards zero by the factor $tau^2 \/ (tau^2 + s_i^2)$, where $s_i$ is the ship's standard error and $tau^2$ the variance between ships, estimated by the method of moments (an empirical Bayes estimate). To test whether the advantages persist, we split each ship's events, in year order, into two alternating halves and correlate the halves across ships. We report the ships with at least #tx.ship-min-events events. An advantage mixes the rating with the crew, since a well-sailed ship also finishes ahead, so it shows which ships keep doing better or worse than the rule expects, but not why.

*Prize share.* If the TCF levels the field, every entry has the same chance of a place, so a group of ships should win in proportion to its share of the entries. For every leg we count the wins and the top-three places (_podiums_) of each class and rig family in the official ranking of the whole fleet, and of each rig family in the ranking within the class, on which STI awards the prizes. This uses all ranked finishes, including the ships scored at sea, and leaves out the 2023 sprint ranking, which ranks the same ships as the full leg. We divide a group's places by the places it would get if the order within each leg were random, i.e. its share of the leg's entries times the number of places, and sum over legs. Under a random order, a group's places in a leg follow a hypergeometric distribution, from which we draw 2,000 times for the 95% range of this ratio and a two-sided p-value. We then repeat the podium count by class on the clean finishes, once with the official corrected time and once with the rescaled TCF. A group can also win more because its crews are better, so a ratio above 1 is not by itself proof of an unfair rating.

== Further Figures

#figure(
  vessel-examples,
  kind: image,
  caption: [Three annotated vessels, one each from classes A, B and C. "–" means the annotators found no value.],
) <fig-vessel-examples>

#figure(
  image("../../__assets/annotation-app.png", width: 100%),
  caption: [The annotation app. The annotator enters each value with its source URL; they choose the rig
    directly or by answering the decision tree (@fig-rig-tree).],
) <fig-app>

#figure(
  image("../generated/tcf_eval_slope_robust.svg", width: 100%),
  caption: [Calibration slope under the robust variants of @sec-tcf-slope, with 95% intervals (event bootstrap for the median-based fits, clustered by event otherwise; none for the censored fit). Dashed: exact correction.],
) <fig-tcf-eval-slope-robust>

#figure(
  image("../../05_annotation/rig-tree.svg", width: 100%),
  placement: top,
  scope: "parent",
  caption: [Decision tree annotators follow to assign a rig type. Every question also offers "I can't tell", which is
    omitted here.],
) <fig-rig-tree>

#figure(
  image("../generated/class_competitors.svg", width: 100%),
  caption: [Competing vessels per class at every event. We count each vessel once per event, in
    the class it raced in most often there; "?" is no class printed. The number after a bar is the
    event's total; the black tick marks the vessels that finished at least one leg, and "% fin." their share of the fleet. We label the main Tall Ships Races by year alone.],
) <fig-class-competitors>

#figure(
  image("../generated/vessel_events.svg", width: 100%),
  caption: [Number of events each of the #vessel-events.n vessels took part in. A vessel counts
    for an event when it entered at least one of its legs, whether it finished or not. Logarithmic count axis.],
) <fig-vessel-events>

#figure(
  image("../generated/elapsed_distribution.svg", width: 100%),
  caption: [Duration of the #elapsed.n-legs legs, as the median real elapsed time of each
    leg's finishers. We leave out the finishes at the time limit and legs with fewer than
    #elapsed.min-finishers real times.],
) <fig-elapsed>

#figure(
  image("../generated/tcf_method.svg", width: 100%),
  caption: [Distribution of the TCF, one per ship and event, stacked by whether the results print
    it or we compute it from the elapsed and corrected times. The line is a kernel density
    estimate of all of them, scaled to ship-events per bin, and the dashed line their mean
    (#tm.mean). We name the lowest and highest TCF, and draw the #tm.n-computed-out computed value outside
    the axis in the edge bin.],
) <fig-tcf-method>

#figure(
  image("../generated/tcf_eval_ships.svg", width: 100%),
  caption: [Advantage of each ship with at least #tx.ship-min-events events, i.e. how far ahead of its leg's average it typically finishes on corrected time. Each row is one ship, sorted by its advantage. The filled dot is the advantage net of the calibration slope, shrunk towards zero, with its 95% interval as a grey bar. The hollow dot is the same ship on the official corrected time, so the distance between the two shows how much of the advantage comes from the scale of the TCF. Colour gives the class. Positive means the ship finishes ahead of the fleet.],
) <fig-tcf-eval-ships-all>

#figure(
  image("../generated/tcf_eval_robustness.svg", width: 100%),
  caption: [Pooled $C("corrected")$ with 95% event-bootstrap intervals. The main method censors
    stopped finishes; the alternatives drop them instead, add retirements as censored, or
    restrict to pairs within or between classes.],
) <fig-tcf-eval-robustness>

#figure(
  image("../generated/tcf_eval_prizes.svg", width: 100%),
  caption: [How often each group wins, compared with a fair share. For every group we divide its wins (blue) and podiums (top three, black) over all legs by the number it would get if every entry had the same chance, i.e. by its share of the entries. A value of 1 (dashed) is a fair share, 2 is twice and 0.5 half of it. The grey band is the 95% range a random order within each leg would give, so a dot outside its band is more than chance. (a) and (b) use the ranking of the whole fleet, (c) the ranking within each class, on which STI awards the prizes. Within the classes the rig families are close to fair, except the square-riggers (c).],
) <fig-tcf-eval-prizes-all>

#figure(
  image("../generated/tcf_eval_slopes.svg", width: 100%),
  caption: [Calibration slope $b$ of each leg with at least eight clean finishers, by year (point
    area: finishers). $-1$ is exact correction; the solid line is the pooled slope.],
) <fig-tcf-eval-slopes>

== Use of Generative AI <sec-app-genai>

We used Claude Code (Anthropic) with the Claude Opus models for two things. First, to write code: the scrapers, the PDF parsing, the analysis and figure scripts, and the review apps. We specified each script, reviewed the code, and checked its outputs against the source documents. Second, to edit the report text: shortening, rephrasing, consistent terms and typos. The research questions, methods, annotations and interpretation are our own, and we checked every number against the outputs of our code.
