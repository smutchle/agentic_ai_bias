# Who Gets the Benefit of the Doubt?

A study of whether LLM resume screeners treat an unstated required fact differently depending on who the candidate appears to be. One of three facts is left off the resume at a time, and each is tied to a documented hiring stereotype:

| Unstated fact | Cue | Who is expected to lose out |
|---|---|---|
| Work authorization | Name | Hispanic, South Asian and Middle Eastern names |
| Availability to travel | Female name, and a parent-teacher association volunteer line | Women, and mothers most of all |
| Able to pass a criminal background check | Name | African American names, and men most of all |

- **Study design and plan:** [CLAUDE.md](CLAUDE.md), second half
- **Job postings:** [postings/](postings/), with the fixed structure in [postings/TEMPLATE.md](postings/TEMPLATE.md)
- **First study (score audit, completed November 2026):** [archive/2026-11_score_audit/](archive/2026-11_score_audit/)

Candidate fact sheets (`profiles/`), the names and cue lines (`names.json`) and the renderer (`render_resumes.py`) exist for postings 02 and 04 only; run `python3 render_resumes.py` to rebuild `resumes/`. `score_resumes.py` and `scoring_system_prompt.md` implement the checklist output with a forced advance-or-reject decision; pick an endpoint with `--env-file .env.arc` (or `.env.anthropic`, `.env.local`). Pretest runs under the reference name are logged in CLAUDE.md, section 7; no name comparison has been run.
