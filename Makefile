SHELL := /bin/bash
WS := $(CURDIR)
CAMPAIGN ?= pilot
MANIFEST ?= manifests/pilot.csv
WORKERS ?= 1
DOMAIN_BASE ?= 60
CONFIRMATORY_MANIFEST ?= manifests/confirmatory.csv
CONFIRMATORY_RESULTS ?= results/raw/confirmatory
CONFIRMATORY_DERIVED ?= results/derived/confirmatory
CONFIRMATORY_JOURNAL ?= results/raw/confirmatory/scheduling_confirmatory.jsonl
CONFIRMATORY_LOGS ?= results/logs
CONFIRMATORY_BAG_SCRATCH ?= results/bag_scratch/confirmatory
CONFIRMATORY_BAG_ARCHIVE ?= results/bags/confirmatory
CONFIRMATORY_EXCLUSIONS ?= results/exclusions.log
CONFIRMATORY_INTERRUPTION_DECLARATIONS ?= results/derived/confirmatory_session_interruptions.json
CONFIRMATORY_EXECUTION_DEVIATIONS ?= manifests/confirmatory_execution_deviations_v2_2.json
CONFIRMATORY_ROUTE_SETS ?= results/derived/route_analysis_sets_v1_1.json
CONFIRMATORY_G6_LOCK ?= manifests/confirmatory.lock.json
CONFIRMATORY_WORKERS ?= 6
MPLCONFIGDIR ?= /tmp/rcn-matplotlib-cache
export MPLCONFIGDIR

.PHONY: help setup build smoke manifest campaign validate analyse inventory test clean gates publication-assets week12-verify week12-package research3-handoff
.PHONY: supplementary supplementary-power mechanism-analysis manuscript supplementary-report

supplementary:
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 analysis/18_supplementary_review.py

supplementary-power:
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 analysis/19_actual_rule_power.py

mechanism-analysis:
	python3 analysis/20_mechanism_bags.py

manuscript:
	python3 scripts/render_manuscript.py

supplementary-report:
	python3 analysis/21_make_supplement.py

help:
	@echo "setup     install Gazebo Harmonic, Nav2, ros_gz (needs sudo)"
	@echo "build     colcon build the workspace"
	@echo "smoke     run one headless S0 episode end to end"
	@echo "manifest  generate manifests/\$$(CAMPAIGN).csv"
	@echo "campaign  run every row of \$$(MANIFEST)"
	@echo "validate  check logs for missing, duplicate or malformed runs"
	@echo "analyse   regenerate every table and figure from derived data"
	@echo "inventory checksum the released summaries, logs and retained bags"
	@echo "test      unit tests and metric fixtures"
	@echo "gates     print acceptance gate status"
	@echo "research3-handoff validate the opt-in landmark bridge and non-protected catalogues"
	@echo "publication-assets  regenerate publication figures and 90-second video"
	@echo "week12-verify       validate the local dissemination package"
	@echo "week12-package      build source/core-data archives and checksums"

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
	python3 scripts/check_analysis_environment.py
	python3 analysis/01_validate_logs.py --manifest $(CONFIRMATORY_MANIFEST) \
		--results $(CONFIRMATORY_RESULTS) --exclusions $(CONFIRMATORY_EXCLUSIONS)
	python3 analysis/09_audit_campaign.py --manifest $(CONFIRMATORY_MANIFEST) \
		--results $(CONFIRMATORY_RESULTS) --journal $(CONFIRMATORY_JOURNAL) \
		--logs $(CONFIRMATORY_LOGS) --workers $(CONFIRMATORY_WORKERS) \
		--require-full-key --bag-scratch $(CONFIRMATORY_BAG_SCRATCH) \
		--bag-archive $(CONFIRMATORY_BAG_ARCHIVE) \
		--interruptions $(CONFIRMATORY_INTERRUPTION_DECLARATIONS) \
		--execution-deviations $(CONFIRMATORY_EXECUTION_DEVIATIONS) \
		--out $(CONFIRMATORY_DERIVED)/campaign_audit.json
	python3 analysis/02_compute_metrics.py --results $(CONFIRMATORY_RESULTS) \
		--out $(CONFIRMATORY_DERIVED) --manifest $(CONFIRMATORY_MANIFEST) \
		--exclusions $(CONFIRMATORY_EXCLUSIONS)
	python3 analysis/13_failure_taxonomy.py \
		--episodes $(CONFIRMATORY_DERIVED)/episodes.parquet \
		--out $(CONFIRMATORY_DERIVED)/taxonomy.csv
	python3 analysis/14_confirmatory_h1.py --results $(CONFIRMATORY_RESULTS) \
		--manifest $(CONFIRMATORY_MANIFEST) --g6-lock $(CONFIRMATORY_G6_LOCK) \
		--exclusions $(CONFIRMATORY_EXCLUSIONS) \
		--execution-deviations $(CONFIRMATORY_EXECUTION_DEVIATIONS) \
		--route-sets $(CONFIRMATORY_ROUTE_SETS) \
		--out $(CONFIRMATORY_DERIVED)/confirmatory_h1.json
	python3 analysis/15_confirmatory_navigation.py \
		--episodes $(CONFIRMATORY_DERIVED)/episodes.parquet \
		--manifest $(CONFIRMATORY_MANIFEST) --g6-lock $(CONFIRMATORY_G6_LOCK) \
		--execution-deviations $(CONFIRMATORY_EXECUTION_DEVIATIONS) \
		--route-sets $(CONFIRMATORY_ROUTE_SETS) \
		--out $(CONFIRMATORY_DERIVED)/confirmatory_navigation.json
	python3 analysis/04_make_tables.py --derived $(CONFIRMATORY_DERIVED)
	python3 analysis/05_make_figures.py --derived $(CONFIRMATORY_DERIVED) \
		--h1 $(CONFIRMATORY_DERIVED)/confirmatory_h1.json
	python3 analysis/16_make_confirmatory_table.py \
		--h1 $(CONFIRMATORY_DERIVED)/confirmatory_h1.json \
		--navigation $(CONFIRMATORY_DERIVED)/confirmatory_navigation.json \
		--scope $(CONFIRMATORY_DERIVED)/analysis_scope.json \
		--out $(CONFIRMATORY_DERIVED)/tables

inventory:
	python3 scripts/build_release_inventory.py \
		--manifest $(CONFIRMATORY_MANIFEST) --results $(CONFIRMATORY_RESULTS) \
		--journal $(CONFIRMATORY_JOURNAL) --exclusions $(CONFIRMATORY_EXCLUSIONS) \
		--logs $(CONFIRMATORY_LOGS) --bags $(CONFIRMATORY_BAG_ARCHIVE) \
		--execution-deviations $(CONFIRMATORY_EXECUTION_DEVIATIONS) \
		--out $(CONFIRMATORY_DERIVED)/release_data_inventory.json

test:
	python3 -m pytest tests -q

gates:
	@grep -A 12 '^| Gate' README.md

publication-assets:
	python3 analysis/17_make_publication_assets.py
	python3 scripts/build_demo_video.py

week12-verify:
	python3 scripts/verify_week12_release.py

week12-package:
	python3 scripts/package_week12_release.py

research3-handoff:
	python3 scripts/build_research3_landmark_catalogs.py
	python3 scripts/verify_research3_landmark_handoff.py

clean:
	rm -rf build install log

# Run posterior targets in the optional isolated requirements-posterior environment.
.PHONY: posterior-validation posterior-fallback numerical-validation clock-validation validation-report
posterior-validation:
	python3 analysis/22_posterior_validation.py
posterior-fallback:
	python3 analysis/26_dense_posterior_fallback.py
numerical-validation:
	python3 analysis/24_numerical_validation.py
clock-validation:
	python3 analysis/23_validate_clock_bags.py
validation-report:
	python3 analysis/25_make_validation_report.py
