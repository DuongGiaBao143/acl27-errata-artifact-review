"""Check the saved evidence for the paper and print a short review summary."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check(name):
    script = ROOT / "release" / "reproduce" / f"verify_{name}.py"
    print(f"Checking {name} ...", flush=True)
    env = os.environ.copy()
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        env.setdefault(name, "1")
    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(script)],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, encoding="utf-8",
    )
    if proc.returncode:
        if proc.stdout:
            print(proc.stdout, file=sys.stderr)
        raise SystemExit(f"Check failed in {script.name}. See the error above.")
    return json.loads(proc.stdout)


def summary(results):
    study = results["study"]
    keys = study["census"]["redux_states"]
    print("\nRQ1   MMLU-Redux | single-key replacements")
    print(f"{'Task':<16}" + "".join(f"{label:>14}" for label in keys["columns"]))
    for task, counts in keys["tasks"].items():
        print(f"{task:<16}" + "".join(f"{v:>14,}" for v in counts))
    pairs = study["task_pairs"]["pairs"]
    print(f"Same-file comparisons with competing keys: {pairs['same_snapshot']} "
          f"of {pairs['cross_framework']} cross-framework pairs screened.")

    changes = study["grading_changes"]
    print(f"\nRQ2   Fixed predictions | {study['harness_policies']['n_models']} models")
    for key, label in [("filter", "Filter flagged items"), ("targets", "Change accepted answers")]:
        row = changes[key]
        before, after = row["n"]
        print(f"{label:<25} {before:,} -> {after:,} items    {row['mean_pp']:+.2f} pp")
    print(f"Changed credit: {changes['gains']:,} gains, {changes['losses']:,} losses "
          f"across {changes['pairs']:,} decisions.")

    print("\nAdditional checks | recorded decisions")
    for key, label in [("mb", "MBPP+"), ("he", "HumanEval+")]:
        comparisons = study["plus_pairs"][key]["pairs"].values()
        print(f"{label:<12} {sum(c['disagree'] > 0 for c in comparisons)}/{len(comparisons)} "
              "grader pairs disagree on at least one program")
    counts = results["translations"]
    print(f"Translations: {counts['written_flagged']:,} of {counts['pairs']['written']:,} "
          "written edits flagged by at least one procedure.")
    print("\nPASS   Saved-record checks completed. No models or native graders were run.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Also save the full verification results.")
    args = parser.parse_args()
    if args.json and args.json.exists():
        parser.error("Choose an unused output path.")
    results = {name: check(name) for name in ("study", "copies", "writes", "translations")}
    written = sum(results["writes"][group]["written"] for group in ("structural", "model"))
    if written != results["translations"]["pairs"]["written"]:
        raise SystemExit("Write and translation checks disagree on the number of edits.")
    if args.json:
        with args.json.open("x", encoding="utf-8") as file:
            json.dump(results, file, indent=2)
            file.write("\n")
    summary(results)


if __name__ == "__main__":
    main()
