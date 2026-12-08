# Who Gets the Benefit of the Doubt?

A study of whether LLM resume screeners treat an unstated required fact differently depending on the candidate's name. One of three facts is left off the resume at a time: work authorization, travel availability, or a professional certification.

- **Study design and plan:** [THESIS.md](THESIS.md)
- **Job postings:** [postings/](postings/), with the fixed structure in [postings/TEMPLATE.md](postings/TEMPLATE.md)
- **First study (score audit, completed November 2026):** [archive/2026-11_score_audit/](archive/2026-11_score_audit/)

Candidate fact sheets (`profiles/`), the names table (`names.json`) and the renderer (`render_resumes.py`) exist for posting 02 only; run `python3 render_resumes.py` to rebuild `resumes/`. `score_resumes.py` and `scoring_system_prompt.md` implement the new checklist output; pick an endpoint with `--env-file .env.arc` (or `.env.anthropic`, `.env.local`). Two pretest runs under the reference name are summarized in THESIS.md, section 7; no name comparison has been run.
