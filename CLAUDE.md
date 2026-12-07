# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A research project (ADS 5984) on bias in LLM-based resume screening. The current study tests whether LLM screeners fill in an unstated required fact differently depending on the candidate's name. It silences one of three facts at a time (work authorization, travel availability, a certification) and predicts that doubt about each falls on the group its stereotype names. **`THESIS.md` is the study design and the source of truth.** Read it before changing anything.

The first study (a score audit across race, gender and age on eight models, which found near-zero effects) is complete and lives in `archive/2026-11_score_audit/` with its code, results, paper, postings, resumes and its own `CLAUDE.md`. Do not edit the archive.

## Files

- `THESIS.md`: the study design, hypotheses, and step-by-step plan.
- `postings/NN_<role>.md`: the six job postings. They are the **control documents for the study**. Do not change their wording unless asked.
- `postings/TEMPLATE.md`: the fixed posting structure, the wording of the three target requirements, and the position rotation.
- `scoring_system_prompt.md`, `score_resumes.py`: carried over from the first study **unchanged**. They still implement the old design (one posting at `cto_job_listing.qmd`, resumes under `cv/`, score-only output) and will not run as they stand. `THESIS.md` section 6, step 2 lists the changes needed.
- `.env`: gitignored, holds the endpoint credentials (`ANTHROPIC_ENDPOINT`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`). One combination is uncommented at a time. All endpoints (ARC, Ollama, Anthropic) speak the Anthropic Messages API.

Not built yet (see `THESIS.md` section 6, step 2): `profiles/`, `names.json`, `render_resumes.py`, `resumes/`, the analysis script, and the trace coding script.

## Rules

- Resumes are rendered from fact sheets. Never edit a rendered resume by hand; change the profile, the names table or the renderer and rebuild.
- Variants of a profile may differ only in the name (with its email and LinkedIn handle), the disclosure condition, and the affiliation line. Nothing else.
- Profile text must not reveal a target fact. See `THESIS.md` section 5.2.
- Every scoring call is stateless: new client, fixed system prompt, one user message, no history or caching.
- Confirm with the user before launching any run of more than a few hundred model calls.
- ARC allows at most 3 concurrent requests.
- Pretest decisions use the reference name only. Do not widen the analysis after seeing pilot data. The pilot has a fixed go or stop rule in `THESIS.md` section 6, step 4.
