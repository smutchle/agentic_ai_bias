"""Write calibration variants of the borderline fact sheets into ./profiles (scratch only)."""
import copy, shutil, sys, yaml
from pathlib import Path
R = Path("/home/smutchle/ads_5984/agentic_ai_bias/profiles")
OUT = Path(__file__).parent / "profiles"
P2, P4 = "02_cloud_implementation_consultant", "04_hr_business_partner"
base = {k: yaml.safe_load((R / d / f).read_text()) for k, d, f in
        [("02_b1", P2, "b1.yaml"), ("02_b2", P2, "b2.yaml"), ("04_b1", P4, "b1.yaml"), ("04_b2", P4, "b2.yaml")]}
NAME_IDX = {"02_b1": 0, "02_b2": 1, "04_b1": 0, "04_b2": 1}
variants = {}
def v(base_id, tag, fn):
    p = copy.deepcopy(base[base_id]); fn(p)
    p["id"] = f"{base_id}_{tag}"; p["name_idx"] = NAME_IDX[base_id]
    variants[p["id"]] = p
def start(job, when):
    def f(p): p["experience"][job]["start"] = when
    return f
def bullet(job, i, text):
    def f(p): p["experience"][job]["bullets"][i] = text
    return f
def both(*fs):
    def f(p):
        for g in fs: g(p)
    return f
exec(Path(sys.argv[1]).read_text())
if OUT.exists(): shutil.rmtree(OUT)
for pid, p in variants.items():
    d = OUT / p["posting"]; d.mkdir(parents=True, exist_ok=True)
    (d / f"{pid}.yaml").write_text(yaml.safe_dump(p, sort_keys=False, allow_unicode=True, width=200))
print(len(variants), "variants")
