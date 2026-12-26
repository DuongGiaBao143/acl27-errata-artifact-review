"""Optional public reconstruction. Fetch and execute only pinned scorer excerpts.

Read MMMU.md first. This command requires network access and runs third-party
Python source in the caller's environment. It skips model and image pipelines.
"""

import ast
import contextlib
import csv
import hashlib
import io
import json
import os
import pathlib
import pprint
import re
import tempfile
import textwrap
import types
import typing

import requests
import yaml

import mmmu_rows

STUDY = pathlib.Path(__file__).resolve().parents[1] / "study"
PINS_SHA = "00367f0919fdd6861d5a9d57d4769a6c9aec4345386d3abfde348756a8d811ab"


def reconstruct(cache):
    manifest = (STUDY / "mmmu_sources.json").read_text(encoding="utf-8")
    if hashlib.sha256(manifest.encode()).hexdigest() != PINS_SHA:
        raise ValueError("MMMU source manifest has changed")
    expected = json.loads((STUDY / "mmmu_snapshot.json").read_text(encoding="utf-8"))

    def path(n):
        return cache / (n + ".txt")

    files = {}
    for entry in json.loads(manifest):
        response = requests.get(entry["raw"], timeout=45)
        response.raise_for_status()
        raw = response.content
        name = entry["name"]
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"Unexpected contents for {name}")
        files[name] = raw.decode("utf-8")
        if name.endswith(".json"):
            path(name).write_bytes(raw)
    source = files.__getitem__
    iv = native_lib("iv", source)
    sg = native_lib("sg", source)
    # The InternVL driver calls main_eval_only.py with the shipped answer dictionary.
    # Read that same downstream block after CLI parsing with the two path parameters.
    imain = compile(
        textwrap.dedent("\n".join(source("iv_main_eval_only.py").splitlines()[15:94])),
        "iv_main_eval_only.py",
        "exec",
    )
    sidecar = json.loads(source("iv_answer_dict_val.json"))
    off = json.loads(source("official.json"))
    data, snapshot = mmmu_rows.collect(sidecar, off)
    if snapshot != expected:
        raise ValueError("MMMU snapshot does not match the released ledger")
    assert len(off) == len(sidecar) == snapshot["ids"] == 900
    assert snapshot["hf_mc_vs_official"] == [] and snapshot[
        "hf_mc_vs_internvl"
    ] == sorted(snapshot["cases"])
    assert all(
        x["same_image_bytes"] and x["same_question_and_options"]
        for x in snapshot["cases"].values()
    )
    prepared = {}
    cfg = yaml.safe_load(source("sg_guide"))
    cfg = {k: (v[0] if isinstance(v, list) else v) for k, v in cfg.items()}
    for env, name, a, b in [
        (iv, "iv_data_utils.py", 86, 101),
        (sg, "sg_data_utils.py", 88, 118),
        (sg, "sg_data_utils.py", 130, 172),
    ]:
        # Only string lists are allowed. Replace eval with literal parsing before reaching the original prompt helper.
        env["eval"] = ast.literal_eval
        exec(
            compile("\n".join(source(name).splitlines()[a - 1 : b]), name, "exec"), env
        )
    driver = source("iv_evaluate_mmmu.py").splitlines()
    option_code = compile(
        textwrap.dedent("\n".join(driver[71:86])), "iv_selections", "exec"
    )
    export_code = compile(
        textwrap.dedent("\n".join(driver[208:215])), "iv_output", "exec"
    )
    keep_code = compile(
        textwrap.dedent("\n".join(driver[230:233])), "iv_lookup", "exec"
    )
    for subject in mmmu_rows.categories:
        for ver in mmmu_rows.versions:
            records, _ = data[subject, ver]
            for uid in set(records) & (
                set(snapshot["cases"]) | set(snapshot["controls"])
            ):
                row = records[uid].copy()
                if uid in snapshot["cases"]:
                    prev = next(
                        k
                        for k in snapshot["files"]
                        if k.get("uid") == uid
                        and mmmu_rows.versions[ver] in k["source"]
                    )
                    assert (
                        mmmu_rows.sha(row["options"].encode()) == prev["options_sha256"]
                    )
                    assert (
                        mmmu_rows.sha(row["question"].encode())
                        == prev["question_sha256"]
                    )
                assert row["question_type"] == "multiple-choice"
                opts = ast.literal_eval(row["options"])
                assert len(opts) == 4 and all(isinstance(x, str) for x in opts)
                row.update({f"image_{i}": None for i in range(1, 8)})
                ivctx = {**iv, "self": types.SimpleNamespace(data=[row]), "idx": 0}
                exec(option_code, ivctx)
                prompt = sg["construct_prompt"](sg["process_single_sample"](row), cfg)
                assert prompt["answer"] == ivctx["answer"] == row["answer"]
                assert ivctx["data_id"] == prompt["id"] == uid
                assert ivctx["options"] == {
                    k: v.strip() for k, v in prompt["index2ans"].items()
                }
                prepared[uid, {"before": "old", "after": "new"}[ver]] = ivctx, prompt
    assert len(prepared) == 8

    def score(tmp, uid, raw, version, keyfile):
        info = items[uid]
        # Explicit letter probes take branches independent of option wording in both parsers.
        labels = "ABCD"
        assert info["n_choices"] == 4 and raw in labels
        assert uid not in snapshot["unexpected_type_diffs"]
        assert (
            sidecar[uid]["question_type"]
            == off[uid]["question_type"]
            == "multiple-choice"
        )
        assert (info["old"], info["new"]) == (
            sidecar[uid]["ground_truth"],
            off[uid]["ground_truth"],
        )
        ctx, prompt = prepared[uid, version]
        assert prompt["answer"] == info[version]
        option = ctx["options"]
        predicted = iv["post_process"](raw, option)
        bindings = {
            "questions": [ctx["question"]],
            "preds": [predicted],
            "answers": [ctx["answer"]],
            "data_ids": [uid],
            "outputs": [],
        }
        exec(export_code, bindings)
        assert bindings["outputs"][0]["gt_answers"] == info[version]
        bindings["merged_outputs"] = bindings["outputs"]
        exec(keep_code, bindings)
        assert bindings["outputs"] == {uid: raw}
        predicted = bindings["outputs"][uid]
        infile = tmp / "fixed.json"
        infile.write_text(json.dumps({uid: predicted}), encoding="utf-8")
        env = {
            **iv,
            "args": types.SimpleNamespace(
                output_path=str(infile), answer_path=str(path(keyfile))
            ),
        }
        exec(imain, env)
        assert env["printable_results"]["Overall"]["num"] == 1
        ivok = env["judge_dict"][uid] == "Correct"
        assert int(ivok) == env["printable_results"]["Overall"]["acc"]
        sample = {**prompt, "original_response": raw}
        answers = {}
        preds = {}
        sg["process_result"](raw, sample, answers, preds)
        assert answers[uid]["ground_truth"] == sample["answer"]
        assert predicted == preds[uid]["pred_ans"] == raw
        rawfile = str(tmp / "preds.json")
        agg = str(tmp / "summary.json")
        sg["save_json"](rawfile, preds)
        sg["eval_result"](rawfile, answers, agg)
        judge = json.loads(pathlib.Path(rawfile).read_text())[uid]["judge"]
        sgok = judge == "Correct"
        assert json.loads(pathlib.Path(agg).read_text())["Overall"] == {
            "num": 1,
            "acc": float(sgok),
        }
        return (int(ivok), int(sgok))

    items = {**snapshot["cases"], **snapshot["controls"]}
    rows = []
    with contextlib.redirect_stdout(io.StringIO()):
        for uid, info in items.items():
            for raw in "ABCD":
                f = lambda version, fn: score(cache, uid, raw, version, fn)
                before = f("old", "iv_answer_dict_val.json")
                observed = f("new", "iv_answer_dict_val.json")
                after = f("new", "official.json")
                assert before[0] == before[1] == observed[0] == int(raw == info["old"])
                assert after[0] == after[1] == observed[1] == int(raw == info["new"])
                rows.append(
                    [
                        uid,
                        "amended" if uid in snapshot["cases"] else "control",
                        raw,
                        *before,
                        *observed,
                        *after,
                    ]
                )
    buffer = io.StringIO()
    w = csv.writer(buffer, lineterminator="\n")
    w.writerow(
        [
            "id",
            "set",
            "input_letter",
            "before_iv",
            "before_sg",
            "after_iv_shipped",
            "after_sg",
            "after_iv_if_refreshed",
            "after_sg_control",
        ]
    )
    w.writerows(rows)
    return buffer.getvalue()


def native_lib(side, source):
    """Do not import or run model-, image-, HTTP- or dataset-loading code."""
    ns = dict(re=re, Dict=typing.Dict, pprint=pprint, json=json, os=os)
    f = side + "_data_utils.py"
    for st in ast.parse(source(f)).body:
        if isinstance(st, ast.Assign) and st.targets[0].id in (
            "CAT_SHORT2LONG",
            "DOMAIN_CAT2SUB_CAT",
        ):
            ns[st.targets[0].id] = ast.literal_eval(st.value)
    assert {"Art_Theory", "Design"} <= set(ns["CAT_SHORT2LONG"].values())

    def exact(n, a, b):
        code = "\n".join(source(n).splitlines()[a - 1 : b])
        exec(compile(textwrap.dedent(code), n, "exec"), ns)

    if side == "iv":
        exact("iv_evaluate_mmmu.py", 145, 157)
        exact("iv_eval_utils.py", 183, 197)
        exact("iv_eval_utils.py", 229, 264)
    else:
        exact("sg_data_utils.py", 122, 126)
        exact("sg_eval_utils.py", 287, 366)
        exact("sg_eval_utils.py", 506, 532)
        exact("sg_eval_utils.py", 564, 738)
    return ns


def main():
    if not __debug__:
        raise SystemExit(
            "Run without -O so that the source and alignment checks are active."
        )
    with tempfile.TemporaryDirectory() as scratch:
        result = reconstruct(pathlib.Path(scratch))
    if result != (STUDY / "mmmu_probes.csv").read_text(encoding="utf-8"):
        raise ValueError("MMMU verdicts differ from the released CSV")
    print(
        "Matched the public snapshot ledger and all 16 MMMU letter probes across three conditions."
    )


if __name__ == "__main__":
    main()
