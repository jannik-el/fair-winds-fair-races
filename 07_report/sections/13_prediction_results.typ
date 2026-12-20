// Stage 5: predicting elapsed time, results. Included from report.typ.
#import "tp_common.typ": tp, xref

== Ship Features Predict Speed Less Well Than the TCF, but Correct More Fairly <sec-time-prediction-results>

=== Ship Features

Using the class alone in the model already orders the held-out ships better than chance, with $C = #tp.c-class$ (#tp.c-class-lo–#tp.c-class-hi). Adding the LOA raises this to #tp.c-loa (#tp.c-loa-lo–#tp.c-loa-hi). Of the other features, only the displacement adds a consistent gain, to #tp.c-disp, beating class and LOA alone in #tp.c-disp-better% of the splits. The rig type does so in only #tp.c-rig-better%. Our best model, with class, LOA, displacement and rig type, reaches $C = #tp.c-best$ (#tp.c-best-lo–#tp.c-best-hi). The median error of the predicted elapsed time stays at about #tp.err-best% for every set of features. The features therefore mainly improve the order of the ships, not the predicted size of the gaps between them.

#figure(
  image("../generated/time_prediction.svg", width: 100%),
  caption: [Predicting elapsed time on held-out data, mean and 95% range over #tp.n-splits cross-validation splits. (a) Concordance within legs on held-out vessels, for our models (blue) and for the TCF used as a ranker, alone and with the rig type added (orange), all on the same pairs of ships. (b) Median error of the predicted elapsed time on held-out legs, where the course distance and the start wind replace the leg baseline. For comparison, the bottom row is the model with a baseline per leg, which needs other ships' times on the same leg.],
) <fig-time-prediction>

=== Comparison with the TCF

The TCF still ranks the ships better than our best model. On the same pairs of ships it reaches $C("elapsed") = #tp.c-tcf$ (#tp.c-tcf-lo–#tp.c-tcf-hi), and our model beats it in only #tp.best-beats-tcf% of the splits (@fig-time-prediction a). This is close to the TCF's value for the whole fleet (#xref(<sec-tcf-eval-results>, [Results])), and not surprising, since STI computes the TCF from measurements we do not have.

Our model does however do better on the size of the correction. On these finishes the TCF has a slope of #tp.tcf-b (#tp.tcf-b-lo to #tp.tcf-b-hi) and $C("corrected") = #tp.tcf-corr$, as in the TCF evaluation. Our predictions have a slope of #tp.model-slope (#tp.model-slope-lo to #tp.model-slope-hi), where 1 would be exact. When we use them as a correction, they give $C("corrected") = #tp.model-corr$ (#tp.model-corr-lo–#tp.model-corr-hi). Our model thus also over-corrects slightly, which we expect from noisy predictions for unseen ships, but much less than the TCF.

Finally, we evaluate how adding ship features improves a model which already includes the TCF. The class adds nothing. With it, $C$ is #tp.c-tcf-class and better than the TCF alone in only #tp.tcf-class-better% of the splits, which is a coin flip, so the TCF already accounts for the class. The rig type, however, raises $C$ to #tp.c-tcf-rig (#tp.c-tcf-rig-lo–#tp.c-tcf-rig-hi), better than the TCF alone in #tp.tcf-rig-better% of the splits. Given a ship's TCF, its rig still tells us something about its speed, so the TCF does not fully capture the rig. With all ship features added, $C$ reaches #tp.c-tcf-all, so almost all of the gain comes from the rig. This matches the square-rig advantage in the TCF evaluation.

=== Predicting on Future legs

#tp.u-finishes finishes on #tp.u-legs legs have both a course distance and weather data, #tp.u-verified of them with a GPS-checked course. On these legs we predict the elapsed time without using the times of other ships (@fig-time-prediction b). The ship features alone give a median error of #tp.u-err-vessel%. Adding the course distance lowers it to #tp.u-err-dist% (#tp.u-err-dist-lo–#tp.u-err-dist-hi), an improvement in every split. The elapsed time grows almost exactly in proportion to the course distance ($gamma = #tp.gamma$, #tp.gamma-lo to #tp.gamma-hi), which also suggests that our distances are sound. The start wind adds little, with an error of #tp.u-err-wind%. The model with a baseline per leg, which does use the other ships' times, reaches #tp.u-err-seen%. The times of the other ships on a leg are therefore worth more than anything we know about the leg itself.
