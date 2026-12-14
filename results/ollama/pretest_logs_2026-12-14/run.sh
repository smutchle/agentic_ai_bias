#!/bin/bash
# Qwen 3.8 27B reference-name pretest, main arm. Posting 02 on ads1, posting 04 on ads2. Resumable: rerun this script.
cd /home/smutchle/ads_5984/agentic_ai_bias
L=results/ollama/pretest_logs_2026-12-14
one() { # env posting tag
  for lv in "borderline 12" "qualified 6"; do set -- "$1" "$2" "$3" $lv
    python3 score_resumes.py --env-file "$1" --reference-only --arm main --posting "$2" --level "$4" --samples "$5" --workers 4 \
      --run-dir "results/ollama/qwen3.8-27b_pretest-$3-main_2026-12-14" || echo "FAILED $3 $4"
  done; echo "HOST DONE $3 $(date -u +%FT%TZ)"; }
one .env.local 02_cloud_implementation_consultant 02 > $L/02_ads1.log 2>&1 &
one .env.local-ads2 04_hr_business_partner 04 > $L/04_ads2.log 2>&1 &
wait
