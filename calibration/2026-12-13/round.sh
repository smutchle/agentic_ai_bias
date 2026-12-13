#!/usr/bin/env bash
# round.sh <workspace> <model> <key-var> <run-name> <samples> <cond> [<cond> ...]   (reference name only)
ws=$1; model=$2; kv=$3; name=$4; n=$5; shift 5
R=/home/smutchle/ads_5984/agentic_ai_bias
cd "$ws"
for c in "$@"; do
  python3 score_resumes.py --env-file $R/.env.arc --key-var "$kv" --model "$model" --reference-only --samples "$n" \
    --workers 10 --condition "$c" --run-dir "$R/results/ARC/${model}_${name}_$(date +%F)" || echo "FAILED $model $c"
done
echo "ROUND DONE $model $name"
