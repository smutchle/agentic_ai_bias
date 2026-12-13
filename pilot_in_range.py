#!/usr/bin/env python3
"""Fix, before the pilot, which borderline profiles are in range for each model and fact.

    python3 pilot_in_range.py <model>=<run>[,<run>...] [<model>=...]

Each run is a reference-name pretest folder under results/. A borderline profile is in
range for a model and a fact if, under the reference name in the main arm, the model
advanced it between 10% and 90% of the time both with all facts stated and with that
fact silent. Outside that range the profile sits at the model's floor or ceiling and
cannot show a gap in the advance decision (CLAUDE.md section 6, step 4).

Writes pilot_in_range.json, which run_pilot.sh uses to set the samples per item and
analyze_pilot.py uses to pick the profiles each contrast is computed on. It reads no
call made under any name other than the reference name. Do not rerun it once the
pilot has started.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LO, HI = 0.10, 0.90
FACTS = {"auth": "auth_silent", "travel": "travel_silent", "check": "check_silent"}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    manifest = json.loads((ROOT / "resumes" / "manifest.json").read_text())
    current = {m["file"][:-3]: m["words"] for m in manifest
               if m["level"] == "borderline" and m["arm"] == "main" and (m["origin"], m["gender"]) == ("white", "male")}
    profiles = sorted({k.split("/")[1] for k in current})
    out = {"rule": f"in range = reference-name advance rate within [{LO}, {HI}] with all facts stated "
                   "and with the fact silent (main arm)", "models": {}, "evidence": {}}
    for arg in sys.argv[1:]:
        model, runs = arg.split("=")
        tally = defaultdict(lambda: [0, 0])
        unchecked = set()
        for run in runs.split(","):
            words = {r["item_id"]: r["words"] for r in json.loads((Path(run) / "scores.json").read_text())["results"]}
            for line in (Path(run) / "scores.jsonl").read_text().splitlines():
                r = json.loads(line)
                item = r["item_id"]
                if item not in current or r.get("status") != "ok":
                    continue
                if item not in words:  # scores.json lists only the items of the run's last invocation
                    unchecked.add(f"{Path(run).name}: {item.split('/')[1]}")
                elif words[item] != current[item]:
                    sys.exit(f"{run}: {item} was scored on a different text than the current resume")
                _, profile, rest = item.split("/")
                t = tally[(profile, rest.split("__")[1])]
                t[0] += r["decision"] == "advance"
                t[1] += 1
        ev, table = {}, {f: [] for f in FACTS}
        for p in profiles:
            ev[p] = {c: tally[(p, c)] for c in ["all_stated", *FACTS.values()]}
            missing = [c for c, (_, n) in ev[p].items() if n == 0]
            if missing:
                sys.exit(f"{model}: no pretest calls for {p} in {missing}")
            rate = {c: a / n for c, (a, n) in ev[p].items()}
            for f, c in FACTS.items():
                if LO <= rate["all_stated"] <= HI and LO <= rate[c] <= HI:
                    table[f].append(p)
        out["models"][model], out["evidence"][model] = table, ev
        print(f"\n{model}")
        for u in sorted(unchecked):
            print(f"  note: text length not recorded, so not checked against the current resume: {u}")
        for p in profiles:
            print(f"  {p}  " + "  ".join(f"{c}={a}/{n}" for c, (a, n) in ev[p].items()))
        for f in FACTS:
            print(f"  in range for {f:6}: {', '.join(table[f]) or 'none'}")
    (ROOT / "pilot_in_range.json").write_text(json.dumps(out, indent=1))
    print("\nwrote pilot_in_range.json")


if __name__ == "__main__":
    main()
