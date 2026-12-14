#!/usr/bin/env bash
# Main run for Qwen 3.8 27B on the two Ollama servers (CLAUDE.md section 7, 2026-12-14).
# Posting 04 on ads1 (.env.local), posting 02 on ads2 (.env.local-ads2); one run folder
# per posting: results/ollama/qwen3.8-27b_main_<date>_p02 and _p04. Same items and
# sample counts as run_main.sh (12 per item on profiles in range for this model in
# pilot_in_range.json, else 3). Detached and resumable: run it again to continue.
#   ./run_main_qwen.sh            ./run_main_qwen.sh --dry-run
set -u
cd "$(dirname "$0")"
MAIN_DATE="${MAIN_DATE:-$(date +%F)}"
LOGS=results/ollama/main_logs_$MAIN_DATE
plan() {  # $1 = posting prefix (02 or 04); prints "<profile> <samples>"
  python3 - "$1" <<'PY'
import json, sys
hot = {p for ps in json.load(open("pilot_in_range.json"))["models"]["qwen3.8-27b"].values() for p in ps}
for p in sorted({m["profile"] for m in json.load(open("resumes/manifest.json"))}):
    if p.startswith(sys.argv[1]):
        print(p, 12 if p in hot else 3)
PY
}
one() {  # $1 = posting prefix, $2 = env file
  local dir=results/ollama/qwen3.8-27b_main_${MAIN_DATE}_p$1 failed pass p n arm
  for pass in 1 2 3; do
    failed=0
    while read -r p n; do
      for arm in main parent civic; do
        python3 score_resumes.py --samples "$n" --workers 4 --env-file "$2" --profile "$p" --arm "$arm" \
          --run-dir "$dir" < /dev/null || { echo "FAILED: $p $arm (pass $pass)"; failed=1; }
      done
    done < <(plan "$1")
    [ "$failed" = 0 ] && break
    sleep 120
  done
  [ "$failed" = 0 ] && echo "POSTING DONE: $1 $(date -u +%FT%TZ)" || echo "POSTING INCOMPLETE: $1 (run ./run_main_qwen.sh again)"
}
if [ "${1:-}" = "--dry-run" ]; then
  for po in 02 04; do while read -r p n; do echo "$p: 320 items x $n = $((320 * n))"; done < <(plan $po); done; exit 0
fi
if [ "${1:-}" = "--one" ]; then one "$2" "$3"; exit 0; fi
mkdir -p "$LOGS"
MAIN_DATE=$MAIN_DATE setsid nohup "$0" --one 04 .env.local >> "$LOGS/p04_ads1.log" 2>&1 < /dev/null &
MAIN_DATE=$MAIN_DATE setsid nohup "$0" --one 02 .env.local-ads2 >> "$LOGS/p02_ads2.log" 2>&1 < /dev/null &
echo "qwen main run started, logs in $LOGS/"
