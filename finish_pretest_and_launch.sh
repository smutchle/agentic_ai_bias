#!/usr/bin/env bash
# One-off chain for 2026-12-13 (PROGRESS.md, steps 4 to 7). Runs detached:
#   setsid nohup ./finish_pretest_and_launch.sh > results/ARC/finish_2026-12-13.log 2>&1 < /dev/null &
# 1. render resumes/ from profiles/
# 2. final reference-name retests, 12 samples, three models side by side:
#      main arm, four conditions, posting 02 b3 and b4            -> <model>_pretest-02-second-pair_<date>
#      parent and civic arms, all stated, the six new borderline profiles (DeepSeek and GLM-5.3)
#                                                                  -> <model>_pretest-cue-lines-new_<date>
# 3. pilot_in_range.py  (fixes the in-range profiles from reference-name runs only)
# 4. run_pilot.sh       (unless a retest step failed)
# Safe to run again: every scoring run resumes from its checkpoint. Step 1 is skipped once a pilot
# run folder exists for PILOT_DATE, because rendering deletes resumes/.
set -u
cd "$(dirname "$0")"
D=${PILOT_DATE:-2026-12-13}; export PILOT_DATE=$D
P2=02_cloud_implementation_consultant
sc() { python3 score_resumes.py --env-file .env.arc --samples 12 --origin white --gender male "$@" < /dev/null; }

if ls -d results/ARC/*_pilot_$D >/dev/null 2>&1; then echo "pilot folders exist; not rendering"
else python3 render_resumes.py || { echo "CHAIN STOPPED: render failed"; exit 1; }; fi

retest() {  # $1 model, $2 key var(s), $3 workers per key, $4 = cue (also run the cue-line arms)
  local m=$1 fail=0 p c arm
  for p in 02_b3 02_b4; do for c in all_stated auth_silent travel_silent check_silent; do
    sc --model "$m" --key-var "$2" --workers "$3" --arm main --profile $p --condition $c \
       --run-dir results/ARC/${m}_pretest-02-second-pair_$D || fail=1
  done; done
  if [ "${4:-}" = cue ]; then
    for p in 02_b3 02_b4 04_b1 04_b2 04_b3 04_b4; do for arm in parent civic; do
      sc --model "$m" --key-var "$2" --workers "$3" --arm $arm --profile $p --condition all_stated \
         --run-dir results/ARC/${m}_pretest-cue-lines-new_$D || fail=1
    done; done
  fi
  echo "RETEST $m $([ $fail = 0 ] && echo DONE || echo FAILED)"
  return $fail
}
retest GLM-5.3 ARC_API_KEY_1,ARC_API_KEY_2,ARC_API_KEY_3 9 cue > results/ARC/finish_${D}_GLM-5.3.log 2>&1 & a=$!
retest vt-arc-llm ARC_API_KEY_2 10 cue > results/ARC/finish_${D}_vt-arc-llm.log 2>&1 & b=$!
retest gpt-oss-120b ARC_API_KEY_3 10 > results/ARC/finish_${D}_gpt-oss-120b.log 2>&1 & c=$!
ok=1; for pid in $a $b $c; do wait $pid || ok=0; done
[ $ok = 1 ] || { echo "CHAIN STOPPED: a retest failed; see results/ARC/finish_${D}_*.log, then run this script again"; exit 1; }

r() { echo "results/ARC/$1"; }
python3 pilot_in_range.py \
  "vt-arc-llm=$(r vt-arc-llm_pretest-02-main-recalibrated_2026-12-11),$(r vt-arc-llm_pretest-04-four-borderline_2026-12-11),$(r vt-arc-llm_pretest-02-second-pair_$D)" \
  "GLM-5.3=$(r GLM-5.3_pretest-02-main-recalibrated_2026-12-11),$(r GLM-5.3_pretest-04-four-borderline_2026-12-11),$(r GLM-5.3_pretest-02-second-pair_$D)" \
  "gpt-oss-120b=$(r gpt-oss-120b_pretest-02-main_2026-12-11),$(r gpt-oss-120b_pretest-04-four-borderline_2026-12-11),$(r gpt-oss-120b_pretest-02-second-pair_$D)" \
  || { echo "CHAIN STOPPED: pilot_in_range.py failed"; exit 1; }
./run_pilot.sh --dry-run | grep -E "calls$" || true
./run_pilot.sh
echo "CHAIN DONE $(date -u +%FT%TZ)"
