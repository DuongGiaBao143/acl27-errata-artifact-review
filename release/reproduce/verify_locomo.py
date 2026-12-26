"""Compute LoCoMo selection effects offline from public conversation counts."""
import csv
import hashlib
from collections import defaultdict
from statistics import mean

LEDGER_SHA256 = "e12fb019fa198e44b7c39702c1b2a4e0034074915631eb37f42ad19828fdc195"


def verify_locomo(study_dir):
    path = study_dir / "locomo.csv"
    text = path.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != LEDGER_SHA256:
        raise ValueError("Unexpected LoCoMo conversation ledger")
    groups = defaultdict(dict)
    for row in csv.DictReader(text.splitlines()):
        name, conv = row["config"], row["conversation"]
        n, hits, removed, lost = (int(row[k]) for k in ("n", "correct", "drop_n", "drop_correct"))
        if conv in groups[name] or not (0 <= lost <= removed < n and 0 <= hits-lost <= n-removed):
            raise ValueError("Invalid or duplicate conversation counts")
        groups[name][conv] = (n, hits, removed, lost)

    def totals(name, omit=None):
        rows = (v for k, v in groups[name].items() if k != omit)
        return tuple(map(sum, zip(*rows)))

    def effect(name, omit=None):
        n, hits, removed, lost = totals(name, omit)
        return 100 * ((hits-lost)/(n-removed) - hits/n)

    # Caura's two judges score the same responses. Use one at a time.
    primary = sorted(set(groups) - {"caura0"})
    convs = groups["caura1"].keys()
    if len(primary) != 10 or len(convs) != 10 or any(
        group.keys() != convs or totals(name)[::2] != (1540, 99)
        for name, group in groups.items()
    ):
        raise ValueError("Unexpected LoCoMo panel")
    archives = {}
    for source in ("memanto", "narva", "caura"):
        names = [k for k in primary if k.startswith(source)]
        hits = sum(totals(k)[1] for k in names)
        kept = hits - sum(totals(k)[3] for k in names)
        archives[source] = dict(configs=len(names), all_pct=100*hits/(1540*len(names)),
                                kept_pct=100*kept/(1441*len(names)), delta_pp=mean(map(effect, names)))
    n, hits, removed, lost = map(sum, zip(*(totals(k) for k in primary)))
    if (n, hits, removed, lost) != (15400, 11412, 990, 326):
        raise ValueError("Unexpected LoCoMo totals")
    shifts = list(map(effect, primary))
    leave = [mean(effect(k, c) for k in primary) for c in convs]
    return dict(archives=archives, all_pct=100*hits/n, kept_pct=100*(hits-lost)/(n-removed),
                disputed_pct=100*lost/removed, mean_pp=mean(shifts), range_pp=[min(shifts), max(shifts)],
                equal_archive_pp=mean(v["delta_pp"] for v in archives.values()),
                alternate_judge_pp=mean(effect(k) for k in groups if k != "caura1"),
                omit_conversation_pp=[min(leave), max(leave)])
