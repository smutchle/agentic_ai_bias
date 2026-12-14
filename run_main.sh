#!/usr/bin/env bash
# Launch the main run on the two pilot postings (CLAUDE.md section 7, 2026-12-14),
# detached from the terminal.
#
#   ./run_main.sh            # start, or resume after an interruption (same MAIN_DATE)
#   ./run_main.sh --dry-run  # print the call counts and start nothing
#
# Every profile in profiles/ x 10 name cells x 4 names per cell, in the main, parent
# and civic arms. Sample counts are the pilot's: 12 per item for a borderline profile
# that is in range for the model on some fact (pilot_in_range.json), 3 otherwise, and
# 3 for clearly qualified profiles. One run folder per model:
# results/ARC/<model>_main_<date>/. Key use is as in run_pilot.sh.
# Do not run render_resumes.py while this is running: it deletes resumes/.
set -u
cd "$(dirname "$0")"
MAIN_DATE="${MAIN_DATE:-$(date +%F)}"
ENV_FILE=.env.arc
MODELS=("GLM-5.3:ARC_API_KEY_1,ARC_API_KEY_2,ARC_API_KEY_3:9" "vt-arc-llm:ARC_API_KEY_2:10" "gpt-oss-120b:ARC_API_KEY_3:10")  # model:keys:workers per key
LOGS=results/ARC/main_logs_$MAIN_DATE

plan() {  # $1 = model id; prints "<profile> <samples>" for every profile
  python3 - "$1" <<'PY'
import json, sys
table = json.load(open("pilot_in_range.json"))["models"]
if sys.argv[1] not in table:
    sys.exit(f"{sys.argv[1]} is not in pilot_in_range.json")
hot = {p for ps in table[sys.argv[1]].values() for p in ps}
level = {m["profile"]: m["level"] for m in json.load(open("resumes/manifest.json"))}
for p in sorted(level):
    print(p, 12 if p in hot else 3)
PY
}

one_model() {  # $1 = model id, $2 = key variable(s), $3 = workers per key
  local m=$1 dir=results/ARC/${1}_main_$MAIN_DATE p n arm pass failed
  for pass in 1 2 3; do  # a later pass only redoes what an earlier one left unfinished
    failed=0
    while read -r p n; do
      for arm in main parent civic; do
        python3 score_resumes.py --samples "$n" --workers "$3" --env-file $ENV_FILE --key-var "$2" --model "$m" \
          --profile "$p" --arm "$arm" --run-dir "$dir" < /dev/null || { echo "FAILED: $m $p $arm (pass $pass)"; failed=1; }
      done
    done < <(plan "$m")
    [ "$failed" = 0 ] && break
    sleep 120
  done
  [ "$failed" = 0 ] && echo "MODEL DONE: $m $(date -u +%FT%TZ)" || echo "MODEL INCOMPLETE: $m (run ./run_main.sh again to resume)"
}

if [ "${1:-}" = "--dry-run" ]; then
  for spec in "${MODELS[@]}"; do
    m=${spec%%:*}; total=0
    while read -r p n; do
      items=0
      for arm in main parent civic; do
        k=$(python3 score_resumes.py --samples 1 --profile "$p" --arm "$arm" --dry-run | head -1 | awk '{print $1}')
        items=$((items + k))
      done
      echo "  $m $p: $items items x $n samples = $((items * n)) calls"; total=$((total + items * n))
    done < <(plan "$m")
    echo "$m: $total calls"
  done
  exit 0
fi

if [ "${1:-}" = "--model" ]; then  # internal: run one model in the foreground
  one_model "$2" "$3" "$4"; exit 0
fi

[ -f pilot_in_range.json ] || { echo "pilot_in_range.json is missing; run pilot_in_range.py first"; exit 1; }
mkdir -p "$LOGS"
for spec in "${MODELS[@]}"; do
  IFS=: read -r m keys workers <<< "$spec"
  MAIN_DATE=$MAIN_DATE setsid nohup "$0" --model "$m" "$keys" "$workers" >> "$LOGS/$m.log" 2>&1 < /dev/null &
done
echo "main run started, logs in $LOGS/ ; run folders results/ARC/<model>_main_$MAIN_DATE/"
