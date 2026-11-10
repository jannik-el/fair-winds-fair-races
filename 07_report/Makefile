TYPST = typst
FLAGS = --root ..

.PHONY: all watch clean

all: report.pdf

report.pdf: report.typ
	$(TYPST) compile $(FLAGS) report.typ

watch:
	$(TYPST) watch $(FLAGS) report.typ

clean:
	rm -f report.pdf
