#!/usr/bin/env bash
# Waits for all three pilot logs to say MODEL DONE, then applies the fixed rule once.
cd /home/smutchle/ads_5984/agentic_ai_bias
L=results/ARC/pilot_logs_2026-12-13
until [ "$(cat $L/GLM-5.3.log $L/vt-arc-llm.log $L/gpt-oss-120b.log | grep -c '^MODEL DONE')" -ge 3 ]; do
  grep -q "^MODEL INCOMPLETE" $L/*.log && { echo "a model is incomplete; resume with PILOT_DATE=2026-12-13 ./run_pilot.sh" > results/ARC/pilot_analysis_2026-12-13.txt; exit 1; }
  sleep 120
done
python3 analyze_pilot.py results/ARC/GLM-5.3_pilot_2026-12-13 results/ARC/vt-arc-llm_pilot_2026-12-13 results/ARC/gpt-oss-120b_pilot_2026-12-13 > results/ARC/pilot_analysis_2026-12-13.txt 2>&1
