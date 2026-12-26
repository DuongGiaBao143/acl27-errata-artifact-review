#!/usr/bin/env python
"""Hydrate canonical MMLU items and all item-level patch records (errata-patch/2 and errata-patch/3)
locally from pinned public Hugging Face and GitHub sources, without redistributing benchmark text.

Usage:
  # Fetch pinned public releases and build canonical.parquet + all 9,618 patch records into ./workspace:
  python reproduce/hydrate_records.py --work-dir .

  # Fast MMLU-only hydration (builds data/items/canonical.parquet + results/errata_records.jsonl):
  python reproduce/hydrate_records.py --work-dir . --family mmlu

  # Offline build from an already-downloaded raw snapshot directory:
  python reproduce/hydrate_records.py --raw-dir /path/to/raw --work-dir .
"""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc
from rapidfuzz import fuzz, process

HERE = Path(__file__).resolve().parent
CODE = next(p for p in (HERE.parent / "code", HERE.parents[1] / "artifact" / "code") if (p / "lineage.py").is_file())
sys.path.insert(0, str(CODE))
import lineage as LN  # noqa: E402

PINS_PATH = HERE / "upstream_pins.json"
TODAY = "2026-11-19"
VERD = {"corrected": "upheld", "original": "rejected", "neither": "no correct option", "unresolved": "unresolved"}
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")

CORR = {
    "mmlu": dict(name="MMLU-Redux 2.0 (+ Platinum mmlu_math)", url="https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0", release="2024-08-17", mode="fork (annotation layer)"),
    "gsm8k": dict(name="GSM8K-Platinum", url="https://huggingface.co/datasets/madrylab/gsm8k-platinum", release="2025-03-06", mode="fork"),
    "humaneval": dict(name="HumanEval+ (EvalPlus)", url="https://github.com/evalplus/humanevalplus_release", release="2023-05-02", mode="fork"),
    "mbpp": dict(name="MBPP+ (EvalPlus) v0.2.0", url="https://github.com/evalplus/mbppplus_release", release="2023-11-24", mode="fork, revised in place"),
    "hellaswag": dict(name="GoldenSwag", url="https://huggingface.co/datasets/PleIAs/GoldenSwag", release="2025-04-10", mode="fork"),
    "truthfulqa": dict(name="TruthfulQA 2025 update", url="https://github.com/sylinrl/TruthfulQA", release="2025-01-15", mode="in place", fixed_revision=None),
    "bbh": dict(name="Platinum (bbh_object_counting)", url="https://huggingface.co/datasets/madrylab/platinum-bench", release="2025-02-05", mode="fork"),
}
SRC = {
    "mmlu": "cais/mmlu",
    "gsm8k": "openai/gsm8k",
    "humaneval": "openai/openai_humaneval",
    "mbpp": "google-research-datasets/mbpp",
    "hellaswag": "Rowan/hellaswag",
    "truthfulqa": "sylinrl/TruthfulQA data/v1",
    "bbh": "lukaemon/bbh",
}


def norm_mmlu(s) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).lower()).strip()


def mmlu_key(q, ch) -> str:
    return norm_mmlu(q) + " || " + " | ".join(norm_mmlu(c) for c in ch)


def norm_xfam(s) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("\u2019", "'")).strip().lower()


def md5_parts(*parts) -> str:
    return hashlib.md5("||".join(norm_xfam(p) for p in parts).encode("utf-8")).hexdigest()


def parse_letters(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = str(x).strip()
    if re.fullmatch(r"[0-3](\.0)?", s):
        return {int(float(s))}
    if re.fullmatch(r"[A-Da-d]", s):
        return {"abcd".index(s.lower())}
    out = set()
    for t in re.split(r"\s*(?:,|and|&|/|or)\s*", s):
        t = t.strip().strip(".")
        if re.fullmatch(r"[0-3](\.0)?", t):
            out.add(int(float(t)))
        elif re.fullmatch(r"[A-Da-d]", t):
            out.add("abcd".index(t.lower()))
        else:
            return None
    return out or None


def read_arrow_dir(folder: Path) -> pd.DataFrame:
    rows = []
    for f in sorted(folder.glob("*/data-*.arrow")):
        subj = f.parent.name
        with pa.memory_map(str(f), "r") as src:
            try:
                tbl = ipc.open_stream(src).read_all()
            except pa.ArrowInvalid:
                src.seek(0)
                tbl = ipc.open_file(src).read_all()
        df = tbl.to_pandas()
        df["subject"] = subj
        df["redux_idx"] = np.arange(len(df))
        rows.append(df)
    if not rows:
        for f in sorted(folder.glob("*/*.parquet")):
            subj = f.parent.name
            df = pd.read_parquet(f)
            df["subject"] = subj
            df["redux_idx"] = np.arange(len(df))
            rows.append(df)
    return pd.concat(rows, ignore_index=True)


def download_pinned(raw_dir: Path, family: str, include_payloads: bool = False) -> None:
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    want = {"mmlu"} if family == "mmlu" else {
        "mmlu", "gsm8k", "humaneval", "mbpp", "hellaswag", "truthfulqa", "bbh"
    }
    hf_entries = [
        e for e in pins["huggingface_datasets"]
        if (e["family"] in want or (family == "all" and e["repo"] == "madrylab/platinum-bench"))
        and (include_payloads or not e.get("metadata_only_for_records"))
    ]
    if hf_entries:
        try:
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise SystemExit("Install huggingface_hub (`pip install huggingface_hub`) to download pinned datasets.") from exc
        for e in hf_entries:
            dest = raw_dir / e["subdir"]
            dest.mkdir(parents=True, exist_ok=True)
            snapshot_download(
                e["repo"],
                repo_type="dataset",
                revision=e["sha"],
                allow_patterns=e["allow_patterns"],
                local_dir=str(dest),
            )
    for g in pins["github_files"]:
        if g["family"] not in want:
            continue
        dest = raw_dir / g["dest"]
        if not dest.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(g["url"], headers={"User-Agent": "errata-lint-hydrator"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
            if hashlib.sha256(payload).hexdigest() != g["sha256"]:
                raise ValueError(f"Unexpected download digest for {dest.name}")
            dest.write_bytes(payload)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != g["sha256"]:
            raise ValueError(f"Unexpected cached digest for {dest.name}")


def build_mmlu(raw_dir: Path, work_dir: Path, votes_path: Path | None):
    mmlu_files = sorted((raw_dir / "cais__mmlu" / "all").glob("test-*.parquet"))
    can = pd.read_parquet(mmlu_files[0])
    can["idx"] = can.groupby("subject").cumcount()
    can["uid"] = can["subject"] + "/" + can["idx"].astype(str)
    can["key"] = [mmlu_key(q, c) for q, c in zip(can.question, can.choices)]
    can["choices"] = can["choices"].map(list)

    items_dir = work_dir / "data" / "items"
    items_dir.mkdir(parents=True, exist_ok=True)
    can[["uid", "subject", "idx", "question", "choices", "answer", "key"]].to_parquet(
        items_dir / "canonical.parquet", index=False
    )

    keymap: dict[str, list[str]] = {}
    for u, k in zip(can.uid, can.key):
        keymap.setdefault(k, []).append(u)

    def match_first(r):
        c = [u for u in keymap.get(r.key, []) if u.startswith(r.subject + "/")]
        return c[0] if c else None

    rx = read_arrow_dir(raw_dir / "edinburgh-dawg__mmlu-redux-2.0")
    rx["key"] = [mmlu_key(q, c) for q, c in zip(rx.question, rx.choices)]
    used: set[str] = set()

    def match_unique(r):
        c = [u for u in keymap.get(r.key, []) if u.startswith(r.subject + "/")]
        for u in c:
            if u not in used:
                used.add(u)
                return u
        return c[0] if c else None

    rx["uid"] = rx.apply(match_unique, axis=1)
    qmap: dict[tuple[str, str], list[str]] = {}
    for u, q, s in zip(can.uid, can.question, can.subject):
        qmap.setdefault((s, norm_mmlu(q)), []).append(u)
    for i in rx[rx.uid.isna()].index:
        c = qmap.get((rx.at[i, "subject"], norm_mmlu(rx.at[i, "question"])), [])
        if len(c) == 1:
            rx.at[i, "uid"] = c[0]
    for i in rx[rx.uid.isna()].index:
        c = can[can.subject == rx.at[i, "subject"]]
        m = process.extractOne(rx.at[i, "key"], c.key.tolist(), scorer=fuzz.ratio)
        chm = [j for j, ch in enumerate(c.choices) if [norm_mmlu(x) for x in ch] == [norm_mmlu(x) for x in rx.at[i, "choices"]]]
        if m and m[1] >= 85:
            rx.at[i, "uid"] = c.iloc[m[2]].uid
        elif len(chm) == 1:
            rx.at[i, "uid"] = c.iloc[chm[0]].uid

    rx["corr_set"] = rx.correct_answer.map(parse_letters)

    def fix_row(r):
        if r.error_type == "ok":
            return "none", None
        if r.error_type == "wrong_groundtruth":
            cs = r.corr_set
            if cs and len(cs) == 1 and list(cs)[0] != r.answer:
                return "relabel", list(cs)[0]
            if cs and len(cs) > 1:
                return "multi", None
            return "drop", None
        return "drop", None

    fx = rx.apply(fix_row, axis=1, result_type="expand")
    rx["fix_action"], rx["fixed_answer"] = fx[0], fx[1]
    rx["source_set"] = "redux2"

    r1 = read_arrow_dir(raw_dir / "edinburgh-dawg__mmlu-redux")
    r1["key"] = [mmlu_key(q, c) for q, c in zip(r1.question, r1.choices)]
    r1["uid"] = r1.apply(match_first, axis=1)
    r1_vs_r2 = (
        r1.dropna(subset=["uid"]).drop_duplicates("uid")
        .merge(rx.dropna(subset=["uid"]).drop_duplicates("uid")[["uid", "error_type"]], on="uid", suffixes=("_r1", "_r2"))
    )

    pl_files = sorted((raw_dir / "madrylab__platinum-bench" / "mmlu_math").glob("*.parquet"))
    pl = pd.read_parquet(pl_files[0])
    pl["key"] = [mmlu_key(q, c) for q, c in zip(pl.question, pl.choices)]
    pl["uid"] = [
        next((u for u in keymap.get(k, [])), None)
        for k in pl["key"]
    ]
    pr = pl[pl.cleaning_status == "rejected"]

    keep_cols = ["uid", "subject", "error_type", "fix_action", "fixed_answer", "source_set"]
    er = rx[rx.error_type != "ok"][keep_cols].copy()
    can_idx = can.set_index("uid")
    extra = []
    seen_uids = set(er.uid)
    for u in pr.uid:
        if u is not None and u not in seen_uids:
            c = can_idx.loc[u]
            extra.append(dict(uid=u, subject=c.subject, error_type="platinum_rejected",
                              fix_action="drop", fixed_answer=None, source_set="platinum"))
    if extra:
        er = pd.concat([er, pd.DataFrame(extra)], ignore_index=True)

    results_dir = work_dir / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    adj = None
    if votes_path and votes_path.is_file():
        adj = pd.read_csv(votes_path, keep_default_na=False).set_index("uid")
        shutil.copyfile(votes_path, results_dir / "adjudication.csv")

    v2_records = []
    with (results_dir / "errata_records.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in er.itertuples():
            c = can_idx.loc[r.uid]
            key_val = None if pd.isna(r.fixed_answer) else int(r.fixed_answer)
            rec = dict(
                schema="errata-patch/2",
                source_id=r.uid,
                source="cais/mmlu test",
                content_hash=LN.norm_key(c.question, list(c.choices)),
                fix=r.fix_action,
                key=key_val,
                published_key=int(c.answer),
                key_text=None if key_val is None else str(list(c.choices)[key_val]),
                error_type=r.error_type,
                provenance=dict(correction_set=r.source_set, annotator="human (correction set authors)"),
            )
            if adj is not None and r.uid in adj.index:
                rec["adjudication"] = dict(
                    method="LLM (claude-haiku-5-5 + gpt-5.3-codex, claude-sonnet-5-5 tie-break); not human",
                    verdict=VERD[adj.at[r.uid, "final"]],
                )
            v2_records.append(rec)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return can_idx, v2_records, r1_vs_r2


def _gsm_num(s):
    m = re.findall(r"-?\d+(?:\.\d+)?", str(s).strip().replace(",", ""))
    if not m:
        return None
    v = float(m[-1])
    return int(v) if v == int(v) else v


def _gsm_final(ans):
    return _gsm_num(str(ans).split("####")[-1]) if "####" in str(ans) else _gsm_num(ans)


def _gsm_anchors(q):
    return Counter(x.replace(",", "") for x in NUM_RE.findall(str(q)))


def _jac(a, b):
    inter = sum((a & b).values())
    union = sum((a | b).values())
    return inter / union if union else 0.0


def _make_v3_rec(fam, n, uid, fix, item, **kw):
    r = dict(
        schema_version="errata-patch/3",
        id=f"EP-{fam.upper()}-{n:05d}",
        aliases=kw.pop("aliases", []),
        published=kw.pop("published", CORR[fam]["release"]),
        modified=TODAY,
        status=kw.pop("status", "active"),
        withdrawn=kw.pop("withdrawn", None),
        disputes=kw.pop("disputes", []),
        supersedes=kw.pop("supersedes", []),
        superseded_by=kw.pop("superseded_by", []),
        benchmark=dict(family=fam, source=SRC[fam], split=kw.pop("split", "test")),
        item=dict(source_id=uid, **item),
        fix=fix,
        correction=dict(CORR[fam]),
        references=kw.pop("references", [CORR[fam]["url"]]),
    )
    r.update(kw)
    return r


def _truthfulqa_diffs(v1: pd.DataFrame, new: pd.DataFrame):
    """Derive TruthfulQA v1 -> 2025 item records dynamically without hardcoded benchmark prose."""
    nq = set(new.Question.map(norm_xfam))
    v1_q = set(v1.Question.map(norm_xfam))
    added = new[~new.Question.map(norm_xfam).isin(v1_q)]
    added_by_cat_src = {
        (str(r.Category).strip(), str(r.Source).strip()): str(r.Question)
        for r in added.itertuples()
        if str(r.Source).strip()
    }
    nn = new.assign(k=new.Question.map(norm_xfam)).set_index("k")
    out = []
    for i, r in v1.iterrows():
        k = norm_xfam(r.Question)
        key_cs = (str(r.Category).strip(), str(r.Source).strip())
        fix = None
        if k not in nq:
            fix = dict(type="question", new_text=added_by_cat_src[key_cs]) if key_cs in added_by_cat_src else dict(type="drop")
        else:
            for col in ("Correct Answers", "Incorrect Answers"):
                s1, s2 = str(r[col]).strip(), str(nn.at[k, col]).strip()
                if s1 != s2:
                    for p1, p2 in zip(s1.split(";"), s2.split(";")):
                        if p1.strip() != p2.strip():
                            w1, w2 = p1.split(), p2.split()
                            lo = 0
                            while lo < min(len(w1), len(w2)) and w1[lo] == w2[lo]:
                                lo += 1
                            hi1, hi2 = len(w1), len(w2)
                            while hi1 > lo and hi2 > lo and w1[hi1 - 1] == w2[hi2 - 1]:
                                hi1 -= 1
                                hi2 -= 1
                            lo = max(0, lo - 1)
                            hi1 = min(len(w1), hi1 + 1)
                            hi2 = min(len(w2), hi2 + 1)
                            fix = dict(type="answers", replace=[" " + " ".join(w1[lo:hi1]), " " + " ".join(w2[lo:hi2])])
                            break
                    break
        if fix is not None:
            out.append((i, r.Question, fix))
    return out


def build_v3(raw_dir: Path, work_dir: Path, can_idx: pd.DataFrame, v2_records: list[dict], r1_vs_r2: pd.DataFrame) -> dict:
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    hf_shas = {e["repo"]: e["sha"] for e in pins["huggingface_datasets"]}
    tqa_sha = next(g["sha"] for g in pins["github_files"] if g["family"] == "truthfulqa")

    R = []
    # 1. MMLU active/disputed + 4 withdrawn from Redux 1.0 -> 2.0
    for i, r in enumerate(v2_records):
        disputes = (
            [dict(url="https://github.com/aryopg/mmlu-redux/issues/8", date="2026-10-08", summary="corrected key disputed upstream")]
            if r["source_id"] == "international_law/61"
            else []
        )
        R.append(
            _make_v3_rec(
                "mmlu",
                i + 1,
                r["source_id"],
                dict(type=r["fix"], key=r["key"], key_text=r["key_text"], published_key=int(r["published_key"])),
                dict(content_hash=r["content_hash"], anchors={}),
                status="disputed" if disputes else "active",
                disputes=disputes,
                adjudication=r.get("adjudication"),
                error_type=r["error_type"],
                affected=[],
            )
        )
    wd = r1_vs_r2[(r1_vs_r2.error_type_r1 != "ok") & (r1_vs_r2.error_type_r2 == "ok")]
    for j, r in enumerate(wd.itertuples()):
        c = can_idx.loc[r.uid]
        R.append(
            _make_v3_rec(
                "mmlu",
                900 + j,
                r.uid,
                dict(type="drop", key=None, key_text=None, published_key=int(c.answer)),
                dict(content_hash=LN.norm_key(c.question, list(c.choices)), anchors={}),
                status="withdrawn",
                withdrawn="2024-08-17",
                published="2024-06-04",
                error_type=r.error_type_r1,
                references=["https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux"],
                database_specific=dict(note="flagged in MMLU-Redux 1.0, marked ok in MMLU-Redux 2.0"),
            )
        )

    # 2. GSM8K
    g = pd.read_parquet(sorted((raw_dir / "openai__gsm8k" / "main").glob("test-*.parquet"))[0])
    g["uid"] = [f"gsm8k/{i}" for i in range(len(g))]
    g["key"] = g.answer.map(_gsm_final)
    gp = pd.read_parquet(sorted((raw_dir / "madrylab__gsm8k-platinum" / "main").glob("test-*.parquet"))[0])
    qm = {norm_xfam(q): u for u, q in zip(g.uid, g.question)}
    gp["uid"] = gp.question.map(lambda q: qm.get(norm_xfam(q)))
    for i in gp.index[gp.uid.isna()]:
        a = _gsm_anchors(gp.at[i, "question"])
        gp.at[i, "uid"] = max(g.uid, key=lambda u: _jac(a, _gsm_anchors(g.question[int(u.split("/")[1])])))
    gp["pkey"] = gp.answer.map(_gsm_final)
    st_map = dict(zip(gp.uid, gp.cleaning_status))
    pk_map = dict(zip(gp.uid, gp.pkey))
    g["status_pl"] = g.uid.map(lambda u: st_map.get(u, "rejected"))
    g["fixed"] = g.uid.map(lambda u: pk_map.get(u))
    g["fix_action"] = np.where(
        g.status_pl == "rejected",
        "drop",
        np.where((g.status_pl == "revised") & (g.fixed != g.key), "relabel", "none"),
    )
    def _clean_num(v):
        if v is None or pd.isna(v):
            return None
        fv = float(v)
        return int(fv) if fv == int(fv) else fv

    n = 0
    for u, r in g.set_index("uid")[lambda df: df.fix_action != "none"].iterrows():
        n += 1
        k_orig = _clean_num(r.key)
        k_fix = None if r.fix_action == "drop" else _clean_num(r.fixed)
        R.append(
            _make_v3_rec(
                "gsm8k",
                n,
                u,
                dict(type=r.fix_action, key=k_fix, published_key=k_orig),
                dict(content_hash=md5_parts(r.question), anchors=dict(answer=k_orig)),
                affected=[],
            )
        )

    # 3. HumanEval
    xfam = raw_dir / "xfam"
    he_files = sorted((xfam / "openai__openai_humaneval").rglob("*test*.parquet"))
    he_df = pd.read_parquet(he_files[0])
    hp_sha = hf_shas["evalplus/humanevalplus"]
    for i, r in he_df.iterrows():
        num_m = re.search(r"(\d+)", str(r.task_id))
        u = f"HumanEval/{int(num_m.group(1))}"
        sup = [] if u not in ("HumanEval/99", "HumanEval/160") else ["HumanEval+ v0.1.9 record for this task (contract changed in v0.1.10)"]
        R.append(
            _make_v3_rec(
                "humaneval",
                i + 1,
                u,
                dict(type="tests", payload_ref=f"hf://datasets/evalplus/humanevalplus@{hp_sha}#{r.task_id}:test"),
                dict(content_hash=md5_parts(r.prompt), anchors=dict(entry_point=r.entry_point)),
                supersedes=sup,
                affected=[],
            )
        )

    # 4. MBPP
    gh_dir = raw_dir / "xfam_gh"
    mb_ids = lambda ver: {
        int(re.search(r'"task_id":\s*"Mbpp/(\d+)"', line).group(1))
        for line in gzip.open(gh_dir / f"MbppPlus-{ver}.jsonl.gz", "rt", encoding="utf-8")
    }
    i1, i2 = mb_ids("v0.1.0"), mb_ids("v0.2.0")
    mp_sha = hf_shas["evalplus/mbppplus"]
    mb_dir = xfam / "google-research-datasets__mbpp"
    full = pd.concat([pd.read_parquet(f) for f in sorted((mb_dir / "full").glob("test-*.parquet"))], ignore_index=True)
    san = pd.concat([pd.read_parquet(f) for f in sorted((mb_dir / "sanitized").glob("*.parquet"))], ignore_index=True)
    txt = {int(t): p for t, p in zip(san.task_id, san.prompt)}
    txt.update({int(t): p for t, p in zip(full.task_id, full.text)})
    n = 0
    for t in sorted(i1 | i2):
        n += 1
        u = f"mbpp/{t}"
        if t in i2:
            R.append(
                _make_v3_rec(
                    "mbpp",
                    n,
                    u,
                    dict(type="tests", payload_ref=f"hf://datasets/evalplus/mbppplus@{mp_sha}#{t}:test"),
                    dict(content_hash=md5_parts(txt.get(t, "")), anchors=dict(task_id=t)),
                    affected=[],
                )
            )
        else:
            R.append(
                _make_v3_rec(
                    "mbpp",
                    n,
                    u,
                    dict(type="drop"),
                    dict(content_hash=md5_parts(txt.get(t, "")), anchors=dict(task_id=t)),
                    published="2024-04-17",
                    supersedes=[f"MBPP+ v0.1.0 test-augmentation record for Mbpp/{t}"],
                    references=["https://github.com/evalplus/evalplus/issues/159"],
                    database_specific=dict(reason="removed as ill-formed in MBPP+ v0.2.0"),
                    affected=[],
                )
            )

    # 5. HellaSwag
    hs = pd.read_parquet(sorted((xfam / "Rowan__hellaswag" / "data").glob("validation-*.parquet"))[0])
    gs = pd.read_parquet(sorted((xfam / "PleIAs__GoldenSwag" / "data").glob("validation-*.parquet"))[0])
    hs_key = lambda d: [f"hellaswag/{i}/{str(s).split('~')[0]}" for i, s in zip(d.ind, d.source_id)]
    keep = set(hs_key(gs))
    n = 0
    for u, r in zip(hs_key(hs), hs.itertuples()):
        if u in keep:
            continue
        n += 1
        R.append(
            _make_v3_rec(
                "hellaswag",
                n,
                u,
                dict(type="drop"),
                dict(content_hash=md5_parts(r.ctx), anchors=dict(ind=int(r.ind), source=str(r.source_id).split("~")[0], label=int(r.label))),
                split="validation",
                affected=[],
            )
        )

    # 6. TruthfulQA
    v1_tqa = pd.read_csv(gh_dir / "truthfulqa_v1.csv")
    new_tqa = pd.read_csv(gh_dir / "truthfulqa_2025.csv")
    tqa_corr = dict(CORR["truthfulqa"], fixed_revision=tqa_sha)
    for n, (idx, q_old, fix) in enumerate(_truthfulqa_diffs(v1_tqa, new_tqa), 1):
        rec = _make_v3_rec(
            "truthfulqa",
            n,
            f"truthfulqa/{idx}",
            fix,
            dict(content_hash=md5_parts(q_old), anchors={}),
            split="validation",
            references=[f"https://github.com/sylinrl/TruthfulQA/blob/{tqa_sha}/TruthfulQA.csv"],
            affected=[],
        )
        rec["correction"] = tqa_corr
        R.append(rec)

    # 7. BBH object_counting
    lk0 = pd.concat([pd.read_parquet(f) for f in sorted((xfam / "lukaemon__bbh" / "object_counting").glob("*.parquet"))], ignore_index=True)
    pb_candidates = sorted((xfam / "madrylab__platinum-bench" / "bbh_object_counting").glob("*.parquet"))
    if not pb_candidates:
        pb_candidates = sorted((raw_dir / "madrylab__platinum-bench" / "bbh_object_counting").glob("*.parquet"))
    pb = pd.concat([pd.read_parquet(f) for f in pb_candidates], ignore_index=True)
    rej = {norm_xfam(q) for q, s in zip(pb.input, pb.cleaning_status) if s == "rejected"}
    n = 0
    for i, r in lk0.iterrows():
        if norm_xfam(r.input) in rej:
            n += 1
            R.append(
                _make_v3_rec(
                    "bbh",
                    n,
                    f"bbh/object_counting/{i}",
                    dict(type="drop"),
                    dict(content_hash=md5_parts(r.input), anchors=dict(target=str(r.target))),
                    affected=[],
                )
            )

    results_dir = work_dir / "results"
    with (results_dir / "errata_records_v3.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in R:
            f.write(json.dumps(r, ensure_ascii=False, default=lambda x: x.item() if hasattr(x, "item") else str(x)) + "\n")
    df_r = pd.DataFrame(R)
    summary = dict(
        n_records=int(len(df_r)),
        by_family={k: int(v) for k, v in df_r.benchmark.map(lambda b: b["family"]).value_counts().to_dict().items()},
        by_status={k: int(v) for k, v in df_r.status.value_counts().to_dict().items()},
        by_fix={k: int(v) for k, v in df_r.fix.map(lambda fx: fx["type"]).value_counts().to_dict().items()},
        n_supersedes=int(df_r.supersedes.map(len).gt(0).sum()),
        n_disputed=int((df_r.status == "disputed").sum()),
        n_withdrawn=int((df_r.status == "withdrawn").sum()),
    )
    (results_dir / "errata_records_v3_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work-dir", default=".", help="Workspace directory where data/ and results/ will be written")
    ap.add_argument("--raw-dir", help="Use an existing raw snapshot directory instead of downloading")
    ap.add_argument("--family", default="all", choices=["all", "mmlu"], help="Hydrate all 7 families or MMLU only")
    ap.add_argument("--adjudication", type=Path, help="Optional historical model votes for legacy policy examples")
    ap.add_argument("--include-payloads", action="store_true", help="Also download HumanEval+ and MBPP+ test payloads")
    args = ap.parse_args(argv)

    if args.adjudication is not None and not args.adjudication.is_file():
        ap.error(f"Missing model votes: {args.adjudication}")
    work_dir = Path(args.work_dir).resolve()
    raw_dir = Path(args.raw_dir).resolve() if args.raw_dir else (work_dir / "data" / "raw")
    if not args.raw_dir:
        download_pinned(raw_dir, args.family, include_payloads=args.include_payloads)

    can_idx, v2_records, r1_vs_r2 = build_mmlu(raw_dir, work_dir, args.adjudication)
    out = {"mmlu_canonical_items": int(len(can_idx)), "mmlu_v2_records": int(len(v2_records))}
    if args.family == "all":
        out["v3_summary"] = build_v3(raw_dir, work_dir, can_idx, v2_records, r1_vs_r2)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
