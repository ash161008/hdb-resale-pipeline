# Settings live in .env, so no password is ever in the code.
-include .env
export

PYTHON ?= python3
BIN := .venv/bin

.PHONY: all up download build check analyse report test

all: download build check analyse

# Rebuilt only when the dependency list changes. --clear matters: without it an
# older .venv keeps its old Python next to the new one.
.venv: pyproject.toml
	$(PYTHON) -m venv --clear .venv
	$(BIN)/pip install --quiet --editable '.[test]'
	touch .venv

up:
	docker compose up --detach --wait

download: .venv
	$(BIN)/hdb download

# Extra options go in ARGS, for example:
#   make build ARGS='--release 2026-09-06'
#   make build ARGS='--accept "HDB withdrew 12 sales"'
build: .venv up
	$(BIN)/hdb build $(ARGS)

check: .venv up
	$(BIN)/hdb check

analyse: .venv up
	$(BIN)/python analysis/run_all.py

report: .venv up
	$(BIN)/hdb report

test: .venv up
	$(BIN)/pytest -q
