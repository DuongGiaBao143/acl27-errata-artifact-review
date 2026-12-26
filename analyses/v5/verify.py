"""Independent native output checks. No retrieval, ranking, or writer imports."""
from collections import Counter


def audit(original, result, records, decisions):
    if len(original) != len(result) or len(records) != len(decisions):
        raise ValueError("Unexpected size change")
    assigned = set()
    for patch, decision in zip(records, decisions, strict=True):
        if decision["action"] != "AUTO":
            continue
        i = decision["row"]
        if i in assigned or not 0 <= i < len(original):
            raise ValueError("Conflicting writes")
        assigned.add(i)
        old, new = original[i], result[i]
        a, b = patch["before"], patch["after"]
        if decision["id"] != patch["id"] or any(old.get(k) != a[k] for k in ("subject", "context") if k in a):
            raise ValueError("Record or context mismatch")
        if "choices" in old and Counter(old["choices"]) not in (Counter(a["choices"]), Counter(b["choices"])):
            raise ValueError("Unrecognized source options")
        expected = dict(old)
        if a["question"] != b["question"]:
            expected["question"] = b["question"]
        if "choices" in old:
            options = old["choices"]
            prior = a["choices"][a["gold"]]
            target = b["choices"][b["gold"]]
            if old["gold"] < 0 or options[old["gold"]] not in (prior, target):
                raise ValueError("Unexpected local gold")
            if Counter(new["choices"]) != Counter(b["choices"]):
                raise ValueError("Lost or modified option")
            if a["choices"] == b["choices"]:
                expected["gold"] = options.index(target)
            else:
                if prior != target and options[old["gold"]] == prior:
                    copy = list(options)
                    copy[old["gold"]] = target
                    expected["choices"] = copy
            if new["choices"][new["gold"]] != target:
                raise ValueError("Wrong final label")
        else:
            if old["answer"] not in [a["answer"], b["answer"]]:
                raise ValueError("Unknown original answer")
            expected["answer"] = b["answer"]
        if new != expected or new == old:
            raise ValueError("Unauthorized or empty update")
    if any(x != y for i, (x, y) in enumerate(zip(original, result)) if i not in assigned):
        raise ValueError("Unexpected edit outside AUTO")
    return True
