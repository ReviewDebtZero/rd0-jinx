# make -C paper  -> regenerates tables from experiments/results and builds both PDFs
all: tables empirical tooldemo naacl
tables:
	python3 scripts/make_paper_tables.py && python3 scripts/make_paper_extras.py && python3 scripts/make_rene_tables.py && python3 scripts/make_figures.py && python3 scripts/make_tool_figures.py
empirical tooldemo naacl:
	cd $@ && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
clean:
	cd empirical && latexmk -C; cd tooldemo && latexmk -C; cd naacl && latexmk -C
.PHONY: all tables empirical tooldemo naacl clean
