"""V5 selective propagation for native single-answer and multiple-choice JSONL."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from rapidfuzz import fuzz, process
import numpy as np

from encoder import embed, matrix
from verify import audit

MIN_SCORE = .84
MIN_MARGIN = .075
SEMANTIC = .85
CONTEXT = ("context", "subject")
SIGNALS = re.compile(r"\d+(?:[.,]\d+)*|[<>=±−+%/]|(?:\b(?:not|except|least|never|without|false|incorrect|only|none|cannot|before|after|more|less)\b)|n't\b")
QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "\u00a0": " "})


def norm(q):
    # Only undo reversible mojibake when it removes a known decoding artifact.
    if any(x in q for x in ("â€", "Ã", "‚Ä", "Â")):
        for enc in ("cp1252", "mac_roman"):
            try:
                fixed = q.encode(enc).decode("utf8")
            except UnicodeError:
                continue
            if not any(x in fixed for x in ("â€", "Ã", "‚Ä", "Â")):
                q = fixed
                break
    return " ".join(unicodedata.normalize("NFKC", q).translate(QUOTES).lower().split())


def validate(row):
    def text(v):
        return isinstance(v, str) and bool(v.strip())
    if not isinstance(row, dict) or not text(row.get("question")):
        raise ValueError("Question required")
    if any(not text(row[k]) for k in CONTEXT if k in row):
        raise ValueError("Invalid context")
    if "choices" in row or "gold" in row:
        c = row.get("choices")
        if ("answer" in row or not isinstance(c, list) or len(c) < 2 or
                not all(map(text, c)) or type(row.get("gold")) is not int or not 0 <= row["gold"] < len(c)):
            raise ValueError("Expected choices and a zero-based gold position")
    elif not text(row.get("answer")):
        raise ValueError("Answer required")


def answer(row):
    return row["choices"][row["gold"]] if "choices" in row else row["answer"]


def check_records(records):
    ids = set()
    for p in records:
        if set(p) != {"id", "before", "after"} or not isinstance(p["id"], str) or not p["id"].strip() or p["id"] in ids:
            raise ValueError("Require unique record IDs and explicit before/after states")
        ids.add(p["id"])
        a, b = p["before"], p["after"]
        validate(a)
        validate(b)
        if set(a) != set(b) or set(a) - {"question", "choices", "gold", "answer", *CONTEXT}:
            raise ValueError("Unsupported state fields")
        if any(a.get(k) != b.get(k) for k in CONTEXT):
            raise ValueError("Context cannot change")
        if a == b:
            raise ValueError("Empty change")
        if "choices" in a and a["choices"] != b["choices"]:
            target = list(a["choices"])
            target[a["gold"]] = answer(b)
            if a["gold"] != b["gold"] or target != b["choices"]:
                raise ValueError("Only replace one gold slot or rekey existing options")


def aligned(a, b, row):
    if ("choices" in row) != ("choices" in a):
        return False
    if "choices" not in a:
        return True
    return sorted(row["choices"]) in (sorted(a["choices"]), sorted(b["choices"]))


def risk(a, b, row):
    if any(row.get(k) != a[k] for k in CONTEXT if k in a):
        return "context_missing_or_changed"
    if not aligned(a, b, row):
        return "option_or_schema_conflict"
    if answer(row) not in (answer(a), answer(b)):
        return "unexpected_gold"
    for item in (row, a, b):
        if "choices" in item and len(set(map(norm, item["choices"]))) < len(item["choices"]):
            return "ambiguous_options"
    if "choices" in row and a["choices"] != b["choices"]:
        if sorted(row["choices"]) == sorted(a["choices"]) and answer(row) != answer(a):
            return "conflicting_slot"
    return None


def propose(a, b, row):
    out = dict(row)
    if a["question"] != b["question"]:
        out["question"] = b["question"]
    if "choices" not in row:
        out["answer"] = b["answer"]
    elif a["choices"] == b["choices"]:
        out["gold"] = row["choices"].index(answer(b))
    else:
        c = list(row["choices"])
        c[row["gold"]] = answer(b)
        out["choices"] = c
    return out


def apply(rows, records, *, approved=False, vectors=None, score_floor=MIN_SCORE):
    for row in rows:
        validate(row)
    check_records(records)
    if not rows or not records:
        return list(rows), [dict(id=p["id"], action="SKIP", reason="empty_copy", row=None) for p in records]
    texts = [r["question"] for r in rows]
    keys = [norm(t) for t in texts]
    lookup = defaultdict(list)
    for j, k in enumerate(keys):
        lookup[k].append(j)
    queries = [p["before"]["question"] for p in records]
    # Bound similarity matrices for large ledgers.
    reports, writes = [], {}
    claims = defaultdict(set)
    for start in range(0, len(queries), 128):
        part = queries[start:start+128]
        lexical = process.cdist(list(map(norm, part)), keys, scorer=fuzz.ratio) / 100
        cosine = matrix(vectors, part, texts) if vectors is not None else None
        for k, query in enumerate(part):
            i = start+k
            p = records[i]
            a, b = p["before"], p["after"]
            old, new = norm(query), norm(b["question"])
            report = dict(id=p["id"], row=None, action="REVIEW", reason="ambiguous")
            reports.append(report)
            exact = set(lookup[old]) | set(lookup[new])
            lx = lexical[k]
            sem = cosine[k] if cosine is not None else np.zeros(len(rows))
            pool = exact or set(np.flatnonzero((lx >= .70) | (sem >= .72)).tolist())
            if not pool:
                report.update(action="SKIP", reason="no_candidate")
                continue
            ranked = []
            for j in pool:
                row = rows[j]
                context = all(a[f] == row.get(f) for f in CONTEXT if f in a)
                options = aligned(a, b, row)
                prior = answer(row) in (answer(a), answer(b))
                link = 1. if j in exact else .45*float(lx[j]) + .55*float(sem[j])
                score = .64*link + .16*options + .10*prior + .10*context
                ranked.append((score, j))
            ranked.sort(reverse=True)
            top, j = ranked[0]
            margin = top-ranked[1][0] if len(ranked)>1 else top
            report.update(row=j, score=round(top, 6), margin=round(margin, 6),
                          lexical=round(float(lx[j]), 6), semantic=round(float(sem[j]), 6))
            # Reserve uncertain matches too. Two records cannot silently take one row.
            for score, idx in ranked:
                if top-score < MIN_MARGIN:
                    claims[idx].add(i)
            row = rows[j]
            issue = risk(a, b, row)
            if issue:
                report["reason"] = issue
                continue
            if margin < MIN_MARGIN:
                continue
            if j not in exact:
                support = "choices" in a or any(f in a for f in CONTEXT)
                if (not support or sem[j] < SEMANTIC or lx[j] < .74 or old != new or
                        SIGNALS.findall(old) != SIGNALS.findall(keys[j])):
                    report["reason"] = "weak_or_changed_meaning"
                    continue
            if top < score_floor:
                report["reason"] = "low_score"
                continue
            if old != new and fuzz.ratio(old, new) < 70:
                report["reason"] = "unverified_rewrite"
                continue
            updated = propose(a, b, row)
            if updated == row:
                report.update(action="SKIP", reason="already_carried")
            elif not approved:
                report["reason"] = "unapproved_ledger"
            else:
                writes[i] = updated
    result = list(rows)
    for i, updated in writes.items():
        r = reports[i]
        j = r["row"]
        if len(claims[j]) > 1:
            r["reason"] = "record_collision"
            continue
        r.update(action="AUTO", reason="supported")
        result[j] = updated
    audit(rows, result, records, reports)
    return result, reports

def unique(pairs):
    d = dict(pairs)
    if len(pairs) != len(d):
        raise ValueError("Duplicate field")
    return d


def load(raw):
    return [json.loads(s, object_pairs_hook=unique) for s in raw.decode("utf-8-sig").splitlines() if s.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", type=Path, required=True)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--approved-sha256", help="Trusted external ledger checksum required for AUTO")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--fix", type=Path)
    ap.add_argument("--model", type=Path)
    ap.add_argument("--no-encoder", action="store_true", help="Restrict to exact normalized wording")
    args = ap.parse_args()
    targets = [o.resolve() for o in (args.fix, args.report) if o]
    if len(set(targets)) != len(targets) or any(o.exists() for o in targets):
        ap.error("Choose distinct unused output paths")
    raw = args.records.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if args.approved_sha256 and args.approved_sha256 != digest:
        ap.error("Record checksum mismatch")
    if args.fix and args.approved_sha256 != digest:
        ap.error("An approved checksum is required for --fix")
    rows, records = load(args.file.read_bytes()), load(raw)
    check_records(records)
    for row in rows:
        validate(row)
    vectors = None
    if not args.no_encoder:
        vectors = embed([r["question"] for r in rows] + [p["before"]["question"] for p in records], args.model)
    out, report = apply(rows, records, approved=args.approved_sha256 == digest, vectors=vectors)
    passed = json.dumps(dict(sha256=digest, decisions=report), indent=2, allow_nan=False)
    content = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False)+"\n" for r in out)
    with args.report.open("x", encoding="utf-8") as f:
        f.write(passed+"\n")
    if args.fix:
        with args.fix.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content)
    print(dict(Counter(r["action"] for r in report)))


if __name__ == "__main__":
    main()
