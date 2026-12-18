// Stage 5: predicting elapsed time, methodology. Included from report.typ.
#import "tp_common.typ": tp, xref

The fifth stage answers our second research question: how well can we predict a ship's elapsed time from its characteristics, and what do they add to the TCF?

== Time Prediction Methodology

The TCF is STI's estimate of how fast a ship is, so a natural question is how much of that speed we can predict ourselves, from the ship characteristics we collected in the annotation. In order to answer this, we built a model that predicts a ship's elapsed time on a leg, and then compared its predictions with the TCF on exactly the same ships and legs. The TCF is not a feature of this model, since we derive it from the same elapsed times. It serves as the benchmark, and only in a separate test, described below, do we add it to the model to see what the ship characteristics add beyond it.

=== Data Used

We only use the clean finishes defined in #xref(<sec-race-times>, [the Data section]), i.e. the finishes with a real sailed time, and the TCF of each ship and event as defined in #xref(<sec-tcf>, [the Methods]). The #tp.n-stopped finishes that ended at a time limit, flagged or not, or in the rescored 2010 Garibaldi regatta only give a lower bound on the elapsed time. The TCF evaluation keeps these as censored (#xref(<sec-tcf-censoring>, [TCF evaluation])), but a least-squares model cannot, so we leave them out, together with legs with fewer than two clean finishes. Since the stopped ships are mostly from class A and B, we fit the model on the faster part of each fleet. Restricted to the annotated vessels, this leaves #tp.n-finishes finishes by #tp.n-vessels vessels on #tp.n-legs legs.

=== Model

As features we use the class, the length overall (LOA), the displacement and the rig type. LOA and displacement enter as logarithms, and we know the displacement for #tp.n-real-disp of the annotated vessels, so for the rest we fill it in from the power law on LOA (#xref(<fig-scaling-fits>, [Methods])). The rig type is the annotated rig, with one indicator per type and the ketch as reference, where we pool the types with fewer than three vessels. We then fit by least squares

$ log T_(i r) = alpha_r + bold(x)_i^top bold(beta) + epsilon_(i r) , $ <eq-time-prediction>

where $T_(i r)$ is the elapsed time of ship $i$ on leg $r$, $alpha_r$ is a baseline per leg, $bold(x)_i$ are the ship's features and $epsilon_(i r)$ is the error term. The baseline absorbs everything that is the same for all ships on a leg, i.e. its length and its weather, so the features only have to explain how much faster or slower a ship is than the others on the same leg. As a consequence, the model can only predict a ship's time on a leg where we know the times of other ships.

=== Evaluation

To make sure we score the model on ships it has not seen, we use 5-fold cross-validation grouped by vessel, so a ship's own past results never help to predict it. Since there are only about #tp.n-vessels vessels, a single random split into folds can move the scores noticeably, so we repeat the cross-validation over #tp.n-splits different splits and report the mean with the 2.5% and 97.5% quantiles over the splits. Every model sees the same splits, which allows us to compare two models split by split. We score each model with the concordance $C$ within legs, the same measure we use to evaluate the TCF (#xref(<sec-tcf-eval>, [TCF evaluation])): the share of pairs of ships on the same leg that the model puts in the right order, where 0.5 is a coin flip. Since the baseline is the same for both ships of a pair, $C$ scores the ship features alone. We also report the median relative error of the predicted elapsed time.

=== Comparison with the TCF <sec-tp-tcf>

In order to compare with the TCF, we rank the same held-out pairs by the TCF instead, where a higher TCF means a faster ship. We further look at whether the size of the correction is right, using the calibration slope of the TCF evaluation: the within-leg slope of log elapsed time on the predictor, which is $-1$ for an exact TCF, and 1 for an exact predicted log time. For both we also compute $C("corrected")$, where the model's prediction serves as the correction, so that 0.5 is fair and values below 0.5 mean over-correction. Finally, in a separate test, we fit @eq-time-prediction with the log TCF as the only feature, and then add the ship features to it. If they improve the ranking of held-out ships beyond the TCF alone, the features carry information about speed that the TCF does not.

=== Legs Not Seen in Training <sec-tp-unseen>

The leg baseline means that the model cannot say anything about a leg that the fleet has not sailed yet. With the course distances (#xref(<sec-leg-distances>, [Data section])) and the weather (#xref(<sec-weather>, [Data section])) we can however replace it by leg features,

$ log T_(i r) = a + gamma log d_r + delta w_r + bold(x)_i^top bold(beta) + epsilon_(i r) , $ <eq-time-prediction-legs>

where $d_r$ is the course distance of leg $r$ and $w_r$ is the mean wind in the first 24 hours at the start point, standardised over the legs. If the elapsed time were proportional to the distance, $gamma$ would be 1. We score this model with cross-validation grouped by leg, so we predict every leg from a model fitted on the other legs only, and the intervals of $gamma$ and $delta$ come from a bootstrap over legs (#tp.n-boot resamples).
