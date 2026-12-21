TYPST = typst
FLAGS = --root ..

.PHONY: all watch clean tables plots generated

all: report.pdf

report.pdf: report.typ $(wildcard sections/*.typ) generated
	$(TYPST) compile $(FLAGS) report.typ

# regenerate everything the report pulls from the database
generated: tables plots

# tables only (no figures)
tables:
	cd .. && uv run python 07_report/scripts/annotation_table.py
	cd .. && uv run python 07_report/scripts/annotation_stats.py
	cd .. && uv run python 07_report/scripts/vessel_examples.py
	cd .. && uv run python 07_report/scripts/fleet_extremes.py
	cd .. && uv run python 07_report/scripts/cover_image.py
	cd .. && uv run python 07_report/scripts/data_overview.py
	cd .. && uv run python 07_report/scripts/time_limit_legs.py

# figures (each script also writes its .typ numbers next to the svg)
plots:
	cd .. && uv run python 07_report/scripts/rig_distribution.py
	cd .. && uv run python 07_report/scripts/scaling_fits.py
	cd .. && uv run python 07_report/scripts/class_competitors.py
	cd .. && uv run python 07_report/scripts/elapsed_distribution.py
	cd .. && uv run python 07_report/scripts/time_limit_by_class.py
	cd .. && uv run python 07_report/scripts/vessel_events.py
	cd .. && uv run python 07_report/scripts/tcf_method.py
	cd .. && uv run python 07_report/scripts/tcf_eval.py
	cd .. && uv run python 07_report/scripts/tcf_eval_extra.py
	cd .. && uv run python 07_report/scripts/time_prediction.py
	cd .. && uv run --project 05_annotation python 05_annotation/plot_rig_tree.py

watch:
	$(TYPST) watch $(FLAGS) report.typ

clean:
	rm -f report.pdf
