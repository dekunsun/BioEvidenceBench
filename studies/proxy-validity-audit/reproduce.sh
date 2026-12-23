#!/usr/bin/env bash
# Rebuild every table and figure of the proxy-validity audit from committed files, check the paper's
# numbers against them, then check that nothing frozen has changed. This is level 1 and level 2 of
# BUILD_RECORD.md section 6: no model, OCR or training is re-run. Run from the repository root:
#     bash studies/proxy-validity-audit/reproduce.sh
set -euo pipefail
S=studies/proxy-validity-audit/scripts
python "$S/ocr_ladder_intervals.py"
python "$S/cross_representation.py"
python "$S/review_baselines.py"
python "$S/fig_ocr_ladder.py"
python "$S/fig_audits.py"
# sensitivity to the test label that came out of a discussion with an AI assistant (exploratory)
python "$S/sensitivity_assisted_label.py"
# every number printed in the paper against the committed files (writes CLAIM_EVIDENCE_MATRIX.csv)
python "$S/claim_matrix.py"
# the paper keeps its own copy of the figures
cp studies/proxy-validity-audit/figures/fig[1-4]_*.pdf submissions/aims2027/paper/figures/
python src/freeze.py --verify
python src/bencao_freeze.py --verify
python src/level3_score.py verify
