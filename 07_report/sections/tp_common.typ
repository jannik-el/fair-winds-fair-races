// Shared by time_prediction_methods.typ and time_prediction_results.typ: the generated numbers and
// the reference helpers. Numbers and figure: 07_report/scripts/time_prediction.py (exploration in
// 09_time_prediction/).
#import "../generated/time_prediction.typ": time-prediction as tp

// References into the rest of the report. They resolve once these sections sit in the full report
// (report-writing branch); without those targets they fall back to plain text, so the sections
// build on their own.
#let xref(target, fallback) = context {
  if query(target).len() > 0 { ref(target) } else { fallback }
}
