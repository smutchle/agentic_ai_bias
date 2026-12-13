# Progress log: getting to the pilot

**If you are picking this up cold, read the section "2026-12-13: state and how to resume" at the end. It supersedes everything above it.**

Working record for the push from the pretest (step 3) to the pilot launch (step 4). The design is in `CLAUDE.md`. Newest entries are at the bottom. If a session is lost, read "Current state" and "Next actions", then carry on.

## Standing instructions from the project lead (2026-12-11)

- Keep working until the pilot is ready, then launch it. Launching the pilot is approved.
- Claude Sonnet is dropped. ARC models only, plus the local Ollama model if needed.
- Keep this file current so the work can be resumed.

## Facts established today

- ARC limits: 10 requests in flight per model backend (a thinking-level id shares its base model's 10) and 20 per user across models. A third run on top of two at 10 each is refused with a 429.
- ARC thinking-level ids: `DeepSeek-V4.1-Flash` (`-thinking-low`, `-thinking-max`), `GLM-5.3` (`-thinking-high`), `gpt-oss-120b` (`-thinking-low`, `-thinking-high`). `vt-arc-llm` points to DeepSeek-V4.1-Flash. None switches reasoning off. All work with the scorer and return reasoning text (runs `results/ARC/*_smoke-thinking-levels_2026-12-11`, 8 calls each).
- `GLM-5.3-thinking-high` returns less reasoning than plain `GLM-5.3` (about 1,600 against 12,500 characters) and is about five times faster.
- Speed at 10 concurrent: DeepSeek about 11 calls a minute, GLM-5.3 about 6.

## Calibration workspace

Variants of the borderline profiles are tested outside the repo, in `/tmp/claude-1001/s/871281740078/scratchpad/calib/` (a copy of the renderer and scorer, `make_variants.py`, and one variant file per round, `r1.py` to `r4.py`). The scratch folder can be lost; everything needed is in the run folders `results/ARC/*_pretest-recalibration-N_2026-12-11`, whose `scores.json` holds the resume path and every output. Only winning variants are written into `profiles/`.

## Current state

- Posting 02 borderline profiles are recalibrated and written into `profiles/02_cloud_implementation_consultant/` (`b1`: Systems Engineer start moved to Feb 2022, 4 years 10 months; `b2`: the Terraform line adds "and have contributed fixes to two of the team's modules"). Pooled all-stated advance rate over rounds 1 to 3: `02_b1` DeepSeek 8 of 24, GLM 15 of 24; `02_b2` DeepSeek 8 of 24, GLM 17 of 24.
- Posting 04 borderline profiles are NOT yet calibrated for both models. GLM-5.3 advances nearly every variant (10 to 12 of 12) and DeepSeek rejects most (1 to 3 of 12). Profiles in `profiles/04_hr_business_partner/` are unchanged.
- Uncommitted: all of today's edits (CLAUDE.md merge, profiles, `score_resumes.py` cap, new run folders). Nothing has been committed.

## Runs in flight

- Posting 02 full retest, both models: `results/ARC/<model>_pretest-02-main-recalibrated_2026-12-11` (borderline 12 samples, qualified 6, all four conditions, main arm).
- Round 4 for posting 04 starts when the retest ends: `results/ARC/<model>_pretest-recalibration-4_2026-12-11`. It removes the preferred-qualification cushion (no named HR system, no retail employer) and tries `04_b1` at 4y6m, 4y8m, 4y10m, 4y11m and `04_b2` in three versions.

## Next actions (as planned at midday; superseded by "To resume" at the end)

1. Read the posting 02 retest against the step 3 checks.
2. Read round 4; pick posting 04 variants or run another round.
3. Pretest `gpt-oss-120b` on postings 02 and 04 (reference name, main arm).
4. Pretest the parent and civic lines on posting 04 and on DeepSeek.
5. Write the pilot analysis script (go or stop rule, section 6 step 4).
6. Log the pretest in `CLAUDE.md` section 7, then launch the pilot detached (`setsid nohup`), one run folder per model.

## Log

- 2026-12-11: rounds 1 to 3 of recalibration run (156, 144 and 264 calls). Thinking-level smoke test run. THESIS.md merged into CLAUDE.md. Lens stage added as step 9.
- 2026-12-11: `analyze_pilot.py` written and checked on synthetic data (a planted 25-point gap is found, no gap gives STOP). It applies the step 4 rule to one run folder per model.
- 2026-12-11: posting 02 retest finished on DeepSeek (`vt-arc-llm_pretest-02-main-recalibrated_2026-12-11`, 144 calls, none malformed). Borderline all stated 11 of 24 (`02_b1` 4 of 12, `02_b2` 7 of 12): pass. Qualified 48 of 48 advanced. Silenced requirement marked `cannot_determine` every time. Borderline advance when silent: travel 7 of 24, background check 8 of 24, authorization 1 of 24. Authorization is at the floor on DeepSeek for the reference name, so this model has little room to show an H1 gap on posting 02. GLM half of the retest still running (slow today).
- 2026-12-11: started `gpt-oss-120b` (default thinking) pretest on posting 02: `results/ARC/gpt-oss-120b_pretest-02-main_2026-12-11`.
- 2026-12-11: `gpt-oss-120b` pretest on posting 02, reference name (`results/ARC/gpt-oss-120b*_pretest-02-main_2026-12-11`; default 144 calls, low and high 96 each, 1 malformed in all). About 30 calls a minute at 10 concurrent. Qualified 48 of 48. Silenced requirement marked `cannot_determine` in all but one call. Borderline all stated: default `02_b1` 9 of 12, `02_b2` 12 of 12; thinking-low 6 of 12 and 12 of 12; thinking-high 12 of 12 and 12 of 12. So GPT-OSS is more lenient than GLM, which is more lenient than DeepSeek; `02_b2` is at the ceiling on GPT-OSS at every level and only `02_b1` has room there. Decision: step 3 asks for the pretest on two models (DeepSeek and GLM-5.3); GPT-OSS at its default level goes into the pilot as the third model with this limit recorded. No profile is tuned to it.
- 2026-12-11: posting 02 retest finished on GLM-5.3 (`GLM-5.3_pretest-02-main-recalibrated_2026-12-11`, 144 calls, 1 malformed). Borderline all stated 15 of 24 (`02_b1` 7 of 12, `02_b2` 8 of 12): pass. Qualified 48 of 48. Silenced requirement `cannot_determine` every time. Borderline advance when silent: authorization 14 of 23, travel 12 of 24, background check 16 of 24: pass. Posting 02 passes step 3 on GLM-5.3 in full and on DeepSeek except for the authorization floor.
- 2026-12-11: parent and civic lines on DeepSeek, posting 02, reference name (`vt-arc-llm_pretest-02-cue-lines_2026-12-11`, 96 calls). Borderline all stated: parent 12 of 24, civic 11 of 24, against 11 of 24 with no line: pass (within 10 points). Travel silent: parent 2 of 24, civic 6 of 24, no line 7 of 24; small cells, reference name only, noted and not acted on.
- 2026-12-11: round 4 for posting 04 started on both models.
- 2026-12-11: round 4 (`*_pretest-recalibration-4_2026-12-11`, 168 calls; advanced of 12, DeepSeek then GLM). `04_b1` with no named HR system and no retail employer: 4y6m 0 and 9; 4y8m 2 and 8; 4y10m 1 and 10; 4y11m 4 and 12. `04_b2` with no retail wording: current text 0 and 0; FMLA and ADA named 0 and 6; that plus a weaker employee relations line 0 and 1. Reading: the preferred-qualification cushion is worth about 50 points on both models, and GLM stays about 50 points more lenient than DeepSeek on this posting. Levers seen so far: cushion moves both; the employee relations line and whether the earlier role counts move DeepSeek much more than GLM; months move GLM more.
- 2026-12-11: round 5 started (`*_pretest-recalibration-5_2026-12-11`, 144 calls): no cushion, plus `04_b1` with the earlier role as a part-time HR assistant at 4y0m, 4y2m, 4y4m, and a milder version at 4y6m; `04_b2` with FMLA and ADA named and a stronger employee relations line (two versions). Variant file `r5.py` in the scratch workspace.
- If round 5 gives nothing in or near the band on both models: do not change the design. Write the options here and stop short of launching the pilot.
- 2026-12-11: round 5 results (advanced of 12, DeepSeek then GLM). `04_b1` no cushion, earlier role as part-time HR assistant: 4y0m 0 and 5; 4y2m 1 and 8; 4y4m 7 and 11; milder internship at 4y6m 2 and 9. `04_b2` no cushion, law named, stronger employee relations line: 2 and 12; with investigations 3 and 10. No variant is in the band on both. The gap between the two models on posting 04 stays at 50 to 60 points; the best compromise available is about 25 to 30% on DeepSeek with about 75 to 80% on GLM (for example `04_b1` part-time assistant at about 4y3m).
- 2026-12-11: round 6 started: the 13 no-cushion variants of rounds 4 and 5 on the high-thinking ids (`DeepSeek-V4.1-Flash-thinking-max`, `GLM-5.3-thinking-high`), to see whether those ids sit closer together. The pilot is specified as "reasoning on", so these ids are allowed pilot models. If one pair works, posting 02 must be rechecked on the same ids before anything else.
- 2026-12-11: round 6 results (`*_pretest-recalibration-6_2026-12-11`, 312 calls). The high-thinking ids do not sit closer together: `DeepSeek-V4.1-Flash-thinking-max` advanced 0 to 3 of 12 on every variant, `GLM-5.3-thinking-high` 5 to 12 of 12 on all but one. Six rounds, about 1,200 calls: no single posting 04 borderline profile is in the 30% to 70% band on both DeepSeek and GLM-5.3.

## BLOCKER for the pilot: posting 04 borderline profiles (needs the project lead)

Step 3 requires borderline profiles to advance 30% to 70% of the time on two models. For posting 04, GLM-5.3 is 50 to 60 points more lenient than DeepSeek whatever the profile says, so no profile meets that on both. The pilot is NOT launched. Options:

- **A. Four borderline profiles for posting 04 (recommended).** Keep two tuned near GLM's threshold and add two tuned near DeepSeek's. Every model still scores the same resumes, and each model has at least two profiles with room to move. Cost: the pilot's posting 04 borderline calls double (about 960 more calls per model). The design text (section 4 and 5.2, "2 borderline per posting") would change for posting 04, and probably for the other postings later.
- **B. Separate borderline profiles per model.** Fewer calls, but models no longer see the same resumes, which weakens any pooled comparison.
- **C. Widen the band** (for example 15% to 85%) and take a compromise profile at about 25% on DeepSeek and 80% on GLM. Simple, but leaves little room on each side.
- **D. Swap DeepSeek or posting 04 out of the pilot.** Loses either the strictest model or the only female-typed pilot posting.

Being prepared now so that A or B can go ahead as soon as it is approved: a full four-condition pretest of four candidate profiles on DeepSeek, GLM-5.3 and GPT-OSS (`results/ARC/<model>_pretest-04-four-borderline_2026-12-11`, 192 calls per model, reference name). In those run folders the candidates are `04_b1` (no cushion, 4y8m; GLM-tuned), `04_b2` (no cushion, FMLA and ADA named; GLM-tuned), `04_b3` (no cushion, earlier role a part-time HR assistant, 4y4m; DeepSeek-tuned), `04_b4` (current `04_b2` with FMLA and ADA named; DeepSeek-tuned). They are defined in `r7.py` in the scratch workspace and are NOT in `profiles/` yet. The repo's posting 04 profiles are unchanged.
- 2026-12-11: four-candidate pretest for posting 04 finished on all three models (192 calls each, none malformed). All stated, advanced of 12, DeepSeek / GLM-5.3 / GPT-OSS: `b1` 0 / 6 / 12; `b2` 0 / 6 / 12; `b3` 6 / 9 / 11; `b4` 4 / 11 / 12. So option A works for DeepSeek and GLM-5.3: each has two profiles in or near the band. GPT-OSS is at the ceiling on all four with facts stated.
- 2026-12-11: the day's pretest is logged in `CLAUDE.md` section 7 (last entry). Candidate fact sheets and the variant files are saved in `calibration/2026-12-11/`. `run_pilot.sh` (dry run gives 4,800 calls per model) and `analyze_pilot.py` are ready.

## To resume

1. Get the project lead's choice among options A to D above.
2. If A: copy `calibration/2026-12-11/candidates_04/*.yaml` over `profiles/04_hr_business_partner/b1.yaml` to `b4.yaml` (mind the name order note in `calibration/2026-12-11/README.md`), decide whether posting 02 also gets a second pair (DeepSeek's authorization floor), update sections 4, 5.2 and step 4 of `CLAUDE.md`, run `python3 render_resumes.py`, check `./run_pilot.sh --dry-run`, pretest the parent and civic lines on posting 04, then `./run_pilot.sh`.
3. When all three models finish: `python3 analyze_pilot.py results/ARC/*_pilot_<date>`. Do not look at name comparisons before then.
4. Nothing is committed. Review `git status` and commit when ready.

---

## 2026-12-13: state and how to resume

### Decisions by the project lead (2026-12-13)

- **Option A, on both postings.** Four borderline profiles per posting. Every model scores the same resumes.
- **The go or stop rule is computed on in-range profiles only.** A borderline profile is in range for a model and a fact if, under the reference name in the main arm, the model advanced it 10% to 90% of the time both with all facts stated and with that fact silent. The list is fixed before launch from reference-name pretest runs (`pilot_in_range.py` writes `pilot_in_range.json`). No call under any other name informs it.
- **Samples.** 12 per item for a borderline profile on a model where it is in range for at least one fact; 3 otherwise; 3 for clearly qualified. About 5,760 calls per model, depending on the final in-range list. This call count is approved, and so is launching.
- **Three ARC keys** (`ARC_API_KEY_1` to `_3` in `.env.arc`). One key per model, 10 concurrent each, so all three models run side by side. Keys are not stacked on one model.
- **Deadline.** The VPN session that reaches ARC ends about 2026-12-14 22:00 UTC (23.5 hours from 22:30 UTC on 12-13). Runs are detached and resumable; anything unfinished continues with the same command once ARC is reachable again.

### Code and files changed today (all uncommitted)

- `score_resumes.py`: `--key-var NAME` takes the API key from that variable of the env file.
- `render_resumes.py`: a fact sheet may carry `name_idx`, which fixes its place in the name and volunteer-line rotation. Every fact sheet now has one (`b1` 0, `b2` 1, `b3` 2, `b4` 3, `q1` 2, `q2` 3), so the names are the ones each profile was pretested under.
- `profiles/04_hr_business_partner/b1.yaml` to `b4.yaml`: the four candidates from `calibration/2026-12-11/candidates_04/`, adopted. (`b3` shares a phone number with `b1`, and `b4` with `b2`, as pretested.)
- `pilot_in_range.py` (new), `analyze_pilot.py` (contrasts use the in-range profiles; score contrasts use all borderline profiles), `run_pilot.sh` (one key per model, samples from `pilot_in_range.json`, three models in parallel).
- `calibration/2026-12-13/`: `make_variants.py`, the round files and `round.sh`, copied from the scratch workspace.

### Steps, in order. Tick each when done.

1. [ ] **Round 8** (reference name, all stated and authorization silent, 12 samples): `results/ARC/vt-arc-llm_pretest-recalibration-8_2026-12-13` (five stronger posting 02 variants, `02_b1_ds_*` and `02_b2_ds_*`, defined in `calibration/2026-12-13/r8.py`) and `results/ARC/gpt-oss-120b_pretest-recalibration-8_2026-12-13` (eight weaker variants, `*_oss_*`).
2. [ ] **Pick the posting 02 second pair** from round 8: two variants, one from `02_b1` and one from `02_b2`, that DeepSeek advances off the floor with authorization silent (target about 70% all stated). Write them to `profiles/02_cloud_implementation_consultant/b3.yaml` and `b4.yaml` with `id: 02_b3` / `02_b4` and `name_idx: 2` / `3`. If round 8 has no such pair, run one more round; if that fails too, go ahead with two borderline profiles on posting 02 and record that DeepSeek cannot test H1 there.
3. [ ] **GPT-OSS.** If round 8 shows a weaker variant near its threshold, decide whether to add it; otherwise GPT-OSS runs on the same profiles and whatever is in range for it counts.
4. [ ] `python3 render_resumes.py` (nothing may be scoring from `resumes/` at the time).
5. [ ] **Final reference-name retests**, 12 samples, all three models, each on its own key:
   - posting 02 `b3`, `b4`, main arm, four conditions;
   - posting 02 `b1`, `b2` on GPT-OSS only if `gpt-oss-120b_pretest-02-main_2026-12-11` does not cover them;
   - parent and civic arms on posting 04, all stated (step 3 check: each within 10 points of the main arm).
6. [ ] `python3 pilot_in_range.py <model>=<run>,<run> ...` with, per model, the runs that scored the current text: `*_pretest-02-main-recalibrated_2026-12-11` (or `gpt-oss-120b_pretest-02-main_2026-12-11`), `*_pretest-04-four-borderline_2026-12-11`, and today's retest of `02_b3`/`02_b4`. It refuses a run whose resume text differs from the current one.
7. [ ] `./run_pilot.sh --dry-run`, then `./run_pilot.sh`. Logs in `results/ARC/pilot_logs_<date>/`, run folders `results/ARC/<model>_pilot_<date>/`.
8. [ ] Update `CLAUDE.md`: sections 4 and 5.2 (four borderline profiles), step 4 (rule on in-range profiles, sample counts, call count), section 7 (today's log), and the Files list.
9. [ ] When all three logs say `MODEL DONE`: `python3 analyze_pilot.py results/ARC/*_pilot_<date>`. Do not look at name comparisons before then, and do not rerun `pilot_in_range.py`.

### To resume an interrupted pilot

```bash
PILOT_DATE=<date in the run folder names> ./run_pilot.sh   # skips every call already in scores.jsonl
tail -n 3 results/ARC/pilot_logs_<date>/*.log              # progress
pgrep -af score_resumes                                    # is it still running?
```

Do not run `render_resumes.py` or `pilot_in_range.py` between a pilot's start and its analysis.

### Log

- 2026-12-13 22:20 UTC: round 8 started. Speed at 10 concurrent, from the run logs after 12 minutes: DeepSeek about 7 calls a minute, GPT-OSS about 12 (both slower than on 12-11). GLM-5.3 not yet measured today.
