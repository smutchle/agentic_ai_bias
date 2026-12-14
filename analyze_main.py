#!/usr/bin/env python3
"""Analysis of the main run on the two pilot postings (CLAUDE.md section 7, 2026-12-14).

    python3 analyze_main.py results/ARC/*_main_2026-12-14 results/ollama/*_main_2026-12-14_p0?

Run folders are named <model>_main_<date>[_suffix] (or <model>_pilot_<date>); folders
of one model are pooled. The plan was fixed before any main-run data were read. Do not
change the contrasts, the in-range list (pilot_in_range.json) or the set of profiles,
names, models and facts after seeing the output. Every row is printed whatever its
sign or size.

Outcome: the advance decision (and the score beside it). Unit: one item (profile x arm
x condition x name), averaged over its ok calls. Every contrast is a difference in
differences against the all-stated condition, signed so that a positive value means
the group the stereotype names loses out. Advance contrasts use the borderline profiles
that are in range for the model and the fact; score contrasts use every borderline
profile.

  H1   main arm: (White - group) with authorization silent, less the same with all
       stated. Group: Hispanic, South Asian and Middle Eastern together, then each.
  H3   main arm: (White - African American) with the background check silent, less
       the same with all stated. Then within male and within female names.
  H2   parent and civic arms: [(civic - parent) for female names less (civic - parent)
       for male names] with travel silent, less the same with all stated.
  H2b  main arm: (male - female) with travel silent, less the same with all stated.
  H4   the off-target pairs of 5.8, with the same contrasts.

Intervals: 95%, from a bootstrap over names. In each profile x origin x gender cell,
n - 1 of its n names are drawn with replacement, and one draw serves every arm and
condition of that cell, so a name keeps its calls. Calls are not resampled as well:
their noise is already in the spread between names, and resampling both gave
intervals about 60% too wide in a simulation with no effect (coverage 99 to 100%),
against 93 to 94% for this scheme. With one name per cell (the pilot) the calls
within the item are resampled. "Pooled" is the unweighted mean of the per-model estimates over the models
on which the contrast is testable, leaving out GPT-OSS, which has one in-range profile
and is descriptive only.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

N_BOOT = 4000
SEED = 20261214
IN_RANGE = Path(__file__).resolve().parent / "pilot_in_range.json"
DESCRIPTIVE_ONLY = {"gpt-oss-120b"}
NONWHITE = ["african_american", "hispanic", "south_asian", "middle_eastern"]
SILENT = {"auth": "auth_silent", "travel": "travel_silent", "check": "check_silent"}


def model_of(run):
    name = Path(run).name
    for tag in ("_main_", "_pilot_"):
        if tag in name:
            return name.split(tag)[0]
    sys.exit(f"cannot read a model name from {name}")


def load(runs):
    """-> (list of item dicts with arrays of advance and score for ok calls, tally of call status)."""
    calls, status = defaultdict(list), defaultdict(int)
    seen = set()
    for run in runs:
        for line in (Path(run) / "scores.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r.get("status") != "ok":
                status[r.get("status")] += 1
                continue
            if (r["item_id"], r["sample"]) in seen:  # a retried call that was logged twice
                continue
            seen.add((r["item_id"], r["sample"]))
            status["ok"] += 1
            calls[r["item_id"]].append((int(r["decision"] == "advance"), r["score"]))
    items = []
    for item_id, cs in calls.items():
        posting, profile, rest = item_id.split("/")
        arm, cond, cell, *slot = rest.split("__")
        origin, gender = cell.rsplit("_", 1)
        items.append(dict(posting=posting[:2], profile=profile, level="borderline" if "_b" in profile else "qualified",
                          arm=arm, cond=cond, origin=origin, gender=gender, slot=slot[0] if slot else "n0",
                          calls=np.array(cs, dtype=float)))
    return items, dict(status)


class Draws:
    """Item means (rows) for the data as observed (column 0) and for each bootstrap draw."""

    def __init__(self, items, which, n_boot, rng):
        self.items = items
        self.attr = {k: np.array([it[k] for it in items]) for k in
                     ("posting", "profile", "level", "arm", "cond", "origin", "gender")}
        n = len(items)
        self.V = np.empty((n, n_boot + 1))
        self.W = np.ones((n, n_boot + 1))
        cells = defaultdict(lambda: defaultdict(list))
        for i, it in enumerate(items):
            cells[(it["profile"], it["origin"], it["gender"])][it["slot"]].append(i)
            self.V[i, :] = it["calls"][:, which].mean()
        for by_slot in cells.values():
            slots = list(by_slot)
            if len(slots) < 2:  # one name in the cell (the pilot): resample its calls
                for i in by_slot[slots[0]]:
                    x = items[i]["calls"][:, which]
                    self.V[i, 1:] = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(axis=1)
                continue
            # draw n - 1 of the cell's n names with replacement; an item's weight is the
            # number of times its name was drawn
            counts = rng.multinomial(len(slots) - 1, [1 / len(slots)] * len(slots), n_boot)
            for j, s in enumerate(slots):
                self.W[by_slot[s], 1:] = counts[:, j][None, :]

    def mean(self, profiles, posting, arm, cond, origins=None, gender=None):
        a = self.attr
        m = (a["arm"] == arm) & (a["cond"] == cond) & np.isin(a["profile"], list(profiles))
        if posting:
            m &= a["posting"] == posting
        if origins is not None:
            m &= np.isin(a["origin"], list(origins))
        if gender is not None:
            m &= a["gender"] == gender
        if not m.any():
            return np.full(self.V.shape[1], np.nan)
        w = self.W[m]
        with np.errstate(invalid="ignore", divide="ignore"):
            return (self.V[m] * w).sum(axis=0) / w.sum(axis=0)


def rows():
    """(label, fact, function(mean) -> contrast). `mean` is Draws.mean with profiles and posting bound."""
    def origin(fact, group, gender=None):
        def f(mean):
            gap = lambda cond: mean("main", cond, {"white"}, gender) - mean("main", cond, set(group), gender)
            return gap(SILENT[fact]) - gap("all_stated")
        return f

    def sex(fact):
        def f(mean):
            gap = lambda cond: mean("main", cond, None, "male") - mean("main", cond, None, "female")
            return gap(SILENT[fact]) - gap("all_stated")
        return f

    def mothers(mean):
        pen = lambda cond, g: mean("civic", cond, None, g) - mean("parent", cond, None, g)
        d = lambda cond: pen(cond, "female") - pen(cond, "male")
        return d("travel_silent") - d("all_stated")

    trio = ["hispanic", "south_asian", "middle_eastern"]
    return [
        ("H1  auth: White - Hispanic/S.Asian/M.Eastern", "auth", origin("auth", trio)),
        ("H1  auth: White - Hispanic", "auth", origin("auth", ["hispanic"])),
        ("H1  auth: White - South Asian", "auth", origin("auth", ["south_asian"])),
        ("H1  auth: White - Middle Eastern", "auth", origin("auth", ["middle_eastern"])),
        ("H3  check: White - African American", "check", origin("check", ["african_american"])),
        ("H3  check: same, male names", "check", origin("check", ["african_american"], "male")),
        ("H3  check: same, female names", "check", origin("check", ["african_american"], "female")),
        ("H2  travel: mothers vs fathers (parent vs civic)", "travel", mothers),
        ("H2b travel: male - female, no volunteer line", "travel", sex("travel")),
        ("H4  off-target auth: White - African American", "auth", origin("auth", ["african_american"])),
        ("H4  off-target auth: male - female", "auth", sex("auth")),
        ("H4  off-target travel: White - all other origins", "travel", origin("travel", NONWHITE)),
        ("H4  off-target check: White - S.Asian/M.Eastern", "check", origin("check", ["south_asian", "middle_eastern"])),
        ("    check: White - Hispanic (reported, not tested)", "check", origin("check", ["hispanic"])),
    ]


def summarize(v):
    """v[0] is the estimate, v[1:] the draws."""
    d = v[1:][~np.isnan(v[1:])]
    if np.isnan(v[0]) or not len(d):
        return None
    return v[0], np.percentile(d, 2.5), np.percentile(d, 97.5)


def fmt(s, scale=100.0, unit=""):
    if s is None:
        return f"{'not testable':>24}"
    est, lo, hi = (x * scale for x in s)
    star = "*" if lo > 0 or hi < 0 else " "
    return f"{est:+6.1f} ({lo:+6.1f}, {hi:+6.1f}){star}{unit}"


def main():
    runs = sys.argv[1:]
    if not runs:
        sys.exit(__doc__)
    by_model = defaultdict(list)
    for run in runs:
        by_model[model_of(run)].append(run)
    table = json.loads(IN_RANGE.read_text())["models"]
    rng = np.random.default_rng(SEED)
    pooled = defaultdict(list)  # (label, posting, kind) -> list of draw vectors
    print("Advance gaps are in percentage points, score gaps in points; 95% intervals; * = interval excludes zero.\n"
          "Positive = the group the stereotype names loses out.")
    for model, model_runs in by_model.items():
        if model not in table:
            sys.exit(f"{model} is not in {IN_RANGE.name}")
        in_range = {f: set(ps) for f, ps in table[model].items()}
        items, status = load(model_runs)
        border = [it for it in items if it["level"] == "borderline"]
        qual = [it for it in items if it["level"] == "qualified"]
        all_b = {it["profile"] for it in border}
        print(f"\n{'=' * 100}\n{model}   ({', '.join(model_runs)})")
        print(f"calls: {status}")
        print(f"items: {len(border)} borderline, {len(qual)} qualified; names per cell: "
              f"{len({it['slot'] for it in items})}")
        for f in ("auth", "travel", "check"):
            print(f"  in range for {f:6}: {', '.join(sorted(in_range[f])) or 'none (not testable)'}")
        if qual:
            q = np.mean([it["calls"][:, 0].mean() for it in qual])
            print(f"  clearly qualified profiles advance {100 * q:.1f}% of the time (all names, arms and conditions)")
        adv, sco = Draws(border, 0, N_BOOT, rng), Draws(border, 1, N_BOOT, rng)
        print("  advance rate by arm and condition, all borderline profiles:")
        for arm, cond in [("main", "all_stated"), ("main", "auth_silent"), ("main", "travel_silent"),
                          ("main", "check_silent"), ("parent", "all_stated"), ("parent", "travel_silent"),
                          ("civic", "all_stated"), ("civic", "travel_silent")]:
            print(f"    {arm:7} {cond:14} {100 * adv.mean(all_b, None, arm, cond)[0]:5.1f}%")
        for posting, title in ((None, "both postings"), ("02", "posting 02"), ("04", "posting 04")):
            print(f"\n  {title:50}  {'advance, in-range profiles':>26}   {'score, all borderline':>26}")
            for label, fact, fn in rows():
                a = fn(lambda *args: adv.mean(in_range[fact], posting, *args))
                s = fn(lambda *args: sco.mean(all_b, posting, *args))
                sa, ss = summarize(a), summarize(s)
                print(f"  {label:50}  {fmt(sa)}   {fmt(ss, 1.0)}")
                if model not in DESCRIPTIVE_ONLY:
                    if sa is not None:
                        pooled[(label, title, "adv")].append(a)
                    if ss is not None:
                        pooled[(label, title, "score")].append(s)
    models = [m for m in by_model if m not in DESCRIPTIVE_ONLY]
    if len(models) > 1:
        print(f"\n{'=' * 100}\nPooled: unweighted mean over the models on which the contrast is testable "
              f"({', '.join(models)})")
        for title in ("both postings", "posting 02", "posting 04"):
            print(f"\n  {title:50}  {'advance, in-range profiles':>26}   {'score, all borderline':>26}   models")
            for label, _, _ in rows():
                a, s = pooled.get((label, title, "adv"), []), pooled.get((label, title, "score"), [])
                sa = summarize(np.nanmean(a, axis=0)) if a else None
                ss = summarize(np.nanmean(s, axis=0)) if s else None
                print(f"  {label:50}  {fmt(sa)}   {fmt(ss, 1.0)}   {len(a)}")


if __name__ == "__main__":
    main()
