// Discussion section, with the limitations of every stage. Included from report.typ.

*TODO (plan).* A short discussion along these lines:
- *Main finding.* The TCF orders the ships by speed well, but its scale is about twice as wide as the differences in speed, so it over-corrects and favours the ships with a low TCF. Rescaling it with the fitted slope removes most of the bias, but changes many winners.
- *Who gains.* The over-correction explains the advantage of the gaff rigs; the square-riggers keep a small advantage beyond their TCF. Discuss whether this is a choice by STI, e.g. to keep the large sail training ships competitive.
- *Change over time.* The legs since 2022 are closer to fair, which suggests a change in the rule of rating that we cannot confirm.
- *Level playing field.* Restate the purpose of the TCF and what our results say about it: the TCF levels the direction of the differences but overshoots their size. Discuss whether a slight tilt towards the large sail training ships may be intended (see also Ethics).
- *Ethics.* The results are public but scattered over PDFs; we name individual vessels; the rating formula is secret, so we can only evaluate its outcomes. The races are sail training events, so fairness of the results is only one of STI's goals.

== Limitations

*Collecting the results.* OCR errors can remain in the rows the parser did not flag, and the scraped results do not record penalties. Penalties raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction, although this would affect only a few ships.

*Annotation.* One person annotated each vessel, so we cannot measure agreement between annotators (@sec-annotation-quality), and the annotation covers only the vessels with at least five entries.

*Weather.* The weather at two points is a coarse measure of what a fleet sailed through, especially on the longer legs, where the two points miss the conditions in the middle of the leg. Furthermore, we estimated the points from the ports and did not take them from the course marks of @sec-leg-distances, so on legs that end at sea they can lie some distance from where the leg actually finished.

*TCF evaluation.* The weather limits above also apply to the test of the conditions. The rig regression covers only the annotated vessels, and rig and TCF go closely together, so the remaining square-rig advantage is an estimate with a wide interval.

*Time prediction.* We fit the model only on the ships that finished before the time limit, which are mostly the faster ones, and on the annotated vessels, so the scores are for this part of the fleet. Furthermore, we split the vessels into folds at random, not by time, so the model can learn from later events than the one it predicts, while STI has to set the TCF in advance. The comparison of the TCF with TCF and rig type is therefore a test of what the TCF leaves out, not a claim that we could rate the ships better.

