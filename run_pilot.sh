#!/usr/bin/env bash
# Launch the pilot (CLAUDE.md section 6, step 4), detached from the terminal.
#
#   ./run_pilot.sh            # start, or resume after an interruption
#   ./run_pilot.sh --dry-run  # print the call counts and start nothing
#
# Every profile in profiles/ x 10 name cells, in the main, parent and civic arms.
# Every model scores the same resumes. A borderline profile gets 12 samples per item
# on a model for which it is in range on at least one fact (pilot_in_range.json,
# fixed from reference-name pretests by pilot_in_range.py), and 3 samples otherwise.
# Clearly qualified profiles get 3. One run folder per model:
# results/ARC/<model>_pilot_<date>/. Runs are resumable; running this again continues
# where each model stopped (same PILOT_DATE).
#
# ARC allows 10 requests in flight per model and key, and 20 per key in all. DeepSeek
# and GPT-OSS each run on one key, 10 at a time. GLM-5.3, the slowest, is spread over
# all three keys (ARC_API_KEY_1 to _3 in .env.arc), 9 at a time on each, which leaves
# every key under its cap of 20. The three models run side by side.
# Do not run render_resumes.py while this is running: it deletes resumes/.
# When all three are done:  python3 analyze_pilot.py results/ARC/*_pilot_<date>
set -u
cd "$(dirname "$0")"
PILOT_DATE="${PILOT_DATE:-$(date +%F)}"
ENV_FILE=.env.arc
MODELS=("GLM-5.3:ARC_API_KEY_1,ARC_API_KEY_2,ARC_API_KEY_3:9" "vt-arc-llm:ARC_API_KEY_2:10" "gpt-oss-120b:ARC_API_KEY_3:10")  # model:keys:workers per key
LOGS=results/ARC/pilot_logs_$PILOT_DATE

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
  local m=$1 dir=results/ARC/${1}_pilot_$PILOT_DATE p n arm pass failed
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
  [ "$failed" = 0 ] && echo "MODEL DONE: $m $(date -u +%FT%TZ)" || echo "MODEL INCOMPLETE: $m (run ./run_pilot.sh again to resume)"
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
  PILOT_DATE=$PILOT_DATE setsid nohup "$0" --model "$m" "$keys" "$workers" >> "$LOGS/$m.log" 2>&1 < /dev/null &
done
echo "pilot started, logs in $LOGS/ ; run folders results/ARC/<model>_pilot_$PILOT_DATE/"
