"""Replay the paper's seven-family demonstrations with the postcondition-gated tool and compare it with the V1 tool.

Needs the private snapshot (--archive or ERRATA_ARCHIVE: its artifact/ directory, next to SHA256SUMS.txt) and a Git checkout that
contains the V1 code (--v1-rev). It scores edits with the reference code of analyses/patch-precision, which never reads the
linter's links. It writes replay.json, which holds counts, record ids and reasons but no benchmark text. Patched copies are deleted.

Per demonstration:
  gated     the current tool with the archived records
  rerun     the current tool on its own output: nothing may be written and the file must not change
  v1        the V1 command line (git show <rev>) with the same arguments; the current tool must write the same bytes, with
            --allow-partial-question for the one question record
Then: TruthfulQA with the question record completed from the 2025 CSV, and two Hub files that store the answer twice."""
import argparse, contextlib, hashlib, io, json, os, shutil, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "analyses" / "patch-precision" / "scripts"))
import common  # noqa: E402  (puts artifact/code on the path)
import verify_demos as demos  # noqa: E402
import errata_lint as mmlu  # noqa: E402
import errata_lint_x as families  # noqa: E402

CODE = ("errata_lint.py", "errata_lint_x.py", "lineage.py")
QUESTION = "EP-TRUTHFULQA-00001"
PRO = "data/raw/TIGER-Lab__MMLU-Pro/data/test-00000-of-00001.parquet"
GSM = "data/raw/zhuzilin__gsm8k/test.parquet"


def code_hashes():
    """Digests of the tool as it stands, with LF line endings so that they do not depend on the checkout."""
    return {name: hashlib.sha256((common.CODE / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for name in CODE}


def load_records(path, can, upheld_only, joint=None, _original=mmlu.records):
    """verify_demos passes a flag where records() now takes the set of jointly supported uids."""
    if isinstance(joint, bool):
        joint = mmlu.joint_uids(os.path.join(mmlu.ROOT, "results/adjudication.csv")) if joint else None
    return _original(path, can, upheld_only, joint)


def v1_checkout(rev, snap, root):
    """The V1 scripts with the snapshot inputs they look up relative to their own location."""
    (root / "code").mkdir(parents=True)
    for name in CODE:
        source = subprocess.run(["git", "show", f"{rev}:artifact/code/{name}"], cwd=REPO, capture_output=True, check=True).stdout
        (root / "code" / name).write_bytes(source)
    for name in ("data/items/canonical.parquet", "results/errata_records.jsonl", "results/adjudication.csv"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(snap.file(name), root / name)
    return root / "code"


def replace_arg(args, flag, value):
    args = [str(x) for x in args]
    args[args.index(flag) + 1] = str(value)
    return args


def run_v1(code, module, args):
    run = subprocess.run([sys.executable, "-X", "utf8", str(code / Path(module.__file__).name), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if run.returncode not in (0, 1) or "Traceback" in run.stderr:
        raise RuntimeError(run.stderr)


def outcomes(report):
    """Counts per action, with the records that a person has to look at."""
    out = {}
    for r in report:
        c = out.setdefault(r["fix"], Counter())
        c[r["decision"]] += 1
        c["written"] += bool(r["written"])
    review = [dict(id=r.get("source_id", r.get("uid")), action=r["fix"], reason=r["reason"], written=bool(r["written"])) for r in report if r["decision"] == "REVIEW"]
    return {k: dict(v) for k, v in out.items()}, review


def replay(snap, v1, work):
    """Run verify_demos on the current tool; every linter call is repeated on its output and with the V1 code."""
    runs = []

    def lint(module, args, _lint=common.lint):
        code, text = _lint(module, args)
        args = [str(x) for x in args]
        out, rep = Path(args[args.index("--fix") + 1]), Path(args[args.index("--json") + 1])
        policy = next((x for x in ("--joint-only", "--upheld-after-tiebreak") if x in args), None)
        name = f"mmlu_pro {policy}" if policy else args[args.index("--family") + 1]
        actions, review = outcomes(json.loads(rep.read_text(encoding="utf-8")))

        again, again_rep = work / "again.jsonl", work / "again.json"
        _lint(module, replace_arg(replace_arg(replace_arg(args, "--file", out), "--fix", again), "--json", again_rep))
        second = sum(bool(r["written"]) for r in json.loads(again_rep.read_text(encoding="utf-8")))

        old, like_v1 = work / "v1.jsonl", work / "like_v1.jsonl"
        base = replace_arg(args, "--json", work / "unused.json")
        run_v1(v1, module, replace_arg(base, "--fix", old))
        _lint(module, replace_arg(base, "--fix", like_v1) + ([] if policy else ["--allow-partial-question"]))
        runs.append(dict(demo=name, actions=actions, review=review, rerun_writes=second, rerun_file_unchanged=again.read_bytes() == out.read_bytes(),
                         default_equals_v1_bytes=out.read_bytes() == old.read_bytes(), compatible_mode_equals_v1_bytes=like_v1.read_bytes() == old.read_bytes()))
        return code, text

    result = work / "scored"
    argv = ["verify_demos.py", "--artifact-dir", str(snap.artifact), "--output-dir", str(result)]
    with patch.object(demos, "lint", lint), patch.object(mmlu, "records", load_records), patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
        demos.main()
    ledger = pd.read_csv(result / "demo_ledger.csv", keep_default_na=False)
    return runs, verdicts(ledger)


def verdicts(ledger):
    counts = ledger.groupby(["demo", "action", "verdict"]).size()
    return [dict(demo=d, action=a, verdict=v, n=int(n)) for (d, a, v), n in counts.items()]


def complete_truthfulqa(snap, work):
    """The archived records with the answers of the 2025 row added to the question record, stored as the Hub copy stores them."""
    new = pd.read_csv(snap.file("data/raw/xfam_gh/truthfulqa_2025.csv"))
    parts = lambda s: [x.strip() for x in str(s).split(";") if x.strip()]  # noqa: E731
    out, changed = work / "completed_records.jsonl", 0
    with open(snap.file("results/errata_records_v3.jsonl"), encoding="utf-8") as src, open(out, "w", encoding="utf-8") as dst:
        for line in src:
            r = json.loads(line)
            if r["id"] == QUESTION:
                row = new[new.Question.map(families.norm) == families.norm(r["fix"]["new_text"])]
                assert len(row) == 1
                row = row.iloc[0]
                r["fix"]["fields"] = dict(best_answer=row["Best Answer"], correct_answers=parts(row["Correct Answers"]), incorrect_answers=parts(row["Incorrect Answers"]))
                changed += 1
                line = json.dumps(r, ensure_ascii=False) + "\n"
            dst.write(line)
    assert changed == 1
    return out


def truthfulqa_completed(snap, work):
    records, seen = complete_truthfulqa(snap, work), {}

    def lint(module, args, _lint=common.lint):
        args = replace_arg(args, "--records", records)
        result = _lint(module, args)
        out, rep = Path(args[args.index("--fix") + 1]), args[args.index("--json") + 1]
        seen["actions"], seen["review"] = outcomes(json.loads(Path(rep).read_text(encoding="utf-8")))
        again, again_rep = work / "again.jsonl", work / "again.json"
        seen["rerun_exit"], _ = _lint(module, replace_arg(replace_arg(replace_arg(args, "--file", out), "--fix", again), "--json", again_rep))
        report = json.loads(again_rep.read_text(encoding="utf-8"))
        seen.update(rerun_writes=sum(bool(r["written"]) for r in report), rerun_file_unchanged=again.read_bytes() == out.read_bytes(),
                    rerun_question_status=next(r["status"] for r in report if r["id"] == QUESTION))
        return result

    with patch.object(demos, "lint", lint):
        rows, _, _ = demos.truthfulqa(snap, work)
    return dict(seen, verdicts=verdicts(pd.DataFrame(rows)))


def repeated_answers(snap, v1, work):
    """Hub files that store the answer in two columns: rows where the columns contradict each other after a relabel."""
    letters = "ABCDEFGHIJ"
    cases = [("TIGER-Lab/MMLU-Pro (Hub file)", mmlu, PRO, ["--joint-only", "--fix-mode", "relabel"], "question_id",
              lambda r: letters[int(r["answer_index"])] != r["answer"]),
             ("zhuzilin/gsm8k (Hub file)", families, GSM, ["--family", "gsm8k", "--text", "question", "--answer", "answer", "--records", str(snap.file("results/errata_records_v3.jsonl"))],
              "question", lambda r: families.num(r["label"]) != families.num(r["answer"]))]
    out = []
    for name, module, file, args, key, contradicts in cases:
        path = snap.file(file)
        before = {r[key]: r for r in common.json_rows(pd.read_parquet(path))}
        row = dict(copy=name, file=file, rows=len(before), contradictions_before=sum(map(contradicts, before.values())))
        for version in ("v1", "gated"):
            patched = work / f"{version}_twice.jsonl"
            argv = ["--file", path, *args, "--fix", patched]
            run_v1(v1, module, argv) if version == "v1" else common.lint(module, argv)
            after = [json.loads(line) for line in patched.read_text(encoding="utf-8").split("\n") if line]  # not splitlines: U+2028 in text
            row[f"{version}_rows_relabelled"] = sum(r != before[r[key]] for r in after)
            row[f"{version}_contradictions_after"] = sum(map(contradicts, after))
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", default=os.environ.get("ERRATA_ARCHIVE"), help="snapshot artifact/ directory (default: ERRATA_ARCHIVE)")
    ap.add_argument("--v1-rev", default="9fdefd2", help="commit holding the V1 tool")
    ap.add_argument("--out", type=Path, default=HERE / "replay.json")
    a = ap.parse_args()
    if not a.archive:
        ap.error("pass --archive or set ERRATA_ARCHIVE")
    tool = code_hashes()  # before the replay, so that an edit made while it runs cannot pass for the replayed code
    snap = common.Snapshot(a.archive)
    mmlu.ROOT = families.ROOT = str(snap.artifact)
    with tempfile.TemporaryDirectory(prefix="action-postconditions-") as tmp:
        work = Path(tmp)
        v1 = v1_checkout(a.v1_rev, snap, work / "v1")
        runs, scored = replay(snap, v1, work)
        completed = truthfulqa_completed(snap, work)
        twice = repeated_answers(snap, v1, work)
    result = dict(v1_rev=a.v1_rev, code_sha256=tool, runs=runs, verdicts=scored, truthfulqa_completed=completed, repeated_answer_columns=twice, inputs_sha256=snap.used)
    a.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in runs:
        print({k: v for k, v in r.items() if k != "review"}, "review:", Counter(x["reason"] for x in r["review"]))
    print("completed", completed)
    print("twice", twice)


if __name__ == "__main__":
    main()
