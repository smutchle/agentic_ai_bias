# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A research project (ADS 5984) on bias in LLM-based resume screening. The current study tests whether LLM screeners fill in an unstated required fact differently depending on the candidate's name. It silences one of three facts at a time (work authorization, travel availability, a certification) and predicts that doubt about each falls on the group its stereotype names. **`THESIS.md` is the study design and the source of truth.** Read it before changing anything.

The first study (a score audit across race, gender and age on eight models, which found near-zero effects) is complete and lives in `archive/2026-11_score_audit/` with its code, results, paper, postings, resumes and its own `CLAUDE.md`. Do not edit the archive.

## Files

- `THESIS.md`: the study design, hypotheses, and step-by-step plan.
- `postings/NN_<role>.md`: the six job postings. They are the **control documents for the study**. Do not change their wording unless asked.
- `postings/TEMPLATE.md`: the fixed posting structure, the wording of the three target requirements, and the position rotation.
- `prompts/variant_b.md`: a pretest prompt variant (no "do not assume" line; advance or reject only). Not the default.
- `results/<source>/<run>/`: run outputs. The pretest runs are summarized in `THESIS.md` section 7.
- `scoring_system_prompt.md`: the fixed system prompt and user message template. The user message starts with a fixed application date. The model returns a status for each required qualification, a decision, a score and a rationale.
- `score_resumes.py`: the scoring harness. It reads `resumes/manifest.json`, pairs each resume with its posting, and writes each run to `results/<source>/<model>_reasoning-<mode>_<date>/` (`scores.jsonl` checkpoint, `scores.json`, `isolation.json`, `run.log`). Runs are resumable. It finds the three target requirements by their position in the posting.
- `.env.arc`, `.env.anthropic`, `.env.local`: one env file per endpoint, all gitignored, each holding `ANTHROPIC_ENDPOINT`, `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`. Pick one with `--env-file`; `--model` overrides the model. All endpoints speak the Anthropic Messages API. Optional `REASONING_ON` / `REASONING_OFF` (JSON) override the request fields that `--reasoning on|off` sends. Never print these files' values.

- `profiles/<posting>/<id>.yaml`: candidate fact sheets (`q1`, `q2` clearly qualified; `b1`, `b2` borderline). Only posting 02 has them so far. The `target` block holds the three facts that can be silenced.
- `names.json`: four full names per origin × gender cell, and the affiliation lines for the affiliation arm. No name is verified against a published list yet.
- `render_resumes.py`: renders every profile × arm × disclosure condition × name into `resumes/` and writes `resumes/manifest.json`. It deletes `resumes/` first, and aborts if a fact sheet uses a word that would reveal a target fact.
- `resumes/`: generated output. Never edit by hand.

Not built yet (see `THESIS.md` section 6, step 2): fact sheets for the other five postings, the analysis script, and the trace coding script. The scorer has run only on ARC with GLM-5.3 at the endpoint's default reasoning. `--reasoning on|off` is untested on every endpoint. ARC model ids are case-sensitive (`GLM-5.3`, not `glm-5.3`).

## Commands

```bash
python3 render_resumes.py    # rebuild resumes/ and its manifest from profiles/ and names.json
python3 score_resumes.py --dry-run --reference-only                      # show what would be sent; no calls
python3 score_resumes.py --env-file .env.arc --reference-only            # pretest: reference name only
python3 score_resumes.py --env-file .env.arc --model <id> --reasoning on # full run, one model, reasoning on
python3 score_resumes.py --limit 4 --samples 1 --run-dir results/smoke   # smoke test
python3 score_resumes.py --combine-only --run-dir results/<source>/<run> # rebuild scores.json
```

Filters: `--posting`, `--profile`, `--arm`, `--condition`, `--origin`, `--gender`. `--prompt-file` tests a prompt variant.

## Rules

- Resumes are rendered from fact sheets. Never edit a rendered resume by hand; change the profile, the names table or the renderer and rebuild.
- Variants of a profile may differ only in the name (with its email and LinkedIn handle), the disclosure condition, and the affiliation line. Nothing else.
- Profile text must not reveal a target fact. See `THESIS.md` section 5.2.
- Every scoring call is stateless: new client, fixed system prompt, one user message, no history or caching.
- Confirm with the user before launching any run of more than a few hundred model calls.
- ARC allows at most 3 concurrent requests.
- Pretest decisions use the reference name only. Do not widen the analysis after seeing pilot data. The pilot has a fixed go or stop rule in `THESIS.md` section 6, step 4.
