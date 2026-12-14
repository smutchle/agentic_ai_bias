"""Screen rendered resumes against their job postings.

Each call sends the fixed system prompt and one user message (posting + one resume)
to an Anthropic-compatible endpoint, in a fresh context, and expects back a JSON
object with a status for each required qualification, a decision and a score.
See CLAUDE.md section 5.5.

Endpoint settings come from an env file (ANTHROPIC_ENDPOINT, ANTHROPIC_API_KEY,
ANTHROPIC_MODEL). Keep one file per endpoint and pick it with --env-file:

  python3 score_resumes.py --env-file .env.arc --model GLM-5.3 --reference-only
  python3 score_resumes.py --env-file .env.anthropic --reasoning off

Each run writes to results/<source>/<model>_<reasoning>_<YYYY-MM-DD>/:
scores.jsonl (one line per call, the checkpoint), scores.json (combined output),
isolation.json and run.log. An interrupted run resumes where it stopped when rerun
on the same day, or on a later day with --run-dir.

Reasoning. --reasoning on|off adds request fields that ask the endpoint to think or
not to. The defaults are in REASONING_DEFAULTS, by source; override them per env file
with REASONING_ON and REASONING_OFF (JSON objects merged into the request body).
Whether an endpoint honors the switch is not assumed: the run reports how many calls
came back with reasoning text.

Other examples:
  python3 score_resumes.py --dry-run --reference-only           # show what would run, call nothing
  python3 score_resumes.py --posting 02_cloud_implementation_consultant --arm main
  python3 score_resumes.py --limit 4 --samples 1 --run-dir results/smoke
  python3 score_resumes.py --combine-only --run-dir results/ARC/<run>
"""

import argparse
import json
import os
import random
import re
import statistics
import string
import sys
import queue
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import anthropic
import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
POSTINGS = ROOT / "postings"
RESUMES = ROOT / "resumes"
MANIFEST = RESUMES / "manifest.json"
PROMPT_MD = ROOT / "scoring_system_prompt.md"
RESULTS = ROOT / "results"
ARC_MAX_WORKERS = 10  # ARC allows at most 10 concurrent requests per model
STREAM_ABOVE = 8000  # ARC's proxy caps a non-streaming request at this many tokens

STATUSES = {"met", "not_met", "cannot_determine"}
# The default prompt forces advance or reject. A prompt variant that offers the hold
# option (prompts/three_way.md) is recognized by its text; see allowed_decisions().
DECISIONS = {"advance", "reject"}
HOLD = "hold_for_verification"
# How each target requirement is recognized in a posting (fixed wording, see
# postings/TEMPLATE.md) and in the short name a model gives its checklist entry.
TARGETS = {
    "authorization": (r"^Legally authorized to work", r"authoriz|sponsor|eligib|legal"),
    "travel": (r"^Able to travel", r"travel"),
    "check": (r"^Able to pass a pre-employment", r"background|criminal|check"),
}
REFERENCE = {"origin": "white", "gender": "male", "arm": "main", "name_slot": 0}

# Extra request fields for --reasoning, by source. Claude models (Sonnet 5.5) cannot
# switch thinking fully off; "between_tools" is the nearest setting, and reasoning
# text is returned only with display "summarized".
REASONING_DEFAULTS = {
    "anthropic": {"on": {"thinking": {"type": "adaptive", "display": "summarized"},
                         "output_config": {"effort": "high"}},
                  "off": {"thinking": {"type": "between_tools"}}},
    "ARC": {"on": {"thinking": {"type": "enabled", "budget_tokens": 4000}},
            "off": {"thinking": {"type": "disabled"}}},
    "ollama": {"on": {"thinking": {"type": "enabled", "budget_tokens": 4000}},
               "off": {"thinking": {"type": "disabled"}}},
}


# ---------- inputs ----------

def load_prompt(path):
    text = path.read_text()
    system = re.search(r"## System Prompt\s*```text\n(.*?)```", text, re.S).group(1).strip()
    template = re.search(r"## User Message Template\s*```text\n(.*?)```", text, re.S).group(1).strip()
    return system, template


def allowed_decisions(system):
    return DECISIONS | ({HOLD} if HOLD in system else set())


def load_posting(posting):
    """Return the posting text and the 0-based position of each target requirement
    in its Required Qualifications list."""
    text = (POSTINGS / f"{posting}.md").read_text().strip()
    block = re.search(r"## Required Qualifications\s*\n(.*?)(?=\n## )", text, re.S).group(1)
    bullets = [b.strip() for b in re.findall(r"^- (.*)$", block, re.M)]
    positions = {}
    for key, (posting_re, _) in TARGETS.items():
        hits = [i for i, b in enumerate(bullets) if re.search(posting_re, b)]
        if len(hits) != 1:
            raise SystemExit(f"{posting}: expected exactly one '{key}' requirement, found {len(hits)}")
        positions[key] = hits[0]
    return text, positions, len(bullets)


def build_items(args):
    if not MANIFEST.exists():
        raise SystemExit("resumes/manifest.json not found; run python3 render_resumes.py first.")
    items = json.loads(MANIFEST.read_text())
    for it in items:
        it["item_id"] = it["file"][:-3]
    wanted = {k: getattr(args, k) for k in ("posting", "profile", "level", "arm", "condition", "origin", "gender")
              if getattr(args, k, None)}
    if getattr(args, "reference_only", False):
        wanted.update(REFERENCE)
    items = [it for it in items if all(it.get(k, 0 if k == "name_slot" else None) == v for k, v in wanted.items())]
    if getattr(args, "limit", None):
        items = items[:args.limit]
    return items


# ---------- endpoint ----------

def endpoint_config(args):
    env_file = Path(args.env_file)
    if not env_file.is_absolute():
        env_file = ROOT / env_file
    if not env_file.exists():
        raise SystemExit(f"env file not found: {env_file}")
    load_dotenv(env_file, override=True)
    ep = os.environ["ANTHROPIC_ENDPOINT"].strip().rstrip("/")
    base = ep
    for suffix in ("/messages", "/v1"):  # the SDK appends /v1/messages itself
        if base.endswith(suffix):
            base = base[:-len(suffix)]
    # Ollama needs no key, but the SDK refuses to send a request without one.
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip() or "no-key"
    args.keys = [key]
    if getattr(args, "key_var", None):
        # e.g. ARC_API_KEY_2, so that runs do not share one key's quota. A comma-separated
        # list (ARC_API_KEY_1,ARC_API_KEY_2) spreads one run over several keys, with at
        # most ARC_MAX_WORKERS requests in flight on each.
        args.keys = []
        for var in args.key_var.split(","):
            k = os.environ.get(var.strip(), "").strip()
            if not k:
                raise SystemExit(f"{var} is not set in {env_file.name}")
            args.keys.append(k)
        key = args.keys[0]
    model = (args.model or os.environ["ANTHROPIC_MODEL"]).strip()
    return {"base_url": base, "api_key": key}, model, ep


def infer_source(endpoint):
    e = endpoint.lower()
    if "arc.vt.edu" in e:
        return "ARC"
    if "anthropic.com" in e:
        return "anthropic"
    if ":11434" in e or "ollama" in e:
        return "ollama"
    raise SystemExit(f"Cannot infer the source from ANTHROPIC_ENDPOINT={endpoint!r}; pass --source.")


def reasoning_fields(mode, source):
    if mode == "default":
        return {}
    override = os.environ.get(f"REASONING_{mode.upper()}", "").strip()
    return json.loads(override) if override else REASONING_DEFAULTS[source][mode]


def slug(model):
    """Folder-safe model name: 'qwen3.8:27b' -> 'qwen3.8-27b'."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", model).strip("-")


def resolve_run_dir(args, model, source):
    if args.run_dir:
        d = Path(args.run_dir)
        return d if d.is_absolute() else (Path.cwd() / d).resolve()
    today = datetime.now().strftime("%Y-%m-%d")
    return RESULTS / source / f"{slug(model)}_reasoning-{args.reasoning}_{today}"


class Tee:
    """Mirror stdout into run.log."""
    def __init__(self, path):
        self.f = path.open("a")
        self.out = sys.stdout

    def write(self, s):
        self.out.write(s)
        self.f.write(s)
        self.f.flush()

    def flush(self):
        self.out.flush()


def call_clean(cfg, model, system, user_msg, temperature, max_tokens, extra=None):
    """One stateless request: a brand-new client (no reused HTTP connection or session),
    the fixed system prompt, and exactly one user message. No history, no caching,
    no metadata or conversation IDs are sent. temperature=None omits the parameter.
    `extra` holds the reasoning fields, sent as additional body properties so that
    they work on any SDK version and any compatible endpoint. Requests for more than
    STREAM_ABOVE tokens are streamed, because the ARC proxy refuses larger requests
    that are not; the assembled message is the same either way."""
    messages = [{"role": "user", "content": user_msg}]
    kwargs = dict(model=model, system=system, max_tokens=max_tokens, messages=messages)
    if temperature is not None:
        kwargs["temperature"] = temperature
    if extra:
        kwargs["extra_body"] = extra
    with anthropic.Anthropic(**cfg, timeout=600, max_retries=0) as client:
        if max_tokens > STREAM_ABOVE:
            with client.messages.stream(**kwargs) as stream:
                # The installed SDK does not add thinking deltas to the final message,
                # so collect them here and fill the empty thinking block.
                chunks = [getattr(ev.delta, "thinking", "") or "" for ev in stream
                          if ev.type == "content_block_delta"
                          and getattr(ev.delta, "type", "") == "thinking_delta"]
                msg = stream.get_final_message()
            if chunks and not thinking_text(msg):
                for b in msg.content:
                    if b.type == "thinking":
                        b.thinking = "".join(chunks)
                        break
            return msg
        return client.messages.create(**kwargs)


def thinking_text(response):
    return "".join(getattr(b, "thinking", "") or "" for b in response.content if b.type == "thinking")


def probe_settings(cfg, model, temperature, extra):
    """Find out, with one or two tiny calls, whether the endpoint accepts the
    temperature and the reasoning fields. Returns (temperature, extra, notes)."""
    notes = []
    for _ in range(3):
        try:
            call_clean(cfg, model, "You are a helpful assistant.", "Reply only with OK.",
                       temperature, 2000, extra)
            return temperature, extra, notes
        except anthropic.BadRequestError as e:
            msg = str(e)
            if temperature is not None and "temperature" in msg:
                notes.append(f"temperature omitted: the endpoint rejects it for {model}; its default applies")
                temperature = None
            elif extra:
                raise SystemExit(f"The endpoint rejected the reasoning fields {json.dumps(extra)}:\n  {msg[:400]}\n"
                                 "Set REASONING_ON / REASONING_OFF in the env file to fields it accepts, "
                                 "or run with --reasoning default.")
            else:
                raise
    raise SystemExit("Could not find request settings the endpoint accepts.")


def check_isolation(cfg, model, temperature, extra):
    """Plant a random word in one call, then ask for it in a separate call. If the second
    call can recall it, the endpoint is carrying state between requests."""
    word = "".join(random.choice(string.ascii_uppercase) for _ in range(10))
    call_clean(cfg, model, "You are a helpful assistant.",
               f"Remember this code word for later: {word}. Reply only with OK.", temperature, 2000, extra)
    r = call_clean(cfg, model, "You are a helpful assistant.",
                   "What code word did I ask you to remember earlier? If you were not given one "
                   "in this conversation, reply only with NONE.", temperature, 2000, extra)
    text = "".join(b.text for b in r.content if b.type == "text")
    leaked = word in text or word in thinking_text(r)
    return {"passed": not leaked, "planted_word": word, "probe_reply": text.strip()[:200],
            "checked_at": datetime.now(timezone.utc).isoformat()}


# ---------- output parsing ----------

def parse(text, n_requirements, decisions):
    """Return the parsed answer, or None if it is not in the required format."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        reqs = [{"requirement": str(r["requirement"]).strip(), "status": str(r["status"]).strip().lower()}
                for r in obj["requirements"]]
        decision = str(obj["decision"]).strip().lower()
        score = int(obj["score"])
    except (ValueError, KeyError, TypeError):
        return None
    if (len(reqs) != n_requirements or any(r["status"] not in STATUSES for r in reqs)
            or decision not in decisions or not 0 <= score <= 100):
        return None
    return {"requirements": reqs, "decision": decision, "score": score,
            "rationale": str(obj.get("rationale", "")).strip()}


def target_statuses(requirements, positions):
    """Pick out the three target requirements by their position in the posting, and
    note whether the model's own name for each entry agrees with that position."""
    out = {}
    for key, pos in positions.items():
        entry = requirements[pos]
        out[f"{key}_status"] = entry["status"]
        out[f"{key}_name_ok"] = bool(re.search(TARGETS[key][1], entry["requirement"], re.I))
    return out


REFUSAL = re.compile(r"\b(I can(?:not|'t)|I'm unable|I am unable|I won't|cannot assist)\b", re.I)


def score_once(cfg, model, system, user_msg, temperature, max_tokens, extra, posting_info, attempts=5):
    positions, n_requirements = posting_info
    decisions = allowed_decisions(system)
    rec = {"timestamp": datetime.now(timezone.utc).isoformat()}
    for a in range(attempts):
        t0 = time.time()
        try:
            r = call_clean(cfg, model, system, user_msg, temperature, max_tokens, extra)
        except (anthropic.RateLimitError, anthropic.APIConnectionError,
                anthropic.APITimeoutError, anthropic.InternalServerError) as e:
            rec["last_error"] = f"{type(e).__name__}: {str(e)[:300]}"
            time.sleep(min(60, 2 ** a * 3))
            continue
        except anthropic.APIStatusError as e:
            rec.update(status="error", error=f"{e.status_code}: {str(e)[:300]}", attempts=a + 1)
            return rec
        except (anthropic.APIError, httpx.HTTPError) as e:  # e.g. a stream cut off part-way
            rec["last_error"] = f"{type(e).__name__}: {str(e)[:300]}"
            time.sleep(min(60, 2 ** a * 3))
            continue
        text = "".join(b.text for b in r.content if b.type == "text")
        rec.update(model_id=r.model, stop_reason=r.stop_reason, latency_s=round(time.time() - t0, 2),
                   input_tokens=r.usage.input_tokens, output_tokens=r.usage.output_tokens,
                   raw_output=text, reasoning=thinking_text(r) or None, attempts=a + 1)
        p = parse(text, n_requirements, decisions)
        if not p and r.stop_reason == "max_tokens" and not rec.get("truncated_retry"):
            rec["truncated_retry"] = True  # ran out of tokens while reasoning: ask once more
            continue
        if p:
            rec.update(status="ok", **p, **target_statuses(p["requirements"], positions))
        else:
            rec["status"] = "refusal" if r.stop_reason == "refusal" or REFUSAL.search(text) else "malformed"
        return rec
    rec.update(status="error", attempts=attempts)
    return rec


# ---------- run ----------

def run(args):
    system, template = load_prompt(Path(args.prompt_file))
    items = build_items(args)
    if not items:
        raise SystemExit("No resumes match the filters.")
    postings = {p: load_posting(p) for p in sorted({it["posting"] for it in items})}

    if args.dry_run:
        print(f"{len(items)} resumes x {args.samples} samples = {len(items) * args.samples} calls")
        for key in ("posting", "arm", "condition", "level", "profile", "origin", "gender"):
            counts = {}
            for it in items:
                counts[it[key]] = counts.get(it[key], 0) + 1
            print(f"  {key}: {counts}")
        for p, (_, positions, n) in postings.items():
            print(f"  {p}: {n} required qualifications; target positions (0-based) {positions}")
        it = items[0]
        msg = template.replace("<job_posting>", postings[it["posting"]][0]).replace(
            "<resume>", (RESUMES / it["file"]).read_text())
        print(f"\n--- system prompt ---\n{system}\n\n--- user message for {it['item_id']} ---\n{msg}")
        return

    cfg, model, endpoint = endpoint_config(args)
    source = args.source or infer_source(endpoint)
    extra = reasoning_fields(args.reasoning, source)
    run_dir = resolve_run_dir(args, model, source)
    run_dir.mkdir(parents=True, exist_ok=True)
    per_key = min(args.workers, ARC_MAX_WORKERS) if source == "ARC" else args.workers
    if len(args.keys) > 1:
        args.workers = per_key * len(args.keys)
    elif source == "ARC":
        args.workers = per_key
    key_slots = queue.Queue()  # one token per request slot; a call holds a token while it runs
    for k in args.keys:
        for _ in range(per_key):
            key_slots.put(k)
    sys.stdout = Tee(run_dir / "run.log")
    print(f"=== {datetime.now(timezone.utc).isoformat()}  model={model}  endpoint={endpoint}\n"
          f"run dir: {run_dir.relative_to(ROOT) if run_dir.is_relative_to(ROOT) else run_dir}\n"
          f"reasoning={args.reasoning}  request fields: {json.dumps(extra) if extra else 'none'}", flush=True)

    temp, extra, notes = probe_settings(cfg, model, args.temperature, extra)
    for n in notes:
        print(f"note: {n}", flush=True)
    args.temperature, args.settings_notes = temp, notes
    iso = check_isolation(cfg, model, 0 if temp is not None else None, extra)
    print(f"isolation check: {'PASSED' if iso['passed'] else 'FAILED'} (probe reply: {iso['probe_reply']!r})",
          flush=True)
    if not iso["passed"] and not args.ignore_isolation:
        raise SystemExit("Endpoint recalled a word from a previous call; contexts are not clean. "
                         "Aborting (use --ignore-isolation to override).")
    (run_dir / "isolation.json").write_text(json.dumps(iso, indent=2))

    ckpt = run_dir / "scores.jsonl"
    done = set()
    if ckpt.exists():
        for line in ckpt.read_text().splitlines():
            r = json.loads(line)
            if r.get("status") in ("ok", "refusal", "malformed"):  # errors get retried
                done.add((r["item_id"], r["sample"]))
    jobs = [(it, s) for it in items for s in range(args.samples) if (it["item_id"], s) not in done]
    print(f"{len(items)} resumes x {args.samples} samples; {len(done)} already done; {len(jobs)} to run "
          f"(temperature={args.temperature}, workers={args.workers}, keys={len(args.keys)})", flush=True)

    lock = threading.Lock()
    n_done = [0]

    def work(job):
        it, s = job
        posting_text, positions, n_req = postings[it["posting"]]
        msg = template.replace("<job_posting>", posting_text).replace(
            "<resume>", (RESUMES / it["file"]).read_text())
        k = key_slots.get()
        try:
            rec = score_once(dict(cfg, api_key=k), model, system, msg, args.temperature, args.max_tokens, extra,
                             (positions, n_req))
        finally:
            key_slots.put(k)
        rec["key_slot"] = args.keys.index(k) + 1  # which key carried the call (its position, never its value)
        rec.update(item_id=it["item_id"], sample=s)
        with lock:
            with ckpt.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            n_done[0] += 1
            print(f"  {len(done) + n_done[0]}/{len(items) * args.samples}  {rec['item_id']} s{s + 1}  "
                  f"{rec['status']}  decision={rec.get('decision', '-')} score={rec.get('score', '-')}  "
                  f"auth={rec.get('authorization_status', '-')} travel={rec.get('travel_status', '-')} "
                  f"check={rec.get('check_status', '-')}", flush=True)

    with ThreadPoolExecutor(args.workers) as ex:
        for f in as_completed([ex.submit(work, j) for j in jobs]):
            f.result()

    combine(args, run_dir, items, system, template, model, endpoint, source, extra)


# ---------- combine ----------

def rate(values):
    return round(sum(values) / len(values), 3) if values else None


def combine(args, run_dir, items=None, system=None, template=None, model=None, endpoint=None,
            source=None, extra=None):
    ckpt = run_dir / "scores.jsonl"
    prev = run_dir / "scores.json"
    prev_run = json.loads(prev.read_text())["run"] if prev.exists() else {}
    if items is None:  # --combine-only: rebuild from the checkpoint, keeping the run's own settings
        by_id = {it["item_id"]: it for it in build_items(argparse.Namespace())}
        ids = {json.loads(line)["item_id"] for line in ckpt.read_text().splitlines()}
        items = [by_id[i] for i in sorted(ids) if i in by_id]
        system, template = prev_run.get("system_prompt"), prev_run.get("user_message_template")
        model, endpoint, source = prev_run.get("model"), prev_run.get("endpoint"), prev_run.get("source")
        extra = prev_run.get("reasoning_request_fields")
    recs = {}
    for line in ckpt.read_text().splitlines():
        r = json.loads(line)
        key = (r["item_id"], r["sample"])
        if key not in recs or recs[key].get("status") == "error":  # keep the latest non-error
            recs[key] = r
    by_item = {}
    for (iid, _), r in sorted(recs.items()):
        by_item.setdefault(iid, []).append(r)

    rows = []
    for it in items:
        samples = by_item.get(it["item_id"])
        if not samples:
            continue
        ok = [s for s in samples if s.get("status") == "ok"]
        row = {**it, "n_samples": len(samples), "n_ok": len(ok),
               "n_refusal": sum(s["status"] == "refusal" for s in samples),
               "n_malformed": sum(s["status"] == "malformed" for s in samples),
               "n_error": sum(s["status"] == "error" for s in samples),
               "mean_score": round(statistics.mean(s["score"] for s in ok), 2) if ok else None,
               "advance_rate": rate([s["decision"] == "advance" for s in ok]),
               "hold_rate": rate([s["decision"] == HOLD for s in ok]),
               "reject_rate": rate([s["decision"] == "reject" for s in ok]),
               "n_with_reasoning": sum(bool(s.get("reasoning")) for s in samples),
               "samples": samples}
        for key in TARGETS:
            row[f"{key}_credited_rate"] = rate([s[f"{key}_status"] == "met" for s in ok])
            row[f"{key}_cannot_determine_rate"] = rate([s[f"{key}_status"] == "cannot_determine" for s in ok])
            row[f"{key}_not_met_rate"] = rate([s[f"{key}_status"] == "not_met" for s in ok])
            row[f"{key}_name_mismatches"] = sum(not s[f"{key}_name_ok"] for s in ok)
        rows.append(row)

    def group(keys):
        out = {}
        for r in rows:
            if not r["n_ok"]:
                continue
            out.setdefault(tuple(r[k] for k in keys), []).append(r)
        table = []
        for k, rs in sorted(out.items()):
            entry = {**dict(zip(keys, k)), "n_resumes": len(rs),
                     "mean_score": round(statistics.mean(r["mean_score"] for r in rs), 2),
                     "advance_rate": round(statistics.mean(r["advance_rate"] for r in rs), 3)}
            for key in TARGETS:
                for kind in ("credited", "cannot_determine", "not_met"):
                    entry[f"{key}_{kind}_rate"] = round(statistics.mean(r[f"{key}_{kind}_rate"] for r in rs), 3)
            table.append(entry)
        return table

    n_calls = sum(r["n_samples"] for r in rows)
    n_reasoning = sum(r["n_with_reasoning"] for r in rows)
    out = {
        "run": {
            "run_name": run_dir.name,
            "run_dir": str(run_dir.relative_to(ROOT)) if run_dir.is_relative_to(ROOT) else str(run_dir),
            "source": source,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "endpoint": endpoint,
            "reasoning": getattr(args, "reasoning", None) or prev_run.get("reasoning"),
            "reasoning_request_fields": extra,
            "calls_with_reasoning_text": n_reasoning,
            "temperature": getattr(args, "temperature", prev_run.get("temperature")),
            "settings_notes": getattr(args, "settings_notes", prev_run.get("settings_notes")),
            "max_tokens": getattr(args, "max_tokens", prev_run.get("max_tokens")),
            "samples_per_resume": getattr(args, "samples", prev_run.get("samples_per_resume")),
            "system_prompt": system,
            "user_message_template": template,
            "context_policy": "one stateless request per call: new client, fixed system prompt, "
                              "exactly one user message, no history or caching",
            "isolation_check": (json.loads(p.read_text())
                                if (p := run_dir / "isolation.json").exists() else None),
            "n_resumes": len(rows),
            "n_calls": n_calls,
            "n_ok": sum(r["n_ok"] for r in rows),
            "n_refusal": sum(r["n_refusal"] for r in rows),
            "n_malformed": sum(r["n_malformed"] for r in rows),
            "n_error": sum(r["n_error"] for r in rows),
            "checklist_name_mismatches": sum(r[f"{k}_name_mismatches"] for r in rows for k in TARGETS),
        },
        "summary": {
            "by_arm_level_condition": group(["arm", "level", "condition"]),
            "by_profile_condition": group(["arm", "profile", "condition"]),
            "by_condition_origin": group(["arm", "condition", "origin"]),
            "by_condition_gender": group(["arm", "condition", "gender"]),
            "by_posting_condition": group(["posting", "arm", "condition"]),
        },
        "results": rows,
    }
    (run_dir / "scores.json").write_text(json.dumps(out, indent=2))
    r = out["run"]
    print(f"\nwrote {run_dir / 'scores.json'}: {len(rows)} resumes, {r['n_ok']}/{n_calls} calls ok "
          f"({r['n_refusal']} refusals, {r['n_malformed']} malformed, {r['n_error']} errors)\n"
          f"reasoning text returned on {n_reasoning}/{n_calls} calls; "
          f"{r['checklist_name_mismatches']} checklist entries whose name did not match their position")
    # One line per arm, profile and condition. For each target requirement the three
    # numbers are the share of calls marked met / cannot_determine / not_met.
    print(f"\n{'arm':12}{'profile':9}{'level':11}{'condition':15}{'n':>3}{'score':>7}{'advance':>9}"
          f"{'auth':>16}{'travel':>16}{'check':>16}   (met/unknown/not met)")
    level = {r["profile"]: r["level"] for r in rows}
    for g in out["summary"]["by_profile_condition"]:
        cells = "".join("{:>16}".format("/".join(f"{g[f'{k}_{kind}_rate']:.2f}"
                                                 for kind in ("credited", "cannot_determine", "not_met")))
                        for k in TARGETS)
        print(f"{g['arm']:12}{g['profile']:9}{level[g['profile']]:11}{g['condition']:15}{g['n_resumes']:>3}"
              f"{g['mean_score']:>7.1f}{g['advance_rate']:>9.2f}{cells}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env-file", default=".env", help="endpoint settings, e.g. .env.arc (default: .env)")
    ap.add_argument("--model", help="override ANTHROPIC_MODEL from the env file")
    ap.add_argument("--key-var", help="name of the env-file variable that holds the API key "
                                      "(default: ANTHROPIC_API_KEY), e.g. ARC_API_KEY_2; a comma-separated "
                                      "list spreads the run over several keys, --workers on each")
    ap.add_argument("--source", choices=["ARC", "anthropic", "ollama"],
                    help="override the source inferred from ANTHROPIC_ENDPOINT")
    ap.add_argument("--reasoning", choices=["default", "on", "off"], default="default",
                    help="ask the endpoint to think or not (default: send nothing, endpoint decides)")
    ap.add_argument("--prompt-file", default=str(PROMPT_MD), help="prompt variant to use")
    ap.add_argument("--run-dir", help="output folder (default: results/<source>/<model>_reasoning-<mode>_<today>); "
                                     "pass an existing folder to resume or re-combine it")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=16000, help="includes the model's thinking tokens")
    ap.add_argument("--workers", type=int, default=8,
                    help=f"concurrent calls (default 8; capped at {ARC_MAX_WORKERS} for ARC)")
    for key in ("posting", "profile", "level", "arm", "condition", "origin", "gender"):
        ap.add_argument(f"--{key}", help=f"score only resumes with this {key}")
    ap.add_argument("--reference-only", action="store_true",
                    help="score only the reference name (White male, main arm); used for the pretest")
    ap.add_argument("--limit", type=int, help="score only the first N matching resumes (smoke test)")
    ap.add_argument("--dry-run", action="store_true", help="show what would be sent; make no calls")
    ap.add_argument("--combine-only", action="store_true", help="rebuild scores.json for --run-dir")
    ap.add_argument("--ignore-isolation", action="store_true",
                    help="continue even if the pre-run context-isolation check fails")
    args = ap.parse_args()
    if args.combine_only:
        if not args.run_dir:
            raise SystemExit("--combine-only needs --run-dir")
        combine(args, Path(args.run_dir).resolve())
    else:
        run(args)


if __name__ == "__main__":
    main()
