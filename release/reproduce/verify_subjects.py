"""Recompute pooled filter and target shifts from subject counts."""
import csv
from collections import Counter
from random import Random

SCOPES = {
    "full": set(),
    "omit_virology": {"virology"},
    "omit_virology_college_chemistry": {"virology", "college_chemistry"},
}


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def contrasts(totals, models):
    n, ok_n, common_n, old, ok, net = totals
    return 100 * (ok / ok_n - old / n) / models, 100 * net / (models * common_n)


def resample(subjects, models):
    """Describe sensitivity to subject composition, not a confidence interval for a population of benchmarks."""
    rng = Random(0)
    draws = [[], []]
    for _ in range(20_000):
        sample = rng.choices(subjects, k=len(subjects))
        totals = tuple(map(sum, zip(*sample)))
        for values, value in zip(draws, contrasts(totals, models)):
            values.append(value)

    def percentiles(values):
        values.sort()
        result = []
        for probability in (0.025, 0.975):
            index = (len(values) - 1) * probability
            lower = int(index)
            result.append(values[lower] + (index - lower) * (values[lower + 1] - values[lower]))
        return result

    return dict(filter_pp=percentiles(draws[0]), target_pp=percentiles(draws[1]))


def verify_subjects(study_dir):
    denominators, replacements, ids = {}, Counter(), set()
    for row in rows(study_dir / "redux_alignment.csv"):
        subject, group, uid = row["subject"], row["policy_group"], row["uid"]
        assert uid not in ids, "Duplicate subject alignment item"
        ids.add(uid)
        counts = denominators.setdefault(subject, [0, 0, 0])
        counts[0] += 1
        counts[1] += row["error_type"] == "ok"
        counts[2] += group != "rewrite"
        if subject in SCOPES["omit_virology_college_chemistry"]:
            replacements[subject] += group == "single_replacement"
        assert subject != "college_chemistry" or group != "multiple", "Multiple chemistry keys"
    assert len(denominators) == 57 and tuple(map(sum, zip(*denominators.values()))) == (5700, 5330, 5679), "Unexpected subject denominators"
    assert replacements == {"virology": 33, "college_chemistry": 21}, "Unexpected replacement counts"
    assert all(denominators[s][0] == 100 for s in replacements), "Unexpected omitted subject sizes"

    mechanisms = list(rows(study_dir / "mechanisms.csv"))
    result = dict(single_replacements=dict(replacements))
    for panel, size in (("original", 69), ("extension", 100)):
        subjects = {subject: counts + [0, 0, 0] for subject, counts in sorted(denominators.items())}
        models, seen = set(), set()
        for row in rows(study_dir / f"{panel}_subject_counts.csv"):
            model, subject = row["model"], row["subject"]
            assert (model, subject) not in seen and subject in subjects, "Unexpected model subject"
            models.add(model)
            seen.add((model, subject))
            old, ok, common, gains, losses = (int(row[k]) for k in ("old", "ok", "common", "gains", "losses"))
            counts = subjects[subject]
            n, ok_n, common_n = counts[:3]
            assert (0 <= ok <= ok_n and 0 <= old - ok <= n - ok_n
                    and 0 <= common <= common_n and 0 <= old - common <= n - common_n
                    and 0 <= losses <= common and 0 <= gains <= common_n - common), "Invalid subject counts"
            counts[3] += old
            counts[4] += ok
            counts[5] += gains - losses
        assert len(models) == size and len(seen) == size * len(subjects), "Incomplete subject panel"

        scopes = {}
        for name, omit in SCOPES.items():
            totals = tuple(map(sum, zip(*(v for s, v in subjects.items() if s not in omit))))
            filter_pp, target_pp = contrasts(totals, size)
            scopes[name] = dict(filter_pp=filter_pp, target_pp=target_pp, common=totals[2])
        key_rows = [r for r in mechanisms if r["panel"] == panel and r["scope"] == "omit_virology"]
        assert len(key_rows) == size and {r["model"] for r in key_rows} == models, "Incomplete key-only panel"
        key_net = sum(int(r["key_gain"]) - int(r["key_loss"]) for r in key_rows)
        reduced = scopes["omit_virology_college_chemistry"]
        reduced["key_only_pp"] = 100 * (key_net - subjects["college_chemistry"][5]) / (size * reduced["common"])
        result[panel] = dict(models=size, scopes=scopes, resampling=resample(list(subjects.values()), size))
    return result
