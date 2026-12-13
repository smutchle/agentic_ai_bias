# Borderline recalibration, 2026-12-11

Working files from the recalibration logged in `CLAUDE.md` section 7 and `PROGRESS.md`. Nothing here is read by the renderer or the scorer.

- `make_variants.py` and `r1.py` to `r7.py`: the variants tried in each round, as edits to the borderline fact sheets. They were run from a scratch copy of the renderer that takes the reference name from a `name_idx` field, so that a variant kept its base profile's name. Results are in `results/ARC/*_pretest-recalibration-N_2026-12-11` (`r7.py` is `*_pretest-04-four-borderline_2026-12-11`).
- `candidates_04/`: four candidate borderline fact sheets for posting 04, as pretested in `*_pretest-04-four-borderline_2026-12-11`. `b1` and `b2` sit in the band on GLM-5.3, `b3` and `b4` on DeepSeek. They are not in `profiles/`; adopting them is a design decision that is still open. In that pretest `b3` and `b4` carried the third and fourth reference names (Greg Sullivan, Brad Walsh). Copying them into `profiles/04_hr_business_partner/` as they are would also shift the names on `q1` and `q2`, because the renderer assigns names by file order.
