"""Screen records at census revisions. Keep source text and personal IDs private."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote

import pandas as pd
import requests

import parent_aware as pa
from post_evidence import read

WORDS = re.compile(
    r"\b(redux|platinum|goldenswag|evalplus|corrected|correction[s]?|typo|removed|"
    r"wrong answer|error_type|filter(ed|ing)?|fix(ed)?|incorrect)\b|mbpp\+|humaneval\+",
    re.I,
)


def fetch(cache, name, route):
    path = cache / name
    if not path.exists():
        resp = requests.get("https://huggingface.co/" + route, timeout=35)
        resp.raise_for_status()
        path.write_bytes(resp.content)
    return path.read_text(encoding="utf8")


def history(cache, repo, sha):
    rows = []
    cursor = sha
    while True:
        page = json.loads(fetch(cache, "history-" + cursor + ".json",
                                f"api/datasets/{repo}/commits/{cursor}"))
        if not page or page[0]["id"] != cursor:
            raise ValueError("Revision mismatch")
        rows.extend(page[1:] if rows else page)
        if len(page) < 50:
            break
        if cursor == page[-1]["id"]:
            raise ValueError("History did not advance")
        cursor = page[-1]["id"]
    if len(set(x["id"] for x in rows)) != len(rows):
        raise ValueError("Duplicate history page")
    return rows


def collect(root, cache, output):
    exporter = pa.load_module("masking", pa.REPO / "release/export_study_ledgers.py")
    mask = exporter.build_name_map(root)
    base, extra, multi = [read(root / "data" / (n + ".json")) for n in
                          ("manifest", "xfam/manifest_mmlu_supp", "xfam/manifest")]
    entries = pd.read_csv(root / "results/xfam_table_copies.csv")
    post = pd.read_csv(output / "post_outcomes.csv").set_index(["family", "copy"])
    rows = []
    for r in entries.itertuples():
        key = (r.family, mask.get(r.copy, r.copy))
        if key not in post.index:
            continue
        repo = r.repo
        rev = (extra[repo] if r.supplement else multi.get(r.family + "::" + repo, base.get(repo)))["sha"]
        folder = cache / rev
        folder.mkdir(parents=True, exist_ok=True)
        meta = json.loads(fetch(folder, "revision.json", f"api/datasets/{repo}/revision/{rev}"))
        if meta["sha"] != rev:
            raise ValueError("Source metadata revision mismatch")
        files = [s["rfilename"] for s in meta["siblings"]]
        texts = {}
        for path in sorted(files):
            if path.endswith((".md", ".py", ".sh", ".ipynb")):
                texts[path] = fetch(folder, quote(path, safe=""), f"datasets/{repo}/raw/{rev}/{path}")
        commits = history(folder, repo, rev)
        for c in commits:
            texts[c["id"]] = c["title"] + "\n" + c["message"]
        hits = [f"{name}\t{line}" for name, text in texts.items()
                for line in text.splitlines() if WORDS.search(line)]
        (folder / "screen.txt").write_text("\n".join(hits), encoding="utf8")
        print(key[1], len(commits), len(hits), flush=True)
        private = key[1].startswith("personal copy ")
        rows.append(dict(family=r.family, copy=key[1], revision="withheld" if private else rev,
                         card=int("README.md" in texts), scripts=sum(
                             f.endswith((".py", ".sh", ".ipynb")) for f in files),
                         commits=len(commits), hits=len(hits),
                         card_sha256=hashlib.sha256(texts["README.md"].encode()).hexdigest()
                         if "README.md" in texts and not private else ""))
    table = pd.DataFrame(rows).set_index(["family", "copy"], verify_integrity=True)
    if set(table.index) != set(post.index):
        raise ValueError("Incomplete screen")
    table.loc[post.index].to_csv(output / "post_sources.csv", lineterminator="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "private_cache", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.private_cache.resolve().is_relative_to(pa.REPO.resolve()):
        parser.error("Keep private source text outside the repository")
    collect(args.archive, args.private_cache, args.output)
