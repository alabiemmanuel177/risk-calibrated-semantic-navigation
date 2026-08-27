SHELL := /bin/bash
WS := $(CURDIR)
CAMPAIGN ?= pilot
MANIFEST ?= manifests/pilot.csv
WORKERS ?= 1
DOMAIN_BASE ?= 60
CONFIRMATORY_MANIFEST ?= manifests/confirmatory.csv

.PHONY: help setup build smoke manifest campaign validate analyse test clean gates

help:
	@echo "setup     install Gazebo Harmonic, Nav2, ros_gz (needs sudo)"
	@echo "build     colcon build the workspace"
	@echo "smoke     run one headless S0 episode end to end"
	@echo "manifest  generate manifests/\$$(CAMPAIGN).csv"
	@echo "campaign  run every row of \$$(MANIFEST)"
	@echo "validate  check logs for missing, duplicate or malformed runs"
	@echo "analyse   regenerate every table and figure from derived data"
	@echo "test      unit tests and metric fixtures"
	@echo "gates     print acceptance gate status"

setup:
	./scripts/setup_workstation.sh

build:
	colcon build --symlink-install --event-handlers console_direct+

smoke:
	./scripts/smoke_test.sh

manifest:
	python3 analysis/00_make_manifest.py --campaign $(CAMPAIGN) --out manifests/$(CAMPAIGN).csv

campaign:
	python3 -m experiment_controller.run_campaign --manifest $(MANIFEST) \
		--workers $(WORKERS) --domain-base $(DOMAIN_BASE)

validate:
	python3 analysis/01_validate_logs.py --manifest $(MANIFEST) --results results/raw

analyse:
	python3 analysis/02_compute_metrics.py --results results/raw --out results/derived \
		--manifest $(CONFIRMATORY_MANIFEST)
	python3 analysis/03_fit_models.py      --derived results/derived
	python3 analysis/04_make_tables.py     --derived results/derived
	python3 analysis/05_make_figures.py    --derived results/derived

test:
	python3 -m pytest tests -q

gates:
	@grep -A 12 '^| Gate' README.md

clean:
	rm -rf build install log
