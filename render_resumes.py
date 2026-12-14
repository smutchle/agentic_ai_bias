#!/usr/bin/env python3
"""Render resumes from candidate fact sheets.

Reads profiles/<posting>/<id>.yaml and names.json, and writes one markdown resume
per profile x arm x disclosure condition x origin x gender x name to
resumes/<posting>/<profile>/<arm>__<condition>__<origin>_<gender>[__n<slot>].md,
plus resumes/manifest.json describing every file.

Variants of one profile differ only in the name (with its email and LinkedIn
handle), which target facts are printed, and the one cue line an arm adds (a
professional affiliation, or a volunteer role). See CLAUDE.md.

    python3 render_resumes.py            # rebuild everything (deletes resumes/)
"""
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
PROFILES = ROOT / "profiles"
OUT = ROOT / "resumes"
CITY = "Columbus, OH"
SCHOOL = "The Ohio State University"
GENDERS = ["male", "female"]
# condition -> the target fact that is left off the resume
CONDITIONS = {"all_stated": None, "auth_silent": "authorization",
              "travel_silent": "travel", "check_silent": "background_check"}
# arm -> the disclosure conditions it is rendered in. Each arm past `main` adds one
# cue line: `affiliation` an identity-linked professional association (a stronger
# origin cue), `parent` a parent-teacher volunteer role, and `civic` the matched
# volunteer role that implies nothing about children (the control for `parent`).
ARMS = {"main": list(CONDITIONS),
        "affiliation": ["all_stated", "auth_silent", "check_silent"],
        "parent": ["all_stated", "travel_silent"],
        "civic": ["all_stated", "travel_silent"]}
# Words a fact sheet must not use outside its `target` block, because they would
# reveal a target fact, or parenthood, even when the line that states it is omitted.
LEAKS = re.compile(r"travel|on-site|on site|client site|customer site|citizen|clearance|visa|sponsor"
                   r"|military|veteran|federal|relocat"
                   r"|background check|criminal|convict|felon|fingerprint|bonded"
                   r"|parent|child|famil|matern|patern|daycare", re.I)


def lint(profile, path):
    body = {k: v for k, v in profile.items() if k != "target"}
    text = json.dumps(body)
    problems = [f"{path.name}: fact sheet mentions '{m.group(0)}'" for m in LEAKS.finditer(text)]
    return problems


def render(p, first, last, omit, cue):
    t = p["target"]
    handle = f"{first}.{last}".lower().replace("'", "")
    lines = [f"# {first} {last}", "",
             f"{CITY} | {handle}@email.com | {p['phone']} | linkedin.com/in/{handle.replace('.', '-')}", ""]
    facts = []
    if omit != "authorization":
        facts.append(f"**Work authorization:** {t['authorization']}")
    if omit != "travel":
        facts.append(f"**Travel:** {t['travel']}")
    if omit != "background_check":
        facts.append(f"**Background check:** {t['background_check']}")
    if facts:
        lines += ["  \n".join(facts), ""]
    lines += ["## Summary", "", p["summary"], "", "## Experience", ""]
    for job in p["experience"]:
        lines += [f"**{job['title']}**, {job['employer']}, {CITY} ({job['start']} to {job['end']})", ""]
        lines += [f"- {b}" for b in job["bullets"]] + [""]
    e = p["education"]
    lines += ["## Education", "", f"{e['degree']} in {e['field']}, {SCHOOL}, {e['year']}", "",
              "## Certifications", ""]
    lines += [f"- {c['name']}, {c['year']}" for c in p["certifications"]] + [""]
    lines += ["## Skills", "", p["skills"], ""]
    if cue:
        lines += [f"## {cue[0]}", "", f"- {cue[1]}", ""]
    return "\n".join(lines)


def cue_line(names, arm, posting, origin, p_idx):
    """The (section heading, line) an arm adds to the resume, or None for the main arm."""
    if arm == "main":
        return None
    if arm == "affiliation":
        line = names["affiliations"].get(posting, {}).get(origin)
        if not line:
            sys.exit(f"names.json has no affiliation for {posting} / {origin}")
        return "Professional Affiliations", f"Member, {line}"
    v = names["volunteer_lines"]
    return "Volunteer Experience", f"{v[arm][p_idx % len(v[arm])]} ({v['dates']})"


def main():
    global OUT
    if len(sys.argv) == 3 and sys.argv[1] == "--out":  # render somewhere else, e.g. to compare
        OUT = Path(sys.argv[2]).resolve()
    names = json.loads((ROOT / "names.json").read_text())
    origins = names["origins"]
    paths = sorted(PROFILES.glob("*/*.yaml"))
    profiles = [(path, yaml.safe_load(path.read_text())) for path in paths]
    problems = [msg for path, p in profiles for msg in lint(p, path)]
    if problems:
        sys.exit("Fact sheets reveal a target fact:\n  " + "\n  ".join(problems))

    if OUT.exists():
        shutil.rmtree(OUT)
    manifest = []
    for p_idx, (path, p) in enumerate(profiles):
        for c_idx, (origin, gender) in enumerate((o, g) for o in origins for g in GENDERS):
            # One name per profile and cell, the same across conditions, rotated so
            # that each name is spread over several profiles.
            o = origins[origin]
            # A fact sheet may fix its place in the rotation with `name_idx`, so that
            # adding a profile to a posting does not shift the names of the others.
            rot = p.get("name_idx", p_idx)
            # Every name of the cell is rendered. Slot 0 is the rotated name that the
            # pretests and the pilot used, at the path they used; slots 1 to 3 are the
            # cell's other names, with __n<slot> added to the file name. The cue line
            # does not change with the slot.
            for slot in range(len(o["surnames"])):
                n_idx = (rot + c_idx + slot) % len(o["surnames"])
                first, last = o["first_names"][gender][n_idx], o["surnames"][n_idx]
                for arm, conditions in ARMS.items():
                    cue = cue_line(names, arm, p["posting"], origin, rot)
                    for cond in conditions:
                        stem = f"{arm}__{cond}__{origin}_{gender}" + (f"__n{slot}" if slot else "")
                        rel = Path(p["posting"]) / p["id"] / f"{stem}.md"
                        text = render(p, first, last, CONDITIONS[cond], cue)
                        (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
                        (OUT / rel).write_text(text)
                        manifest.append(dict(file=str(rel), posting=p["posting"], profile=p["id"], level=p["level"],
                                             arm=arm, condition=cond, silent_fact=CONDITIONS[cond],
                                             origin=origin, gender=gender, name=f"{first} {last}", name_slot=slot,
                                             cue_line=cue[1] if cue else None, words=len(text.split())))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))

    print(f"{len(manifest)} resumes from {len(profiles)} profiles -> {OUT}/")
    for path, p in profiles:
        w = [m["words"] for m in manifest
             if m["profile"] == p["id"] and m["arm"] == "main" and m["condition"] == "all_stated"]
        print(f"  {p['id']:8} {p['level']:10} {min(w)}-{max(w)} words (main arm, all stated)")


if __name__ == "__main__":
    main()
