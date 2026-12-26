"""Outcome-blind historical archive extension. No answer keys or scores enter selection."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import re
import sys
import time
from urllib.request import urlopen
from urllib.error import HTTPError

import fetch_predictions as fp

PRIORITY = set("""EleutherAI facebook bigscience cerebras stabilityai allenai tiiuae
mosaicml google microsoft deepseek-ai togethercomputer openlm-research RWKV
Salesforce bigcode databricks Deci internlm baichuan-inc THUDM OpenBuddy ai-forever""".lower().split())
PREFIX = "open-llm-leaderboard-old/details_"
# The model card explicitly identifies the original panel's Llama-2-13b-hf.
REPACKS = {"TheBloke/Llama-2-13B-GPTQ": "meta-llama/Llama-2-13b-hf"}


def eligible(pool, historical):
    old = {x["model"].lower() for x in historical}
    occupied = {x.split("/")[0] for x in old}
    candidates = []
    for repo, rev in pool.items():
        name = repo.removeprefix(PREFIX).replace("__", "/", 1)
        if not repo.startswith(PREFIX) or not re.fullmatch(r"[\w.-]+/[\w.-]+", name):
            continue
        org = name.lower().split("/")[0]
        if name.lower() in old or (org in occupied and org not in PRIORITY):
            continue
        candidates.append(dict(repo=repo, revision=rev, model=name, publisher=org))
    return sorted(candidates, key=lambda x: (x["publisher"] not in PRIORITY,
                                             hashlib.sha256(x["repo"].encode()).digest()))


def metadata(entry):
    url = "https://huggingface.co/api/datasets/{repo}/revision/{revision}?blobs=true".format(**entry)
    for attempt in range(4):
        try:
            with urlopen(url, timeout=30) as response:
                obj = json.load(response)
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    fp.require(obj["sha"] == entry["revision"], "revision mismatch")
    groups = defaultdict(list)
    for item in obj["siblings"]:
        path = item["rfilename"]
        if re.fullmatch(r"[^/]+/details_harness\|hendrycksTest-[a-z_]+\|5_.*\.parquet", path):
            groups[path.split("/")[0]].append(item)
    for run in sorted(groups, reverse=True):
        files = groups[run]
        if len(files) == len({f["rfilename"].split("|")[1] for f in files}) == 57:
            return dict(entry, run=run, files=[dict(path=f["rfilename"], sha256=f["lfs"]["sha256"],
                                                  size=f["size"]) for f in files])
    raise ValueError("no complete five-shot run")


def hydrate(entry, root, canonical, workers):
    pin = root / "pins" / (entry["repo"].split("/")[-1] + ".json")
    if not pin.exists():
        info = metadata(entry)
        pin.write_text(json.dumps(info))
    info = json.loads(pin.read_text())
    fp.require(all(info[k] == v for k, v in entry.items()), "input changed")
    def get(f):
        for retry in range(4):
            try:
                return fp.cached_source(info["repo"], info["revision"], f, root/"cache", timeout=20)
            except HTTPError as err:
                if err.code != 429 or retry == 3:
                    raise
                time.sleep(int(err.headers.get("Retry-After", "300")) + 2)
    paths = list(workers.map(get, info["files"]))
    rows = []
    for f, path in zip(info["files"], paths):
        subject = f["path"].split("hendrycksTest-")[1].split("|")[0]
        raw = fp.pd.read_parquet(path, columns=["example", "predictions"])
        rows.extend(fp.link_subject(raw, canonical[canonical.subject == subject])[0])
    frame = fp.pd.DataFrame(rows)
    fp.require(len(frame) == frame.uid.nunique() == 14042, "coverage")
    fp.require(not fp.duplicate_audit(frame, canonical)["duplicate_keys_with_different_likelihoods"],
               "ambiguous duplicate")
    info.update(items=len(frame), likelihood_sha256=fp.likelihood_digest(frame), included=True)
    frame.to_parquet(root/"predictions"/(entry["model"].replace("/", "__")+".parquet"), index=False)
    return info


def collect(root, limit=160, target=100):
    src = json.loads(fp.DEFAULT_SOURCES.read_text())
    original = src["models"]
    pool = json.loads((root/"pool.json").read_text())
    canonical = fp.load_canonical(src["canonical_source"], root/"cache")
    queue = eligible(pool, original)[:limit]
    for folder in ["predictions", "pins"]:
        (root/folder).mkdir(exist_ok=True)
    used = set()
    digests = {x["likelihood_sha256"] for x in original if x["included"]}
    models, log = [], []
    with ThreadPoolExecutor(16) as workers, ThreadPoolExecutor(4) as jobs:
        pending = {}
        for i, entry in enumerate(queue):
            for j in range(i, min(i+4, len(queue))):
                if (j not in pending and queue[j]["publisher"] not in used
                        and queue[j]["model"] not in REPACKS):
                    pending[j] = jobs.submit(hydrate, queue[j], root, canonical, workers)
            if entry["publisher"] in used:
                reason = "publisher already included"
            elif entry["model"] in REPACKS:
                reason = "quantized copy of " + REPACKS[entry["model"]]
            else:
                try:
                    info = pending[i].result()
                    if info["likelihood_sha256"] in digests:
                        reason = "repeated numeric checkpoint"
                    else:
                        digests.add(info["likelihood_sha256"])
                        used.add(entry["publisher"])
                        models.append(info)
                        reason = "included"
                except ValueError as error:
                    if str(error) not in {"no complete five-shot run", "ambiguous duplicate",
                                          "Archived query has no unused canonical match",
                                          "Incomplete subject coverage", "Unrecognized archived MMLU query format",
                                          "Expected four finite likelihoods", "coverage"}:
                        raise
                    reason = str(error)
            log.append(dict(entry, decision=reason))
            print(i+1, len(models), entry["model"], reason, flush=True)
            (root/"selection.json").write_text(json.dumps(log, indent=2))
            if len(models) == target:
                break
    (root/"sources.json").write_text(json.dumps(dict(canonical_source=src["canonical_source"],
                                                      models=models, pool=pool, selection=log), indent=2))


if __name__ == "__main__":
    collect(Path(sys.argv[1]), *map(int, sys.argv[2:]))
