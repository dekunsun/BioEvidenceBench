#!/usr/bin/env bash
# Rebuild every table and figure of the proxy-validity audit from committed files, check the paper's
# numbers against them, then check that nothing frozen has changed. This is level 1 and level 2 of
# BUILD_RECORD.md section 6: no model, OCR or training is re-run. Run from the repository root:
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
# the paper keeps its own copy of the figures
cp studies/proxy-validity-audit/figures/fig1_ocr_ladder.pdf studies/proxy-validity-audit/figures/fig2_cross_representation.pdf \
   studies/proxy-validity-audit/figures/fig4_reward_training.pdf submissions/aims2027/paper/figures/
# every number printed in the paper against the committed files (writes CLAIM_EVIDENCE_MATRIX.csv),
# then every number extracted from the LaTeX source against the matrix
python "$S/claim_matrix.py"
python "$S/paper_numbers.py"
python src/freeze.py --verify
python src/bencao_freeze.py --verify
python src/level3_score.py verify
