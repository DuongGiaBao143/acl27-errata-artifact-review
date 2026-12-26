"""Reproduce the exploratory human checks from anonymous frequency tables."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path


def check(ok, label):
    if not ok:
        raise ValueError(f"Human validation mismatch in {label}")


def lower95(N, n, x):
    """Invert the exact upper tail for sampling without replacement."""
    denominator = math.comb(N, n)
    lo, hi = x, N - n + x
    while lo < hi:
        k = (lo + hi) // 2
        tail = sum(math.comb(k, j) * math.comb(N-k, n-j) for j in range(x, min(k, n)+1))
        if 20 * tail > denominator:
            hi = k
        else:
            lo = k + 1
    return round(100 * lo / N, 2)


def summarize(data):
    def counts_only(obj):
        if isinstance(obj, list):
            return all(counts_only(v) for v in obj)
        if isinstance(obj, dict):
            return all(counts_only(v) for v in obj.values())
        return type(obj) is int and obj >= 0

    check(counts_only(data), "integer counts")
    first = data["first"]
    for name, expected in {"W2_edits": (83, 74, 3, 5, 1), "W2_candidates": (27, 17, 1, 2, 7),
                           "W5_keys": (28, 25, 0, 3, 0)}.items():
        r = first[name]
        check(tuple(r[k] for k in ("sample", "support", "changed_meaning", "split", "unclear")) == expected
              and sum(r.values()) == 2*r["sample"], name)

    for parent, parts in [("W2_edits", ("W2_correct", "W2_incorrect", "W2_unresolved")),
                          ("W2_edits", ("W2_drop", "W2_relabel")),
                          ("W5_keys", ("W5_other", "W5_virology"))]:
        check(all(sum(first[g][k] for g in parts) == v for k, v in first[parent].items()), parent)
    check(data["first_weighted_bp"] == {"W2_edits": [8772, 9689, 701], "W2_candidates": [5598, 8860, 1432],
          "W5_keys": [8578, 10000, 1302]}, "reported first-round estimates")
    groups = {}
    for pattern, actions in data["transfer"].items():
        g = Counter()
        for r in actions.values():
            n = r["support"] + r["adverse"] + r["open"]
            check(n <= r["N"] and r["support"] <= r["t1_match"] <= n
                  and r["support"] <= r["both_apply"] <= r["t2_match"] <= n, pattern)
            g.update(r)
            g["n"] += n
        groups[pattern] = g
    check({k: (g["N"], g["n"], g["support"], g["adverse"], g["open"]) for k, g in groups.items()} ==
          {"agree": (2137, 150, 146, 0, 4), "choices": (14, 5, 1, 0, 4),
           "id_only": (235, 54, 52, 1, 1), "neither": (1, 1, 0, 1, 0)}, "transfer strata")
    total = sum(groups.values(), Counter())
    auto = groups["agree"]
    relabel = data["transfer"]["agree"]["relabel"]
    check((relabel["N"], relabel["support"], relabel["open"], auto["both_apply"]) == (430, 28, 0, 147),
          "retained subgroup")
    check((total["t1_match"], total["t2_match"], total["both_apply"]) == (205, 204, 204)
          and data["decisions"] == {"A": {"APPLY": 210}, "B": {"APPLY": 204, "REJECT": 4, "UNSURE": 2}},
          "agreement")
    check(data["sampled_sources"] == 154 and data["prior_requests"] == 5 and data["distinct_pairs"] == 207,
          "sampling overlap")
    source = data["source"]
    check(source == {"proposal_proposal": 36, "published_published": 1, "proposal_published": 1,
                     "none_proposal": 1, "other_proposal": 1}, "source pairs")
    keys = sum(source.values())
    matches = source["proposal_proposal"] + source["published_published"]
    check(keys + first["W5_keys"]["sample"] == 68, "source coverage")
    check(data["overlap"] == dict(edits=20, sources=17, auto_transfer={"support": 14},
          auto_source=dict(proposal_proposal=11, published_published=1, proposal_published=1,
                           other_proposal=1)), "source and transfer overlap")
    responses = 4*total["n"] + 2*keys
    check(responses == 920 and data["archive"] == dict(forms=dict(T1=16, T2=16, K=10),
          reason_changes=dict(T1=370, T2=388, K=0)), "archive")

    # Each sampled request is paired across methods. A common edit cancels in a contrast.
    methods = {"ID": {"agree", "choices", "id_only"}, "V1": {"agree", "choices"}, "Selective": {"agree"}}
    estimates = {}
    for name, active in methods.items():
        edits = sum(groups[h]["N"] for h in active)
        supported = sum(groups[h]["N"] * groups[h]["support"] / groups[h]["n"] for h in sorted(active))
        estimates[name] = dict(edits=edits, coverage_pct=round(100*edits/total["N"], 2),
                               support_pct=round(100*supported/edits, 2),
                               per_1000=round(1000*supported/total["N"], 1))
    diff = variance = 0
    for h, g in groups.items():
        sign = (h in methods["Selective"]) - (h in methods["V1"])
        N, n = g["N"], g["n"]
        p = g["support"] / n
        diff += sign*N*p
        if n < N:
            variance += sign**2 * N**2 * (1-n/N) * p*(1-p)/(n-1)
    bound = lower95(auto["N"], auto["n"], auto["support"])
    key_bound = lower95(relabel["N"], sum(relabel[k] for k in ("support", "open", "adverse")), relabel["support"])
    return dict(first_round=first, first_reported_pct={k: [v/100 for v in values]
                for k, values in data["first_weighted_bp"].items()}, distinct_pairs=data["distinct_pairs"],
                archive=data["archive"], coded_responses=responses, strata=groups,
                agreement=dict(sample=total["n"], t1=total["t1_match"], t2=total["t2_match"]),
                decisions=data["decisions"], sampled_sources=data["sampled_sources"],
                prior_requests=data["prior_requests"], auto_lower95_pct=bound, meets_98_pct=bound >= 98,
                relabel_lower95_pct=key_bound, estimates=estimates,
                selective_minus_v1_per_1000=round(1000*diff/total["N"], 2),
                paired_se_per_1000=round(1000*math.sqrt(variance)/total["N"], 2),
                source=dict(n=keys, matches=matches, split=keys-matches, pairs=source), overlap=data["overlap"])


def verify_human(study_dir):
    raw = (study_dir / "human_validation.json").read_bytes().replace(b"\r\n", b"\n")
    check(hashlib.sha256(raw).hexdigest() == "b7a1b743e0d8e98584546a1e95497ccaca3368a8a341fc379d95439171dcedc5",
          "aggregate digest")
    return summarize(json.loads(raw))


if __name__ == "__main__":
    print(json.dumps(verify_human(Path(__file__).resolve().parents[1] / "study"), indent=2))
