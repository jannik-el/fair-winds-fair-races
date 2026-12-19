// Stage 5: predicting elapsed time, methodology. Included from report.typ.
#import "tp_common.typ": tp, xref

The fifth stage answers our second research question: how well can we predict a ship's elapsed time from its characteristics, and what do they add to the TCF?

== Time Prediction <sec-time-prediction>

We predict a ship's elapsed time on a leg from its annotated characteristics and compare the predictions with the TCF on the same ships and legs. The TCF is not a feature of this model, since we derive it from the same elapsed times; it serves as the benchmark, and only in a separate test do we add it to see what the characteristics add beyond it.

=== Data Used

We use the clean finishes (#xref(<sec-race-times>, [the Data section])) and the TCF of each ship and event (#xref(<sec-tcf>, [the Methods])). Unlike the concordance, a least-squares model cannot keep the #tp.n-stopped stopped finishes as censored, so we leave them out, together with legs with fewer than two clean finishes; since the stopped ships are mostly from classes A and B, we fit the model on the faster part of each fleet. Restricted to the annotated vessels, this leaves #tp.n-finishes finishes by #tp.n-vessels vessels on #tp.n-legs legs.

=== Model

As features we use the class, the length overall (LOA), the displacement and the rig type. LOA and displacement enter as logarithms, and we know the displacement for #tp.n-real-disp of the annotated vessels, so for the rest we fill it in from the power law on LOA (#xref(<fig-scaling-fits>, [Methods])). The rig type is the annotated rig, with one indicator per type and the ketch as reference, where we pool the types with fewer than three vessels. We then fit by least squares

$ log T_(i r) = alpha_r + bold(x)_i^top bold(beta) + epsilon_(i r) , $ <eq-time-prediction>

where $T_(i r)$ is the elapsed time of ship $i$ on leg $r$, $alpha_r$ is a baseline per leg, $bold(x)_i$ are the ship's features and $epsilon_(i r)$ is the error term. The baseline absorbs the length and weather of the leg, so the features only explain how much faster or slower a ship is than the others on the same leg.

=== Evaluation

We use 5-fold cross-validation grouped by vessel, so a ship's own results never help to predict it, repeated over #tp.n-splits random splits because there are only about #tp.n-vessels vessels; we report the mean and the 95% range over the splits, and compare models split by split. We score each model with the concordance $C$ within legs, as for the TCF (#xref(<sec-tcf-eval>, [TCF evaluation])), which scores the ship features alone since the baseline is the same for both ships of a pair, and with the median relative error of the predicted elapsed time.

=== Comparison with the TCF <sec-tp-tcf>

We rank the same held-out pairs by the TCF, and compare the size of both corrections with the calibration slope (exact: $-1$ for the TCF, 1 for a predicted log time) and with $C("corrected")$, using the model's prediction as the correction. Finally we fit @eq-time-prediction with the log TCF as the only feature and add the ship features to it: if they improve the ranking of held-out ships, they carry information about speed that the TCF does not.

=== Legs Not Seen in Training <sec-tp-unseen>

The leg baseline is estimated from the times of other ships on the same leg. To predict a leg the fleet has not sailed yet, we replace it by the course distance (#xref(<sec-leg-distances>, [Data section])) and the weather (#xref(<sec-weather>, [Data section])),

$ log T_(i r) = a + gamma log d_r + delta w_r + bold(x)_i^top bold(beta) + epsilon_(i r) , $ <eq-time-prediction-legs>

where $d_r$ is the course distance of leg $r$ and $w_r$ is the mean wind in the first 24 hours at the start point, standardised over the legs. If the elapsed time were proportional to the distance, $gamma$ would be 1. We score this model with cross-validation grouped by leg, with intervals from a bootstrap over legs (#tp.n-boot resamples).
