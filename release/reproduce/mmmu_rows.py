"""Retrieve public MMMU Parquet ranges and compare rows, image bytes and keys."""

import ast
import concurrent.futures as futures
import hashlib
import io
import re
import time

import pyarrow.parquet as pq
import requests

versions = {
    "before": "4619a102cf5ad2da1abf7e220fde1258d2434cb7",
    "after": "876ce5cb130f7f7e290ce4d9984357737d4db5cf",
}
cases = ["validation_Art_Theory_4", "validation_Design_15"]
categories = ["Art_Theory", "Design"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url, byte_range):
    for k in range(3):
        try:
            r = requests.get(url, headers={"Range": "bytes=" + byte_range}, timeout=28)
            r.raise_for_status()
            assert r.status_code == 206
            a, b, n = map(
                int,
                re.fullmatch(
                    r"bytes (\d+)-(\d+)/(\d+)", r.headers["content-range"]
                ).groups(),
            )
            assert len(r.content) == b - a + 1
            if byte_range.startswith("-"):
                assert b == n - 1 and a == max(0, n - int(byte_range[1:]))
            else:
                assert f"{a}-{b}" == byte_range
            return n, a, r.content
        except Exception:
            if k == 2:
                raise
            time.sleep(k + 1)


def load(pair, include_images=True):
    sub, ver = pair
    url = (
        "https://huggingface.co/datasets/MMMU/MMMU/resolve/"
        + versions[ver]
        + "/"
        + sub
        + "/validation-00000-of-00001.parquet"
    )
    mem = io.BytesIO()
    n, a, last = fetch(url, "-65536")
    assert 0 < n < 650 * 1024**2
    mem.write(b"PAR1")
    mem.seek(a)
    mem.write(last)
    p = pq.ParquetFile(mem)
    assert p.num_row_groups == 1
    cols = ["id", "question", "options", "answer", "question_type"]
    g = p.metadata.row_group(0)
    groups = []
    for i in range(g.num_columns):
        col = g.column(i)
        if col.path_in_schema in cols:
            start = col.dictionary_page_offset or col.data_page_offset
            end = start + col.total_compressed_size - 1
            if start >= a:
                continue
            assert end - start < 300000
            if groups and 0 <= start - groups[-1][1] < 10000:
                groups[-1] = (groups[-1][0], end)
            else:
                groups.append((start, end))
    for left, right in groups:
        n1, offset, data = fetch(url, f"{left}-{right}")
        assert n1 == n
        mem.seek(offset)
        mem.write(data)
    selected = pq.ParquetFile(mem).read(columns=cols).to_pylist()
    assert len(selected) == 30
    by_id = {x["id"]: x for x in selected}
    assert len(by_id) == 30
    evidence = {
        "source": url,
        "bytes": n,
        "ids": len(by_id),
        "metadata_sha256": sha(last),
    }
    if sub in categories and include_images:
        uid = next(k for k in cases if "_" + sub + "_" in k)
        evidence["uid"] = uid
        imgs = [f"image_{i}" for i in range(1, 8)]
        raw = []
        for i in range(g.num_columns):
            col = g.column(i)
            if col.path_in_schema.split(".")[0] in imgs:
                start = col.dictionary_page_offset or col.data_page_offset
                end = start + col.total_compressed_size - 1
                raw.append((start, end))
        start = min(z[0] for z in raw)
        end = max(z[1] for z in raw)
        assert end - start < 60000000
        n1, offset, data = fetch(url, f"{start}-{end}")
        assert n1 == n
        mem.seek(offset)
        mem.write(data)
        ix = list(by_id).index(uid)
        image_row = pq.ParquetFile(mem).read(columns=imgs).slice(ix, 1).to_pylist()[0]
        evidence["images"] = {
            k: sha(v["bytes"]) for k, v in image_row.items() if v and v.get("bytes")
        }
        evidence["question_sha256"] = sha(by_id[uid]["question"].encode())
        evidence["options_sha256"] = sha(by_id[uid]["options"].encode())
        evidence["n_choices"] = len(ast.literal_eval(by_id[uid]["options"]))
        evidence["answer"] = by_id[uid]["answer"]
    return sub, ver, by_id, evidence


def collect(iv, off):
    """Return aligned rows for the letter probes and the text-free snapshot ledger."""
    assert set(iv) == set(off) and len(iv) == 900
    changed = sorted(k for k in off if iv[k] != off[k])
    assert changed == cases
    subs = sorted(set(x[11:].rsplit("_", 1)[0] for x in iv))
    assert len(subs) == 30 and set(categories) <= set(subs)
    work = [(s, v) for s in categories for v in versions] + [
        (s, "after") for s in subs if s not in categories
    ]
    data = {}
    with futures.ThreadPoolExecutor(4) as pool:
        for sub, v, records, evidence in pool.map(load, work):
            data[sub, v] = records, evidence
            if sub in categories:
                print(
                    sub,
                    v,
                    evidence["answer"],
                    evidence["n_choices"],
                    list(evidence["images"]),
                    flush=True,
                )
    aligned = {}
    unrelated = []
    for sub in categories:
        old, a = data[sub, "before"]
        new, b = data[sub, "after"]
        assert list(old) == list(new)
        assert a["images"] and a["images"] == b["images"]
        edits = {
            k: [f for f in old[k] if old[k][f] != new[k][f]]
            for k in old
            if old[k] != new[k]
        }
        assert edits.pop(a["uid"]) == ["answer"]
        assert all(v == ["question"] for v in edits.values())
        unrelated.extend(sorted(edits))
        uid = a["uid"]
        assert (
            a["answer"] == iv[uid]["ground_truth"]
            and b["answer"] == off[uid]["ground_truth"]
        )
        aligned[uid] = {
            "old": a["answer"],
            "new": b["answer"],
            "n_choices": b["n_choices"],
            "n_images": len(b["images"]),
            "same_image_bytes": True,
            "same_question_and_options": True,
        }
    all_rows = {k: r for sub in subs for k, r in data[sub, "after"][0].items()}
    assert len(all_rows) == 900 and set(all_rows) == set(off)
    mc = [k for k, row in all_rows.items() if row["question_type"] == "multiple-choice"]

    def mismatches(d):
        return sorted(k for k in mc if all_rows[k]["answer"] != d[k]["ground_truth"])

    result = {
        "versions": versions,
        "ids": len(all_rows),
        "official_vs_internvl_json_diffs": changed,
        "mc": len(mc),
        "hf_mc_vs_official": mismatches(off),
        "hf_mc_vs_internvl": mismatches(iv),
        "cases": aligned,
        "files": [e for r, e in data.values()],
    }
    result["non_target_question_changes_in_two_subjects"] = unrelated
    result["unexpected_type_diffs"] = sorted(
        k for k in all_rows if all_rows[k]["question_type"] != off[k]["question_type"]
    )
    assert set(result["unexpected_type_diffs"]) == set(all_rows) - set(mc)
    result["controls"] = {}
    for sub in categories:
        old, a = data[sub, "before"]
        new, b = data[sub, "after"]
        uid = next(
            k
            for k in old
            if old[k] == new[k]
            and old[k]["question_type"] == "multiple-choice"
            and len(ast.literal_eval(old[k]["options"])) == 4
            and old[k]["answer"] == iv[k]["ground_truth"] == off[k]["ground_truth"]
        )
        result["controls"][uid] = {
            "old": old[uid]["answer"],
            "new": new[uid]["answer"],
            "n_choices": 4,
        }
    return data, result
