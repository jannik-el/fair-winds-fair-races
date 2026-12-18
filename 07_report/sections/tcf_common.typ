// Shared by 07_tcf_eval_methodology.typ, 08_tcf_eval_findings.typ and 13_appendix.typ: the generated numbers and the reference helpers.
// Numbers and figures: 07_report/scripts/tcf_eval.py (exploration in 11_tcf_eval/).
#import "../generated/tcf_eval.typ": tcf-eval as te
// Further checks (ship effects, prize share, robust slopes): 07_report/scripts/tcf_eval_extra.py.
#import "../generated/tcf_eval_extra.typ": tcf-eval-extra as tx

// References into the rest of the report. They resolve once these sections sit in the full report
// (report-writing branch); in a report without those targets they fall back to plain text, so the
// sections build on their own.
#let xref(target, fallback) = context {
  if query(target).len() > 0 { ref(target) } else { fallback }
}
#let xcite(key, supplement, fallback) = context {
  if query(bibliography).len() > 0 { cite(key, supplement: supplement) } else { fallback }
}
