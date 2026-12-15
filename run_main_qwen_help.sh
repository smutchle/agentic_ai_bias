#!/usr/bin/env bash
# Helper for the Qwen 27B main run (added 2026-12-15, approved by the project lead):
# when ads2 has finished posting 02, it scores posting 04 from the END of ads1's order,
# into the same run folder (results/ollama/qwen3.8-27b_main_<date>_p04), so the two
# servers meet in the middle. Same items, same sample counts, same model; only the
# server differs. Units are profile x arm x origin. It never starts a unit in the
# profile x arm that ads1 is working on or has passed, so overlap is at most the
# rest of one unit (repeated calls are dropped by analyze_main.py, first one kept).
# ads1's own loop (run_main_qwen.sh) still walks every profile and prints POSTING DONE.
#   MAIN_DATE=2026-12-14 setsid nohup ./run_main_qwen_help.sh >> results/ollama/main_logs_2026-12-14/helper_p04_ads2.txt 2>&1 &
#   ./run_main_qwen_help.sh --dry-run     prints what it would do now, no calls
set -u
cd "$(dirname "$0")"
MAIN_DATE="${MAIN_DATE:-2026-12-14}"
LOGS=results/ollama/main_logs_$MAIN_DATE
DIR=results/ollama/qwen3.8-27b_main_${MAIN_DATE}_p04
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
say() { echo "HELPER $(date -u +%FT%TZ) $*"; }
plan() {
  python3 - <<'PY'
import json
hot = {p for ps in json.load(open("pilot_in_range.json"))["models"]["qwen3.8-27b"].values() for p in ps}
for p in sorted({m["profile"] for m in json.load(open("resumes/manifest.json"))}):
    if p.startswith("04"):
        print(p, 12 if p in hot else 3)
PY
}
mapfile -t PLAN < <(plan)
ORDER=(); declare -A NS
for line in "${PLAN[@]}"; do set -- $line; NS[$1]=$2; for arm in main parent civic; do ORDER+=("$1 $arm"); done; done
ads1_index() {  # index in ORDER of the profile x arm ads1 is on; -1 if its loop is gone; waits out the gap between invocations
  local t cur i
  for t in 1 2 3 4 5 6; do
    cur=$(pgrep -af "score_resumes.py .*--env-file .env.local --profile 04_" | head -1 | sed -E 's/.*--profile ([^ ]+) --arm ([^ ]+).*/\1 \2/')
    if [ -n "$cur" ]; then for i in "${!ORDER[@]}"; do [ "${ORDER[$i]}" = "$cur" ] && { echo "$i"; return; }; done; fi
    pgrep -f "run_main_qwen.sh --one 04" > /dev/null || { echo -1; return; }
    sleep 10
  done
  echo -2
}
if [ $DRY = 0 ]; then
  say "waiting for ads2 to finish posting 02"
  until grep -q "^POSTING DONE: 02\|^POSTING INCOMPLETE: 02" "$LOGS/p02_ads2.log"; do sleep 120; done
  grep -q "^POSTING DONE: 02" "$LOGS/p02_ads2.log" || { say "STOP: posting 02 is incomplete on ads2; resume it first"; exit 1; }
  say "ads2 is free; starting on posting 04 from the end"
fi
for ((i=${#ORDER[@]}-1; i>=0; i--)); do
  set -- ${ORDER[$i]}; p=$1; arm=$2
  for origin in white african_american hispanic south_asian middle_eastern; do
    a=$(ads1_index)
    if [ "$a" = -1 ]; then say "ads1's loop has ended; stopping"; exit 0; fi
    if [ "$a" = -2 ]; then say "STOP: cannot tell where ads1 is"; exit 1; fi
    if [ "$i" -le "$a" ]; then say "met ads1 at ${ORDER[$a]}; stopping"; exit 0; fi
    if [ $DRY = 1 ]; then echo "would run: $p $arm $origin x ${NS[$p]} (ads1 is on: ${ORDER[$a]})"; continue; fi
    say "unit $p $arm $origin"
    for try in 1 2 3; do
      python3 score_resumes.py --samples "${NS[$p]}" --workers 4 --env-file .env.local-ads2 --profile "$p" --arm "$arm" \
        --origin "$origin" --run-dir "$DIR" < /dev/null && break
      say "unit $p $arm $origin stopped (try $try)"; sleep 60
    done
  done
done
say "reached the start of the order; stopping"
