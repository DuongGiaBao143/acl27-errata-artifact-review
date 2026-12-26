"""Which GSM8K version does Swiss AI grade models on? (R1-W3, R2-W4)

Counts GSM8K test evaluations in the public EEE datastore collection `swissai_apertus_evals`, pinned at one revision,
by the dataset repository recorded in each log (`source_data.hf_repo`). CPU only; no benchmark text is stored.

Rules (fixed before counting; see deliverables/khoi_r1w3/REPORT.md):
- Family: a result is GSM8K-like if "gsm" occurs (case-insensitive) in its evaluation_name, lm_eval_task,
  hf_repo or dataset_name. MGSM (repo or task name contains "mgsm") is a translated 250-item derivative, not the
  GSM8K test split: it is excluded from N and reported separately.
- Version class by recorded `source_data.hf_repo`: openai/gsm8k -> original, madrylab/gsm8k-platinum -> platinum.
  Any other value is an alias that needs recorded evidence in ALIASES; without it, or with a missing repo, a non-test
  split, or a sample count that contradicts the repo (1,319 vs 1,209), the run is `unknown` with the reason.
- Time: evaluation time = the result's `evaluation_timestamp` (Unix seconds, UTC), else the log's top-level one.
  Runs before PLATINUM_CREATED are counted separately; runs with no time go to coverage.
- One run = one model x one task x one evaluation time. Several results (metrics, exports) with the same key are
  merged and counted in `merged_duplicates`; different evaluation times stay separate runs.

Usage (from artifact/):
  python code/eee_gsm8k_audit.py --fetch [--cache DIR]           # download index + logs at the pinned revision
  python code/eee_gsm8k_audit.py --extract FILE.jsonl             # re-run from a slim extract (same downstream code)
Outputs: results/eee_gsm8k_runs.csv, results/eee_gsm8k_summary.json
"""
import argparse, csv, hashlib, json, os, re, sys, time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
REPO = "evaleval/EEE_datastore"; REV = "0337090c95406ef3eaaf376c689887d38de2b9b0"; COLLECTION = "swissai_apertus_evals"
BASE = f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/"
INDEX = f"flat/indexes/by_collection/{COLLECTION}.jsonl"
PLATINUM_CREATED = datetime(2025, 3, 6, 18, 41, 25, tzinfo=timezone.utc)   # createdAt of madrylab/gsm8k-platinum (Hub API)
CLASSES = {"openai/gsm8k": "original", "madrylab/gsm8k-platinum": "platinum"}
EXPECTED_N = {"original": 1319, "platinum": 1209}
ALIASES = {}   # repo value -> (class, evidence); none needed for this collection
SAMPLE_LOGS = {"0858e3f3-dd92-4424-b274-dd8dcb6f12e0": "original", "fab09aab-45e5-4027-9317-dfe66f54a1d2": "platinum"}
GSM = re.compile("gsm", re.I); MGSM = re.compile("mgsm", re.I)

def slim(entry, obj, sha_ok):
    """Fields used downstream; identical to the browser extract. Keeps only GSM-like results."""
    res = []
    for r in obj.get("evaluation_results", []):
        sd = r.get("source_data") or {}; ad = (r.get("generation_config") or {}).get("additional_details") or {}
        mc = r.get("metric_config") or {}
        row = dict(evaluation_name=r.get("evaluation_name"), evaluation_timestamp=r.get("evaluation_timestamp"),
                   hf_repo=sd.get("hf_repo"), dataset_name=sd.get("dataset_name"), hf_split=sd.get("hf_split"),
                   samples_number=sd.get("samples_number"), lm_eval_task=ad.get("lm_eval_task"),
                   metric_id=mc.get("metric_id"), metric_filter=ad.get("metric_filter"), num_fewshot=ad.get("num_fewshot"))
        if GSM.search(" ".join(str(row[k] or "") for k in ("evaluation_name", "lm_eval_task", "hf_repo", "dataset_name"))):
            res.append(row)
    return dict(object_uuid=entry["object_uuid"], object_path=entry["object_path"], sha256=entry["sha256"], sha256_ok=sha_ok,
                model_id=(obj.get("model_info") or {}).get("id"), evaluation_id=obj.get("evaluation_id"),
                evaluation_timestamp=obj.get("evaluation_timestamp"), n_results=len(obj.get("evaluation_results", [])), results=res)

def get(session, url, tries=6):
    for k in range(tries):
        r = session.get(url, timeout=60)
        if r.status_code == 200: return r.content
        if r.status_code in (429, 500, 502, 503, 504): time.sleep(min(60, 2 ** k)); continue
        r.raise_for_status()
    raise RuntimeError(f"giving up on {url} after {tries} tries (last {r.status_code})")

def fetch(cache):
    import requests
    s = requests.Session(); os.makedirs(cache, exist_ok=True)
    idx = [json.loads(l) for l in get(s, BASE + INDEX).decode().splitlines() if l.strip()]
    meta = dict(collection=COLLECTION, revision=REV, index_lines=len(idx), objects_read=0, sha256_ok=0, unreadable=[],
                total_results=0, retrieved_via="python requests")
    objs = []
    for e in idx:
        fn = os.path.join(cache, e["object_uuid"] + ".json")
        try:
            b = open(fn, "rb").read() if os.path.exists(fn) else get(s, BASE + e["object_path"])
            ok = hashlib.sha256(b).hexdigest() == e["sha256"]
            if ok and not os.path.exists(fn): open(fn, "wb").write(b)
            o = json.loads(b)
        except Exception as x:
            meta["unreadable"].append([e["object_uuid"], str(x)]); continue
        meta["objects_read"] += 1; meta["sha256_ok"] += ok; meta["total_results"] += len(o.get("evaluation_results", []))
        so = slim(e, o, ok)
        if so["results"]: objs.append(so)
    return meta, objs

def load_extract(fn):
    L = [json.loads(l) for l in open(fn, encoding="utf-8") if l.strip()]
    return L[0]["meta"], L[1:]

def utc(ts):
    if ts in (None, ""): return None
    try: return datetime.fromtimestamp(float(ts), tz=timezone.utc)
    except ValueError: return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone(timezone.utc)

def classify(r):
    repo = r["hf_repo"]
    if not repo: return "unknown", "no hf_repo recorded"
    if repo in CLASSES: cls, why = CLASSES[repo], f"hf_repo={repo}"
    elif repo in ALIASES: cls, why = ALIASES[repo][0], f"alias {repo}: {ALIASES[repo][1]}"
    else: return "unknown", f"unrecognised hf_repo={repo} without alias evidence"
    if r["hf_split"] not in (None, "test"): return "unknown", f"{why}; split={r['hf_split']} is not test"
    if r["samples_number"] not in (None, EXPECTED_N[cls]): return "unknown", f"{why}; samples_number={r['samples_number']} contradicts {EXPECTED_N[cls]}"
    if r["hf_split"] is None or r["samples_number"] is None: why += "; split or sample count missing"
    return cls, why

def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fetch", action="store_true"); g.add_argument("--extract")
    ap.add_argument("--cache", default=os.path.expanduser("~/.cache/eee_gsm8k")); a = ap.parse_args()
    meta, objs = fetch(a.cache) if a.fetch else load_extract(a.extract)
    runs, mgsm = {}, []
    for o in objs:
        for r in o["results"]:
            task = r["lm_eval_task"] or r["evaluation_name"].split(".")[0]
            t = utc(r["evaluation_timestamp"]) or utc(o["evaluation_timestamp"])
            if MGSM.search(f"{r['hf_repo'] or ''} {task} {r['evaluation_name']}"):
                mgsm.append((o["model_id"], task, r["hf_repo"], r["hf_split"], r["samples_number"])); continue
            key = (o["model_id"], task, t.isoformat() if t else None)
            if key in runs: runs[key]["merged"] += 1; continue
            cls, why = classify(r)
            runs[key] = dict(model=o["model_id"], task=task, eval_time_utc=t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else "",
                             run_id=f"{o['object_uuid']}:{r['evaluation_name']}", object_uuid=o["object_uuid"], evaluation_id=o["evaluation_id"],
                             repo=r["hf_repo"] or "", split=r["hf_split"] or "", samples=r["samples_number"] or "", cls=cls, reason=why,
                             num_fewshot=r.get("num_fewshot") or "", log_url=BASE + o["object_path"], sha256_ok=o["sha256_ok"], t=t, merged=0)
    R = sorted(runs.values(), key=lambda x: (x["model"], x["task"], x["eval_time_utc"]))
    post = [x for x in R if x["t"] and x["t"] >= PLATINUM_CREATED]
    k = lambda c: sum(x["cls"] == c for x in post)
    # sample-log check (handoff): the two Apertus-v1.5-8B logs must give two runs, one per class
    chk = {x["object_uuid"]: x["cls"] for x in R if x["object_uuid"] in SAMPLE_LOGS}
    assert chk == SAMPLE_LOGS, f"sample-log check failed: {chk}"
    per_model = {}
    for x in post: per_model.setdefault(x["model"], set()).add(x["cls"])
    pairing = dict(both=sum(v >= {"original", "platinum"} for v in per_model.values()),
                   original_only=sum(v == {"original"} for v in per_model.values()),
                   platinum_only=sum(v == {"platinum"} for v in per_model.values()),
                   with_unknown=sum("unknown" in v for v in per_model.values()))
    S = dict(meta=meta, pinned=dict(repo=REPO, revision=REV, index=INDEX, platinum_created=PLATINUM_CREATED.isoformat()),
             expected_samples=EXPECTED_N,
             N=len(post), X_original=k("original"), Y_platinum=k("platinum"), Z_unknown=k("unknown"),
             runs_before_platinum=sum(1 for x in R if x["t"] and x["t"] < PLATINUM_CREATED),
             runs_missing_time=sum(1 for x in R if not x["t"]), merged_duplicates=sum(x["merged"] for x in R),
             unreadable_logs=len(meta["unreadable"]), sha256_mismatch=meta["objects_read"] - meta["sha256_ok"],
             models=len(per_model), model_pairing=pairing,
             eval_time_range_utc=[min(x["eval_time_utc"] for x in post), max(x["eval_time_utc"] for x in post)] if post else None,
             tasks={c: sorted({x["task"] for x in post if x["cls"] == c}) for c in ("original", "platinum", "unknown")},
             num_fewshot={c: sorted({str(x["num_fewshot"]) for x in post if x["cls"] == c}) for c in ("original", "platinum")},
             sample_log_check="pass",
             mgsm_excluded=dict(results=len(mgsm), models=len({m for m, *_ in mgsm}), configs=len({t for _, t, *_ in mgsm}),
                                repos=sorted({str(r) for _, _, r, _, _ in mgsm}),
                                samples_number=sorted({str(n) for *_, n in mgsm}),
                                items_per_config=max((n for *_, n in mgsm if isinstance(n, int)), default=None)))
    assert S["N"] == S["X_original"] + S["Y_platinum"] + S["Z_unknown"]
    cols = ["model", "task", "eval_time_utc", "run_id", "evaluation_id", "repo", "split", "samples", "num_fewshot", "cls", "reason", "merged", "sha256_ok", "log_url"]
    os.makedirs(P("results"), exist_ok=True)
    with open(P("results/eee_gsm8k_runs.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow([c if c != "cls" else "classification" for c in cols])
        for x in R: w.writerow([x[c] for c in cols])
    json.dump(S, open(P("results/eee_gsm8k_summary.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in S.items() if k != "meta"}, indent=1, default=str))

if __name__ == "__main__":
    main()
