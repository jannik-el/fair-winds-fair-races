// Discussion section, with the limitations of every stage. Included from report.typ.

*TODO (plan).* A short discussion along these lines:
- *Main finding.* The TCF orders the ships by speed well, but its scale is about twice as wide as the differences in speed, so it over-corrects and favours the ships with a low TCF. Rescaling it with the fitted slope removes most of the bias, but changes many winners.
- *Who gains.* The over-correction explains the advantage of the gaff rigs; the square-riggers keep a small advantage beyond their TCF. The prize shares make this concrete: class D won 1 of 60 legs against about 11 expected, class B more than its share, and the most favoured single ships are large square-riggers (Christian Radich, Mir, Statsraad Lehmkuhl). Discuss whether this is a choice by STI, e.g. to keep the large sail training ships competitive.
- *Change over time.* The legs since 2022 are closer to fair, which suggests a change in the rule of rating that we cannot confirm.
- *Level playing field.* Restate the purpose of the TCF and what our results say about it: the TCF levels the direction of the differences but overshoots their size. Discuss whether a slight tilt towards the large sail training ships may be intended (see also Ethics).
- *Ethics.* The results are public but scattered over PDFs; we name individual vessels, and the ship effects label some of them as favoured or disfavoured, although an advantage includes the crew and is not proof that a ship is mis-rated; the rating formula is secret, so we can only evaluate its outcomes. The races are sail training events, so fairness of the results is only one of STI's goals.

== Limitations

*Collecting the results.* OCR errors can remain in the rows the parser did not flag, and the scraped results do not record penalties. Penalties raise a ship's corrected time without changing its speed, which pulls the corrected-time results slightly towards over-correction, although this would affect only a few ships.

*Annotation.* One person annotated each vessel, so we cannot measure agreement between annotators (@sec-annotation-quality), and the annotation covers only the vessels with at least five entries.

*Weather.* The weather at two points is a coarse measure of what a fleet sailed through, especially on the longer legs, where the two points miss the conditions in the middle of the leg. Furthermore, we estimated the points from the ports and did not take them from the course marks of @sec-leg-distances, so on legs that end at sea they can lie some distance from where the leg actually finished.

*TCF evaluation.* The weather limits above also apply to the test of the conditions. The rig regression covers only the annotated vessels, and rig and TCF go closely together, so the remaining square-rig advantage is an estimate with a wide interval. A ship's advantage mixes its rating with its crew, since a well-sailed ship also finishes ahead, so the ship effects cannot show that a ship is mis-rated. The prize shares use the full official ranking, including the ships scored at sea, whose corrected time STI computes from the distance still to go @sti-rules-2025[rule 20.3], so they also reflect that scoring rule and not the TCF alone.

*Time prediction.* We fit the model only on the ships that finished before the time limit, which are mostly the faster ones, and on the annotated vessels, so the scores are for this part of the fleet. Furthermore, we split the vessels into folds at random, not by time, so the model can learn from later events than the one it predicts, while STI has to set the TCF in advance. The comparison of the TCF with TCF and rig type is therefore a test of what the TCF leaves out, not a claim that we could rate the ships better.

