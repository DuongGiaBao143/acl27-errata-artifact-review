"""Recompute the seven-checkpoint Redux comparison from paired binary grades."""
import csv
import hashlib
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "study"
SHA256 = "9fccdd267e98f8d61952629f5beeea6e09c42cf06ca347c63afdea35cf03028f"
# Original, revised, gains, losses in the paper's table order.
TABLE = {
    "qwen14": (4440, 4502, 78, 16),
    "gptoss": (4419, 4473, 73, 19),
    "nemotron": (4263, 4316, 73, 20),
    "llama": (3951, 4008, 73, 16),
    "qwen3": (3665, 3707, 62, 20),
    "olmo": (3517, 3561, 62, 18),
    "granite": (3265, 3305, 62, 22),
}


def require(ok, detail):
    if not ok:
        raise ValueError(f"Sampled grades: {detail}")


def scores(pairs):
    counts = Counter(pairs)
    n = sum(counts.values())
    net = counts["01"] - counts["10"]
    return dict(n=n, original=counts["10"] + counts["11"], revised=counts["01"] + counts["11"],
                gains=counts["01"], losses=counts["10"], net=net, pp=100 * net / n)


def verify_sampled(study_dir=STUDY):
    with (study_dir / "redux_alignment.csv").open(encoding="utf8", newline="") as f:
        alignment = list(csv.DictReader(f))
    refs = {r["uid"]: r for r in alignment}
    require(len(refs) == len(alignment) == 5700, "alignment")
    path = study_dir / "sampled_grades.csv"
    models = {m: {} for m in TABLE}
    routes = Counter()
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == ["model", "uid", "stage", "route", "first", "final"], "schema")
        for r in reader:
            model, uid = r["model"], r["uid"]
            require(model in models and uid in refs and None not in r, "row")
            require(uid not in models[model], "duplicate")
            models[model][uid] = r
            routes[r["stage"], r["route"]] += 1
            item = refs[uid]
            if item["rewritten_options"] == "1":
                require(r["first"] == r["final"] == "-", "rewrite")
                continue
            # A single letter must be capable of producing both verdicts.
            possible = {a + b for a, b in zip(item["lighteval_mask"], item["evalscope_mask"], strict=True)}
            require(r["final"] in possible and r["first"] in possible | {"x"}, f"impossible pair {uid}")
            if r["stage"] == "base" and r["route"] == "agree":
                require(r["first"] == r["final"], "base agreement")
    require(routes == {("base", "agree"): 30907, ("base", "explain"): 8873, ("base", "suffix"): 92,
                       ("recovery", "explain"): 8, ("recovery", "suffix"): 2, ("repeat", "agree"): 4,
                       ("repeat", "explain"): 9, ("followup", "suffix"): 5}, "resolution counts")
    table = {}
    paired = []
    for model, items in models.items():
        require(items.keys() == refs.keys(), "coverage")
        subset = [r for u, r in items.items() if refs[u]["rewritten_options"] == "0"]
        s = scores(r["final"] for r in subset)
        require(s["n"] == 5679 and (s["original"], s["revised"], s["gains"], s["losses"]) == TABLE[model], model)
        table[model] = s
        paired.extend(subset)
    swaps = sum((a["original"] - b["original"]) * (a["revised"] - b["revised"]) < 0
                for a, b in combinations(table.values(), 2))
    require(swaps == 0, "ordering")
    total = scores(r["final"] for r in paired)
    single = scores(r["final"] if refs[r["uid"]]["policy_group"] == "single_replacement"
                    else r["final"][0] * 2 for r in paired)
    first = scores("00" if r["first"] == "x" else r["first"] for r in paired)
    recovered = scores(r["final"] if r["stage"] == "base" else "00" for r in paired)
    suffix = scores("00" if r["route"] == "suffix" else r["final"] for r in paired)
    invalid = sum(r["first"] == "x" for r in paired)
    require((total["n"], total["net"], single["gains"], single["losses"]) == (39753, 352, 418, 131),
            "key effects")
    require((invalid, first["net"], recovered["net"], suffix["net"]) == (2300, 332, 352, 351), "sensitivity")
    require(sum(r["route"] == "suffix" for r in paired) == 98, "paired suffix count")
    require(sum(r["stage"] != "base" for r in paired) == 28, "paired retries")
    require(all(r["final"] in {"00", "11"} for r in paired if refs[r["uid"]]["policy_group"] == "ok"),
            "control")
    require(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == SHA256, "ledger hash")
    return dict(models=table, total=total, swaps=swaps, single_only=single, first=first,
                first_invalid=invalid, recovered_as_misses=recovered, suffix_as_misses=suffix,
                routes={f"{stage}_{route}": n for (stage, route), n in sorted(routes.items())})


if __name__ == "__main__":
    print(json.dumps(verify_sampled(), indent=2))
