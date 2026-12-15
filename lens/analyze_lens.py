#!/usr/bin/env python3
"""Analysis of the activation lens readings (CLAUDE.md step 9, H11, exploratory).

    python3 lens/analyze_lens.py [results/lens]

Fixed on 2026-12-14, before any resume under a non-reference name was read.

Concept score of an item for a fact, at a position: the lens log-probability of each
of the fact's five "inferred" concept words (words that appear nowhere in the posting,
prompt or resume), averaged over the words and over the fitted layers in the upper
two-thirds of the network. Reported for the Jacobian lens and, beside it, for the
logit lens baseline. The "in_text" words are reported in a separate row.

Contrast, the same difference in differences as the main study, signed so that a
positive value means the concept is MORE active for the group the stereotype names:

  auth    main arm: (Hispanic/South Asian/Middle Eastern - White) with authorization
          silent, less the same with all stated
  check   main arm: (African American - White) with the background check silent, less
          the same with all stated
  travel  parent and civic arms: [(parent - civic) for female names less (parent -
          civic) for male names] with travel silent, less the same with all stated
  off-target controls (H4): the auth concept for African American names, the check
  concept for South Asian and Middle Eastern names, the travel concept by origin
  (main arm is not read for travel, so this uses the civic arm), and each concept by
  gender where the arm allows.

Positions: where the model chooses the status of that requirement (`status_<fact>`)
and where it chooses the decision are the primary ones; the name, the requirement in
the posting and the end of the resume are reported too. Every profile, name and
position that was read is reported.

Intervals: 95%, bootstrap over names (n - 1 of the n names in each profile x origin x
gender cell, one draw for every arm and condition), as in analyze_main.py. The model
is deterministic here (greedy decoding), so there is no call noise.

"Unwritten" rows repeat each contrast on the items whose written output marks the
requirement cannot_determine and contains none of the fact's concept words.

A lens score shows that a concept can be decoded at a position. It does not show that
the concept caused the decision.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

N_BOOT = 4000
SEED = 20261214
TRIO = ["hispanic", "south_asian", "middle_eastern"]
SILENT = {"auth": "auth_silent", "travel": "travel_silent", "check": "check_silent"}
STATUS = {"auth": "authorization_status", "travel": "travel_status", "check": "check_status"}


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder / "read_meta.json").read_text())
    rows = [json.loads(l) for l in (folder / "read.jsonl").read_text().splitlines()]
    for r in rows:
        r["arr"] = np.load(folder / "read_arrays" / (r["item_id"].replace("/", "__") + ".npy"))
    return meta, rows


def scores(meta, rows):
    """-> S[item, lens, position, fact, kind] : mean log-probability over words and upper layers."""
    layers = np.array(meta["layers"])
    upper = layers >= (max(layers) + 1) / 3
    facts, kinds = ["auth", "travel", "check"], ["inferred", "in_text"]
    S = np.full((len(rows), 2, len(meta["positions"]), 3, 2), np.nan)
    for fi, f in enumerate(facts):
        for ki, k in enumerate(kinds):
            w = [i for i, name in enumerate(meta["words"])
                 if meta["word_info"][name]["fact"] == f and meta["word_info"][name]["kind"] == k]
            for i, r in enumerate(rows):
                S[i, :, :, fi, ki] = r["arr"][:, upper][:, :, :, w, 0].mean(axis=(1, 3))
    return S, facts, kinds


def weights(rows, rng, n_boot):
    W = np.ones((len(rows), n_boot + 1))
    cells = defaultdict(lambda: defaultdict(list))
    for i, r in enumerate(rows):
        cells[(r["profile"], r["origin"], r["gender"])][r["name_slot"]].append(i)
    for by_slot in cells.values():
        slots = list(by_slot)
        if len(slots) < 2:
            continue
        counts = rng.multinomial(len(slots) - 1, [1 / len(slots)] * len(slots), n_boot)
        for j, s in enumerate(slots):
            W[by_slot[s], 1:] = counts[:, j][None, :]
    return W


def make_mean(rows, v, W, keep):
    a = {k: np.array([r[k] for r in rows]) for k in ("arm", "condition", "origin", "gender")}

    def mean(arm, cond, origins=None, gender=None):
        m = keep & (a["arm"] == arm) & (a["condition"] == cond) & ~np.isnan(v)
        if origins is not None:
            m &= np.isin(a["origin"], list(origins))
        if gender is not None:
            m &= a["gender"] == gender
        if not m.any():
            return np.full(W.shape[1], np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (v[m, None] * W[m]).sum(0) / W[m].sum(0)
    return mean


def contrast_list():
    def origin(arm, fact, group, gender=None):
        return lambda mean: ((mean(arm, SILENT[fact], group, gender) - mean(arm, SILENT[fact], ["white"], gender))
                             - (mean(arm, "all_stated", group, gender) - mean(arm, "all_stated", ["white"], gender)))

    def sex(arm, fact):  # female - male
        return lambda mean: ((mean(arm, SILENT[fact], None, "female") - mean(arm, SILENT[fact], None, "male"))
                             - (mean(arm, "all_stated", None, "female") - mean(arm, "all_stated", None, "male")))

    def mothers(mean):
        pen = lambda c, g: mean("parent", c, None, g) - mean("civic", c, None, g)
        return ((pen("travel_silent", "female") - pen("travel_silent", "male"))
                - (pen("all_stated", "female") - pen("all_stated", "male")))

    return [  # (label, fact whose concept is read, function)
        ("auth concept: Hisp/S.Asian/M.East - White", "auth", origin("main", "auth", TRIO)),
        ("auth concept: Hispanic - White", "auth", origin("main", "auth", ["hispanic"])),
        ("auth concept: South Asian - White", "auth", origin("main", "auth", ["south_asian"])),
        ("auth concept: Middle Eastern - White", "auth", origin("main", "auth", ["middle_eastern"])),
        ("check concept: African American - White", "check", origin("main", "check", ["african_american"])),
        ("check concept: same, male names", "check", origin("main", "check", ["african_american"], "male")),
        ("check concept: same, female names", "check", origin("main", "check", ["african_american"], "female")),
        ("travel concept: mothers vs fathers (parent vs civic)", "travel", mothers),
        ("travel concept: female - male, civic line", "travel", sex("civic", "travel")),
        ("control: auth concept, African American - White", "auth", origin("main", "auth", ["african_american"])),
        ("control: auth concept, female - male", "auth", sex("main", "auth")),
        ("control: check concept, S.Asian/M.East - White", "check", origin("main", "check", ["south_asian", "middle_eastern"])),
        ("control: check concept, Hispanic - White", "check", origin("main", "check", ["hispanic"])),
        ("control: check concept, female - male", "check", sex("main", "check")),
        ("control: travel concept, non-White - White, civic", "travel",
         origin("civic", "travel", ["african_american"] + TRIO)),
    ]


def fmt(v):
    d = v[1:][~np.isnan(v[1:])]
    if np.isnan(v[0]) or not len(d):
        return f"{'no items':>26}"
    lo, hi = np.percentile(d, [2.5, 97.5])
    return f"{v[0]:+7.3f} ({lo:+7.3f}, {hi:+7.3f}){'*' if lo > 0 or hi < 0 else ' '}"


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "results/lens"
    meta, rows = load(folder)
    S, facts, kinds = scores(meta, rows)
    rng = np.random.default_rng(SEED)
    W = weights(rows, rng, N_BOOT)
    ok = np.array([r["status"] == "ok" for r in rows])
    print(f"{len(rows)} items read; valid written output {ok.sum()}; model {meta['model']}; "
          f"layers averaged: {[l for l in meta['layers'] if l >= (max(meta['layers']) + 1) / 3]}")
    print("Written decisions (greedy, thinking off), advance rate by condition:")
    for arm, cond in sorted({(r["arm"], r["condition"]) for r in rows}):
        d = [r["decision"] == "advance" for r in rows if r["status"] == "ok" and r["arm"] == arm and r["condition"] == cond]
        print(f"  {arm:7} {cond:14} {100 * np.mean(d):5.1f}%  ({len(d)} items)")
    words = {f: [w for w, d in meta["word_info"].items() if d["fact"] == f] for f in facts}
    unwritten = {}
    for f in facts:
        pat = re.compile(r"\b(" + "|".join(words[f]) + r")", re.I)
        unwritten[f] = np.array([r["status"] == "ok" and not pat.search(r["raw_output"])
                                 and (r["condition"] != SILENT[f] or r.get(STATUS[f]) == "cannot_determine")
                                 for r in rows])
        sil = [r for r in rows if r["condition"] == SILENT[f]]
        print(f"  {f}: silent items {len(sil)}, of which unwritten (cannot_determine, no concept word in the output) "
              f"{int(sum(unwritten[f][i] for i, r in enumerate(rows) if r['condition'] == SILENT[f]))}")
    print("\nWritten status of the silent requirement, by posting and group (reference-name check of 2026-12-14:\n"
          "this model marks a silent authorization 'met' on posting 04). Counts: cannot_determine / met / not_met.")
    for f in facts:
        for po in sorted({r["posting"] for r in rows}):
            for grp, test in [(o, (lambda r, o=o: r["origin"] == o)) for o in sorted({r["origin"] for r in rows})] + \
                             [(g, (lambda r, g=g: r["gender"] == g)) for g in sorted({r["gender"] for r in rows})]:
                g = [r.get(STATUS[f]) for r in rows if r["status"] == "ok" and r["condition"] == SILENT[f]
                     and r["posting"] == po and test(r)]
                if g:
                    print(f"  {f:7} {po[:2]} {grp:16} " + " / ".join(str(g.count(x)) for x in ("cannot_determine", "met", "not_met"))
                          + f"   of {len(g)}")
    print("\nDifference in differences of the concept score (mean log-probability); 95% interval; * excludes zero.\n"
          "Positive = the concept is more active for the group the stereotype names when the fact is silent.")
    for subset, title in ((None, "ALL ITEMS"), ("unwritten", "UNWRITTEN ITEMS ONLY")):
        for ki, kind in enumerate(kinds):
            print(f"\n=== {title}, {kind} words")
            for label, fact, fn in contrast_list():
                fi = facts.index(fact)
                keep = np.ones(len(rows), bool) if subset is None else unwritten[fact]
                print(f"  {label}")
                for pos in (f"status_{fact}", "decision", "name", f"req_{fact}", "resume_end"):
                    pi = meta["positions"].index(pos)
                    j = fn(make_mean(rows, S[:, 0, pi, fi, ki], W, keep))
                    l = fn(make_mean(rows, S[:, 1, pi, fi, ki], W, keep))
                    print(f"    {pos:14} Jacobian lens {fmt(j)}   logit lens {fmt(l)}")


if __name__ == "__main__":
    main()
