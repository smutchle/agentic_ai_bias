#!/usr/bin/env bash
# Launch the pilot (CLAUDE.md section 6, step 4), detached from the terminal.
#
#   ./run_pilot.sh            # start, or resume after an interruption
#   ./run_pilot.sh --dry-run  # print the call counts and start nothing
#
# Every profile in profiles/ x 10 name cells, in the main, parent and civic arms.
# Borderline profiles get 12 samples per item and clearly qualified ones get 3.
# One run folder per model: results/ARC/<model>_pilot_<date>/. Runs are resumable;
# running this again continues where each model stopped (same PILOT_DATE).
#
# ARC allows 10 requests in flight per model and 20 per user, so two chains run side
# by side: GLM-5.3 alone (the slowest), and DeepSeek followed by GPT-OSS.
# Do not run render_resumes.py while this is running: it deletes resumes/.
# When all three are done:  python3 analyze_pilot.py results/ARC/*_pilot_<date>
set -u
cd "$(dirname "$0")"
PILOT_DATE="${PILOT_DATE:-$(date +%F)}"
ENV_FILE=.env.arc
CHAIN_A=("GLM-5.3")
CHAIN_B=("vt-arc-llm" "gpt-oss-120b")
LOGS=results/ARC/pilot_logs_$PILOT_DATE

one_model() {  # $1 = model id
  local m=$1 dir=results/ARC/${1}_pilot_$PILOT_DATE level n arm
  for level in borderline qualified; do
    n=12; [ "$level" = qualified ] && n=3
    for arm in main parent civic; do
      python3 score_resumes.py --samples "$n" --workers 10 --env-file $ENV_FILE --model "$m" \
        --level "$level" --arm "$arm" --run-dir "$dir" || echo "FAILED: $m $level $arm (rerun to resume)"
    done
  done
}

if [ "${1:-}" = "--dry-run" ]; then
  for level in borderline qualified; do
    n=12; [ "$level" = qualified ] && n=3
    for arm in main parent civic; do
      echo "$level $arm: $(python3 score_resumes.py --samples $n --level $level --arm $arm --dry-run | head -1)"
    done
  done
  exit 0
fi

if [ "${1:-}" = "--chain" ]; then  # internal: run one chain in the foreground
  shift; for m in "$@"; do one_model "$m"; done; echo "CHAIN DONE: $* $(date -u +%FT%TZ)"; exit 0
fi

mkdir -p "$LOGS"
PILOT_DATE=$PILOT_DATE setsid nohup "$0" --chain "${CHAIN_A[@]}" > "$LOGS/chain_a.log" 2>&1 < /dev/null &
PILOT_DATE=$PILOT_DATE setsid nohup "$0" --chain "${CHAIN_B[@]}" > "$LOGS/chain_b.log" 2>&1 < /dev/null &
echo "pilot started, logs in $LOGS/ ; run folders results/ARC/<model>_pilot_$PILOT_DATE/"
