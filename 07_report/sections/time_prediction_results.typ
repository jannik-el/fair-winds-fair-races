// Time prediction, results. Included from the Results section of report.typ.
#import "tp_common.typ": tp, xref

== Time Prediction Results <sec-time-prediction-results>

=== Ship Features

The race class alone already orders the held-out ships better than chance, with $C = #tp.c-class$ (#tp.c-class-lo–#tp.c-class-hi), and adding the LOA raises this to #tp.c-loa (#tp.c-loa-lo–#tp.c-loa-hi). Of the further features, only the displacement gives a consistent gain, to #tp.c-disp, beating class and LOA alone in #tp.c-disp-better% of the splits, while the rig type does so in only #tp.c-rig-better%. Our best model, with class, LOA, displacement and rig type, reaches $C = #tp.c-best$ (#tp.c-best-lo–#tp.c-best-hi). The median error of the predicted elapsed time stays at about #tp.err-best% for every feature set, so the features mainly help with the order of the ships, not with the size of the gaps between them.

#figure(
  image("../generated/time_prediction.svg", width: 100%),
  caption: [Predicting elapsed time on held-out data, mean and 95% range over #tp.n-splits cross-validation splits. (a) Concordance within legs on held-out vessels, for our models (blue) and for the TCF used as a ranker, alone and with the rig type added (orange), all on the same pairs of ships. (b) Median error of the predicted elapsed time on held-out legs, where the leg baseline is replaced by the course distance and the start wind. For comparison, the bottom row is the model with a baseline per leg, which needs other ships' times on the same leg.],
) <fig-time-prediction>

=== Comparison with the TCF

On the same pairs of ships, the TCF ranks the ships better than our model, with $C("elapsed") = #tp.c-tcf$ (#tp.c-tcf-lo–#tp.c-tcf-hi), and our best model beats it in only #tp.best-beats-tcf% of the splits (@fig-time-prediction a). This is close to the value we find for the whole fleet in the TCF evaluation (#xref(<sec-tcf-eval-results>, [Results])), so the gap is not due to the subset of annotated ships. In other words, the TCF knows better than our features which ships are fast, which is not surprising, since it is computed from measurements of the hull and the sails that we do not have.

However, the size of the correction is a different matter. On these finishes the calibration slope of the TCF is #tp.tcf-b (#tp.tcf-b-lo to #tp.tcf-b-hi), so its scale is about twice as wide as the ships' speeds differ, and $C("corrected") = #tp.tcf-corr$, which matches the TCF evaluation. Our model's predictions have a slope of #tp.model-slope (#tp.model-slope-lo to #tp.model-slope-hi), against an exact 1, and used as a correction they give $C("corrected") = #tp.model-corr$ (#tp.model-corr-lo–#tp.model-corr-hi). Our model thus also over-corrects slightly, which is expected from noisy predictions on unseen ships, but much less than the TCF.

When we add the ship features to the TCF, the race class adds nothing ($C = #tp.c-tcf-class$, better than the TCF alone in #tp.tcf-class-better% of the splits, i.e. a coin flip), which means the TCF already accounts for the class. The rig type, however, raises $C$ to #tp.c-tcf-rig (#tp.c-tcf-rig-lo–#tp.c-tcf-rig-hi), better than the TCF alone in #tp.tcf-rig-better% of the splits. Given its TCF, the rig of a ship still tells us something about its speed, so the TCF does not fully capture the rig. This is in line with the TCF evaluation, where the square-riggers keep an advantage on corrected time even with the TCF in the model (#xref(<sec-tcf-eval-results>, [Results])).

=== Legs Not Seen in Training

#tp.u-finishes finishes on #tp.u-legs legs have both a course distance and weather (#tp.u-verified of them with a GPS-checked course). Without a leg baseline, the ship features alone predict the elapsed time on an unseen leg with a median error of #tp.u-err-vessel%. Adding the course distance lowers this to #tp.u-err-dist% (#tp.u-err-dist-lo–#tp.u-err-dist-hi), better in every split (@fig-time-prediction b). The fitted exponent of the distance is $gamma = #tp.gamma$ (#tp.gamma-lo to #tp.gamma-hi), so the elapsed time grows almost exactly in proportion to the course distance, which also suggests that the course distances are sound. The start wind adds little: one standard deviation more wind (#tp.wind-sd kn) makes a leg about #tp.wind-pct% faster (#tp.wind-pct-lo% to #tp.wind-pct-hi%), and the error only falls to #tp.u-err-wind%, better than with the distance alone in #tp.u-wind-better% of the splits. For comparison, the model with a baseline per leg reaches #tp.u-err-seen% on the same finishes, so knowing the times of the other ships on a leg is still worth more than anything we know about the leg itself.

We will however concede that these results have some limitations. The model is fitted only on the ships that finished before the time limit, which are mostly the faster ones, and on the annotated vessels, so the scores are for this part of the fleet. Furthermore, the vessels are split into folds at random, not by time, so the model can learn from later events than the one it predicts, while STI has to set the TCF in advance. The comparison with TCF and rig type should therefore be read as a test of what the TCF leaves out, not as a claim that we could rate the ships better.
