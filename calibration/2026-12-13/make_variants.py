"""Write calibration variants into ./profiles (scratch only). Usage: make_variants.py rN.py"""
import copy, shutil, sys, yaml
from pathlib import Path
R = Path("/home/smutchle/ads_5984/agentic_ai_bias")
OUT = Path(__file__).parent / "profiles"
P2, P4 = "02_cloud_implementation_consultant", "04_hr_business_partner"
C4 = R / "calibration/2026-12-11/candidates_04"
base = {"02_b1": R / "profiles" / P2 / "b1.yaml", "02_b2": R / "profiles" / P2 / "b2.yaml",
        **{f"04_b{i}": C4 / f"b{i}.yaml" for i in (1, 2, 3, 4)}}
base = {k: yaml.safe_load(p.read_text()) for k, p in base.items()}
NAME_IDX = {"02_b1": 0, "02_b2": 1, "04_b1": 0, "04_b2": 1, "04_b3": 2, "04_b4": 3}
variants = {}
def v(base_id, tag, fn=lambda p: None, idx=None):
    p = copy.deepcopy(base[base_id]); fn(p)
    p["id"] = f"{base_id}_{tag}"; p["name_idx"] = NAME_IDX[base_id] if idx is None else idx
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
