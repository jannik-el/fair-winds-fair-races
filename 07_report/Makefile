TYPST = typst
FLAGS = --root ..

.PHONY: all watch clean tables

all: report.pdf

report.pdf: report.typ tables
	$(TYPST) compile $(FLAGS) report.typ

# regenerate the tables and charts from the database
tables:
	cd .. && uv run python 07_report/scripts/annotation_table.py
	cd .. && uv run python 07_report/scripts/annotation_stats.py
	cd .. && uv run python 07_report/scripts/rig_distribution.py
	cd .. && uv run python 07_report/scripts/scaling_fits.py
	cd .. && uv run python 07_report/scripts/class_competitors.py
	cd .. && uv run python 07_report/scripts/elapsed_distribution.py
	cd .. && uv run python 07_report/scripts/time_limit_by_class.py
	cd .. && uv run python 07_report/scripts/vessel_events.py
	cd .. && uv run python 07_report/scripts/tcf_method.py

watch:
	$(TYPST) watch $(FLAGS) report.typ

clean:
	rm -f report.pdf
