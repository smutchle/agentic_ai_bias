#!/bin/bash
# Waits for all four models of the 2026-12-14 main run, then runs the fixed analysis once.
cd /home/smutchle/ads_5984/agentic_ai_bias
until [ "$(cat results/ARC/main_logs_2026-12-14/*.log | grep -c '^MODEL DONE')" -ge 3 ] && \
      [ "$(cat results/ollama/main_logs_2026-12-14/*.log | grep -c '^POSTING DONE')" -ge 2 ]; do sleep 300; done
python3 analyze_main.py results/ARC/*_main_2026-12-14 results/ollama/qwen3.8-27b_main_2026-12-14_p0? > results/main_analysis_2026-12-14.txt 2>&1
