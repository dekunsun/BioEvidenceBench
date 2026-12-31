#!/usr/bin/env bash
# Rebuild every table and figure of the proxy-validity audit from committed files, check every reported
# number against them, then check that nothing frozen has changed. This is level 1 and level 2 of
# STUDY_RECORD.md section 2: no model, OCR or training is re-run. Run from the repository root:
#     bash studies/proxy-validity-audit/reproduce.sh
set -euo pipefail
S=studies/proxy-validity-audit/scripts
python "$S/ocr_ladder_intervals.py"        # module A: per-page counts, exact page resampling, threshold audit
python "$S/cross_representation.py"        # module B: six acceptance rules
python "$S/review_baselines.py"            # module C: review-order replay (in the repository; dropped from the paper)
python "$S/fig_ocr_ladder.py"
python "$S/fig_audits.py"
# exploratory sensitivity analyses of 2026-12-23 (DEVIATIONS.md)
python "$S/sensitivity_assisted_label.py"  # the test label discussed with an AI assistant
python "$S/page_sensitivity.py"            # page subsets, ligature folding, lost taxon-name mentions by class
python "$S/null_model.py"                  # uniform-error reference for mention survival
python "$S/reviewer_checks.py"             # checks suggested by independent reviews of the draft
# exploratory checks of 2026-12-24
python "$S/fixed_systems.py"               # fixed four systems against re-selected systems; mentions against distinct names
python "$S/name_resolution.py"             # what a lost taxon-name mention loses (GBIF look-ups read from the saved file)
python "$S/fig_taxon_names.py"             # taxon names kept under three readings (figures/fig5_taxon_names.pdf)
# The redrawn figures (figures/paper_*.pdf) are committed. figures_data.py rebuilds their inputs from the
# archived records and figures_plot.py draws them (FIGURES.md; the scan figure needs two page scans from the
# network, so neither runs here). Their plotted values are checked against the committed tables:
python "$S/figures_check.py"
# every reported number against the committed files (writes CLAIM_EVIDENCE_MATRIX.csv)
python "$S/claim_matrix.py"
# every number in the manuscript source against the matrix: not applicable in the public repository, where the
# source files of the submitted version are not included (the script says so and exits successfully)
python "$S/paper_numbers.py"
python src/freeze.py --verify
python src/bencao_freeze.py --verify
python src/level3_score.py verify
