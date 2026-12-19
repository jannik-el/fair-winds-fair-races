// Stage 1: collecting and cleaning the results, methodology. Included from report.typ.

#import "../generated/data_overview.typ": data-overview as dov
#import "../generated/elapsed_distribution.typ": elapsed

== Data Collection and Cleaning <sec-collection>

The first stage turns STI's result PDFs into one table with a row per ship and leg, and reads the TCF of every ship from it. Everything later builds on this table.

=== Collecting and Extracting the Results

We collected all results from the result PDFs that STI publishes, scraping them from the sailonboard.com prize archive and STI's own website. In total we collected #dov.n-docs documents, covering #dov.n-events events from #dov.first-year to #dov.last-year. For 2013 only a prize list exists, so that year has no results.

The PDFs were not uniform. Most had a text layer that we could read directly, but some were scanned images, so we checked each page and processed the scanned ones using OCR (_optical character recognition_, specifically RapidOCR). A parser then extracted one row per entry. Because the OCR output was noisy (for example "Z" read for "2"), the parser flagged the rows it could not repair for review instead of guessing them. We then checked every flagged row by hand against the page.

The results often spell the same vessel differently across years, so we merged all spellings into one vessel, automatically where the names matched and by hand otherwise.

=== Cleaning the Results <sec-race-times>

The results score #dov.n-races legs, but two of them are not separate legs: the 2011 Race 28 combines the times of three legs, and the results rank the 2023 leg from Lerwick to Arendal twice, over the whole course and as a sprint. This leaves #(dov.n-races - 2) legs. Within a leg, we need finishes whose elapsed time is a real sailed time. For the TCF we keep only _clean_ finishes, where the corrected time is the elapsed time multiplied by the TCF. We therefore leave out the finishes at the time limit, both those the results flag and those they do not (a whole number of hours shared by several ships of a leg), the finishes of the 2010 Garibaldi regatta, which STI scored some other way, and finishes with a missing time or a corrected / elapsed outside 0.3–2.0.

=== The TCF of Each Ship <sec-tcf>

Since STI applies the TCF as corrected time $=$ TCF $times$ elapsed time @sti-rules-2025[rule 20.2], the factor corrected / elapsed of every clean finish (see above) is the ship's TCF. A ship sails all legs of an event on one rating certificate @sti-rules-2025[rule 2], so we take one TCF per ship and event: the printed TCF where there is one, and otherwise the ship's lowest clean factor in that event, since penalties can only add time.
