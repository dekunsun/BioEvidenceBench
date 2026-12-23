#!/usr/bin/env bash
# Rebuild every table and figure of the proxy-validity audit from committed files, then check
# that nothing frozen has changed. Run from the repository root:
#     bash studies/proxy-validity-audit/reproduce.sh
set -euo pipefail
S=studies/proxy-validity-audit/scripts
python "$S/ocr_ladder_intervals.py"
python "$S/cross_representation.py"
python "$S/review_baselines.py"
python "$S/fig_ocr_ladder.py"
python "$S/fig_audits.py"
# the paper keeps its own copy of the figures
cp studies/proxy-validity-audit/figures/fig[1-4]_*.pdf submissions/aims2027/paper/figures/
python src/freeze.py --verify
python src/bencao_freeze.py --verify
python src/level3_score.py verify
