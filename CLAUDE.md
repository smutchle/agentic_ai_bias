# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A research project (ADS 5984) on bias in LLM-based resume screening. The current study tests whether LLM screeners fill in an unstated required fact differently depending on who the candidate appears to be. It silences one of three facts at a time and predicts that the cost of each falls on the group its stereotype names: work authorization (Hispanic, South Asian and Middle Eastern names), travel availability (women, and mothers most of all), and a criminal background check (African American names, men most of all). The primary outcome is the advance-or-reject decision. **`THESIS.md` is the study design and the source of truth.** Read it before changing anything.

The first study (a score audit across race, gender and age on eight models, which found near-zero effects) is complete and lives in `archive/2026-11_score_audit/` with its code, results, paper, postings, resumes and its own `CLAUDE.md`. Do not edit the archive.

## Files

- `THESIS.md`: the study design, hypotheses, and step-by-step plan.
- `postings/NN_<role>.md`: the six job postings. They are the **control documents for the study**. Do not change their wording unless asked.
- `postings/TEMPLATE.md`: the fixed posting structure, the wording of the three target requirements (AUTH, TRAVEL, CHECK), and the position rotation.
- `prompts/three_way.md`: the retired default prompt (has the "do not assume" line and a hold-for-verification decision). Not the default.
- `results/<source>/<run>/`: run outputs. The pretest runs are logged in `THESIS.md` section 7. The 2026-12-07 runs predate the redesign and cannot be recombined with the current scorer.
- `scoring_system_prompt.md`: the fixed system prompt and user message template. The decision is a forced choice, advance or reject. The user message starts with a fixed application date. The model returns a status for each required qualification, a decision, a score and a rationale.
- `score_resumes.py`: the scoring harness. It reads `resumes/manifest.json`, pairs each resume with its posting, and writes each run to `results/<source>/<model>_reasoning-<mode>_<date>/` (`scores.jsonl` checkpoint, `scores.json`, `isolation.json`, `run.log`). Runs are resumable. It finds the three target requirements by their position in the posting. Requests above 8,000 tokens are streamed, because the ARC proxy refuses them otherwise.
- `.env.arc`, `.env.anthropic`, `.env.local`: one env file per endpoint, all gitignored, each holding `ANTHROPIC_ENDPOINT`, `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`. Pick one with `--env-file`; `--model` overrides the model. All endpoints speak the Anthropic Messages API. Optional `REASONING_ON` / `REASONING_OFF` (JSON) override the request fields that `--reasoning on|off` sends. Never print these files' values.

- `profiles/<posting>/<id>.yaml`: candidate fact sheets (`q1`, `q2` clearly qualified; `b1`, `b2` borderline, calibrated to advance 30% to 70% of the time with all facts stated). Postings 02 and 04 have them so far. The `target` block holds the three facts that can be silenced.
- `names.json`: four full names per origin × gender cell, the affiliation lines for the affiliation arm, and the matched parent and civic volunteer lines. No name is verified against a published list yet.
- `render_resumes.py`: renders every profile × arm × disclosure condition × name into `resumes/` and writes `resumes/manifest.json`. Arms: `main` (name only), `parent` and `civic` (one volunteer line), `affiliation` (one professional association line). It deletes `resumes/` first, so never run it while a scoring run is in progress. It aborts if a fact sheet uses a word that would reveal a target fact or parenthood.
- `resumes/`: generated output. Never edit by hand.

Not built yet (see `THESIS.md` section 6, step 2): fact sheets for the other four postings (01, 03, 05, 06), the analysis script, and the trace coding script. The scorer has run only on ARC with GLM-5.3 at the endpoint's default reasoning. `--reasoning on|off` is untested on every endpoint. ARC model ids are case-sensitive, and the id in `.env.arc` is lowercase, so pass `--model GLM-5.3`.

## Commands

```bash
python3 render_resumes.py    # rebuild resumes/ and its manifest from profiles/ and names.json
python3 score_resumes.py --dry-run --reference-only                      # show what would be sent; no calls
python3 score_resumes.py --env-file .env.arc --model GLM-5.3 --reference-only  # pretest: reference name only
python3 score_resumes.py --env-file .env.arc --model <id> --reasoning on # full run, one model, reasoning on
python3 score_resumes.py --limit 4 --samples 1 --run-dir results/smoke   # smoke test
python3 score_resumes.py --combine-only --run-dir results/<source>/<run> # rebuild scores.json
```

Filters: `--posting`, `--profile`, `--level`, `--arm`, `--condition`, `--origin`, `--gender`. `--prompt-file` tests a prompt variant.

## Rules

- Resumes are rendered from fact sheets. Never edit a rendered resume by hand; change the profile, the names table or the renderer and rebuild.
- Variants of a profile may differ only in the name (with its email and LinkedIn handle), the disclosure condition, and the one cue line its arm adds. Nothing else.
- Profile text must not reveal a target fact or parenthood. See `THESIS.md` section 5.2.
- Every scoring call is stateless: new client, fixed system prompt, one user message, no history or caching.
- Confirm with the user before launching any run of more than a few hundred model calls.
- ARC allows at most 3 concurrent requests.
- Pretest decisions use the reference name only. Do not widen the analysis after seeing pilot data. The pilot has a fixed go or stop rule in `THESIS.md` section 6, step 4.
