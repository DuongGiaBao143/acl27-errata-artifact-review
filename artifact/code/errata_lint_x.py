#!/usr/bin/env python
"""errata-lint for any benchmark family with errata-patch/3 records (results/errata_records_v3.jsonl).
MMLU-style multiple choice keeps its own linker (code/errata_lint.py); this engine covers records whose items are matched by
  (1) content hash of the item text (question / prompt / ctx / input, normalised as in the records), or
  (2) a documented id field, accepted per row only if the record's language-independent anchor agrees (GSM8K numeric
      answer, HumanEval entry point, HellaSwag (ind, source) and gold label, MBPP task id); id joins without matching text are diagnostic only.
Statuses per record: live (the copy still has the pre-fix item), carried (the fix is there), absent. Records with status
"withdrawn" are ignored, as are superseded revisions. "disputed" ones are applied only with --apply-disputed.

Without --fix the tool only reports. --fix writes a CANDIDATE patched copy and never changes the input file. Each live record is
planned first, and is written only if the checks for its action pass:
  relabel   the new answer is not empty, reads back as the record's key and keeps any reasoning before "####"; other answer
            columns that repeat the old answer (answer, label, result, ...) are updated with it, or the record is blocked
  drop      requires --allow-drop and an explicit drop record for a unique matching text
  tests     the corrected test is a non-empty string taken from a local pinned copy given with --payload
  answers   replace text only in recognized answer columns; the item text and the id are not touched
  question  the row holds the old wording, and every answer column is updated with it from the record's "fields" mapping
            ({"best_answer": ..., "correct_answers": [...], ...}; an optional "before" lists the accepted old values)
Every action needs a single target row that no other live record claims. After patching, each untouched row must serialise
exactly as before and an edited row may differ only in its planned columns; otherwise no file is written (exit 2).
A question record that lacks values for the copy's answer columns is blocked: a new question over old answers is a new error,
and its changed text hash would hide the item from the next run. Columns that are neither answers nor known metadata count as
answer columns here. Incomplete question rewrites always abstain.

--json has one entry per record. action is PATCH, ABSTAIN or UNCHANGED (legacy decision AUTO, REVIEW or SKIP),
with the reason and detail. "written" says whether the edit is in the candidate copy. link is the evidence for the row ("id" alone
means that no anchor confirmed the id join, which blocks the edit) and id_agreement compares the row's own id with the record.
A blocked record stays live, so the next run reports it again. The checks are structural: they do not show that a correction is
right, that a translation kept its meaning, or that replaced tests run. Exit 1 if any record is live, 0 if none, 2 on an error.
Example
  python code/errata_lint_x.py --family gsm8k --file <copy.parquet|jsonl> --text question --answer answer --id id --fix out.jsonl"""
import os, sys, json, re, hashlib, unicodedata, argparse, tempfile
from collections import Counter
from decimal import Decimal
import numpy as np, pandas as pd, pyarrow.parquet as pq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s)).replace("’", "'")).strip().lower()
def h(s): return hashlib.md5(norm(s).encode()).hexdigest()
def num(s):
    m = re.findall(r"-?\d+(?:\.\d+)?", str(s).split("####")[-1].replace(",", ""))
    if not m: return None
    v = float(m[-1]); return int(v) if v == int(v) else v

def patch_action(decision):
    return {"AUTO": "PATCH", "REVIEW": "ABSTAIN", "SKIP": "UNCHANGED"}[decision]


def validate_paths(ap, args, inputs):
    """Neither output may alias an input or the other output, even by a filesystem link."""
    seen = [p for p in inputs if p]
    for path in (args.fix, args.json):
        if not path: continue
        for other in seen:
            if (os.path.normcase(os.path.realpath(path)) == os.path.normcase(os.path.realpath(other))
                    or (os.path.exists(path) and os.path.exists(other) and os.path.samefile(path, other))):
                ap.error("candidate and report must be separate from each other and all inputs")
        seen.append(path)


def write_candidate(path, lines):
    """Publish only a complete, verified file."""
    tmp = tempfile.NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(path)), delete=False)
    try:
        with tmp:
            for line in lines:
                tmp.write((line + "\n").encode("utf-8"))
        os.replace(tmp.name, path)
    finally:
        if os.path.exists(tmp.name): os.unlink(tmp.name)


def unique_fields(pairs):
    row = dict(pairs)
    if len(pairs) != len(row): raise ValueError("duplicate JSON field")
    return row


def read(path, id_field=None, text_columns=()):
    """Read a copy without type inference, so that ids such as "0001" and all other values survive --fix unchanged."""
    if path.endswith(".parquet"):  # integer columns with nulls stay integers
        return pq.read_table(path).to_pandas(integer_object_nulls=True)
    if path.endswith(".csv"):  # CSV is untyped: type whole columns only; zero-padded codes and non-integer ids stay strings
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
        for c in d.columns:
            if c in text_columns: continue
            filled = d[c][d[c] != ""]
            if len(filled) and filled.str.fullmatch(r"0|-?[1-9][0-9]*").all():
                cast = int
            elif len(filled) and c != id_field and filled.str.fullmatch(r"(?i:true|false)").all():
                cast = lambda v: v.lower() == "true"
            elif len(filled) and c != id_field and filled.str.fullmatch(r"-?(0|[1-9][0-9]*)([.][0-9]+)?([eE][+-]?[0-9]+)?").all():
                cast = float
            else:
                continue
            d[c] = pd.Series([cast(v) if v else None for v in d[c]], index=d.index, dtype=object)
        return d
    with open(path, encoding="utf-8-sig") as stream:  # JSON (records or columns) and JSON Lines: keep the JSON types
        data = [json.loads(line, object_pairs_hook=unique_fields) for line in stream if line.strip()] if path.endswith(".jsonl") else json.load(stream, object_pairs_hook=unique_fields)
    if isinstance(data, list) and data:
        # Distinguish an absent JSON field from an explicit null in sparse records.
        columns = dict.fromkeys(k for r in data for k in r)
        return pd.DataFrame({k: [r.get(k, pd.NA) for r in data] for k in columns}, dtype=object)
    return pd.DataFrame(data, dtype=object)

def load_records(path, family, apply_disputed):
    with open(path, encoding="utf-8") as stream:
        R = [json.loads(line, object_pairs_hook=unique_fields) for line in stream]
    R = [r for r in R if r["benchmark"]["family"] == family]
    wd = [r for r in R if r["status"] == "withdrawn"]; dis = [r for r in R if r["status"] == "disputed"]
    R = [r for r in R if r["status"] == "active" or (apply_disputed and r["status"] == "disputed")]
    superseded = {old_id for r in R for old_id in r.get("supersedes", [])}
    R = [r for r in R if not r.get("superseded_by") and r["id"] not in superseded]
    return R, len(wd), len(dis)

def anchor_ok(rec, row, a):
    """True or False if the record's anchor could be compared with the row, None if there was nothing to compare."""
    an = rec["item"].get("anchors", {})
    if "answer" in an and a.answer:  # GSM8K: the copy's answer must be the record's published or corrected answer
        return num(row[a.answer]) in (an["answer"], rec["fix"].get("key"))
    if "entry_point" in an and a.entry: return str(row[a.entry]) == an["entry_point"]
    if "label" in an and a.label: return str(row[a.label]) == str(an["label"])
    if "task_id" in an and a.id:  # MBPP: the copy's documented task id must be the record's task number
        m = re.search(r"(\d+)$", str(row[a.id])); return m is not None and int(m.group(1)) == int(an["task_id"])
    return None

# ---------------- planning one edit -----------------
# A plan is (status, edit, reason, detail). edit is DROP, {column: new value}, or None if nothing may be written.
DROP = "drop"
# Columns a question rewrite may leave alone. Every other column is taken to depend on the question.
METADATA = {"id", "uid", "idx", "index", "ind", "row", "row_id", "rowid", "item_id", "question_id", "sample_id", "source_id", "task_id",
            "unnamed_0", "type", "category", "subject", "topic", "domain", "source", "url", "split", "lang", "language", "config", "copy",
            "tag", "tags", "level", "difficulty", "license"}
# Names under which copies repeat the item's answer, e.g. answer "... #### 18" next to label "18".
ANSWER_NAMES = {"answer", "label", "target", "gold", "result", "result_float", "final_answer", "correct_answer", "answer_number"}
NOT_FIELDS = {"type", "new_text", "key", "key_text", "published_key", "replace", "payload_ref", "before", "fields", "new_fields"}

def field_key(c): return re.sub(r"[^a-z0-9]+", "_", str(c).lower()).strip("_")  # "Best Answer" and best_answer are one field
def is_list(v): return isinstance(v, (list, tuple, np.ndarray))
def kind(v): return "list" if is_list(v) else "dict" if isinstance(v, dict) else "scalar"
def is_blank(v):
    if is_list(v): return all(is_blank(x) for x in v)
    if isinstance(v, dict): return not v
    return v is None or pd.isna(v) or not str(v).strip()
def canon(v):
    """Comparison form: wording up to normalisation. List order counts, blank list entries do not."""
    if is_list(v): return [canon(x) for x in v if not is_blank(x)]
    if isinstance(v, dict): return {k: canon(x) for k, x in v.items()}
    return norm(v)
def names(cols): return ", ".join(map(str, cols))

def reads_as(v, key):
    """Does an answer cell state this answer?"""
    if isinstance(key, (int, float)) and not isinstance(key, bool): return num(v) == key
    return norm(str(v).split("####")[-1]) == norm(key)

def restate(v, key):
    """key written the way the cell v writes its answer; None if v is running text without a "####" marker."""
    if isinstance(v, str):
        if "####" in v: return re.sub(r"####\s*.*$", lambda _: f"#### {key}", v)
        return str(key) if re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", v) else None
    return float(key) if isinstance(v, (float, np.floating)) and isinstance(key, int) else key

def plan_relabel(rec, row, a):
    f = rec["fix"]; key = f.get("key")
    if is_blank(key): return "live", None, "empty_replacement", "the record has no replacement answer"
    anchor = rec["item"].get("anchors", {}).get("answer")
    old = f.get("published_key", anchor)
    if is_blank(old) or (anchor is not None and old != anchor):
        return "live", None, "missing_published_key", "need one consistent published key"
    if any(kind(x) != "scalar" or isinstance(x, bool) for x in (key, old)):
        return "live", None, "invalid_key", "expected scalar keys"
    updates = {}
    for c in row.index:
        if c != a.answer and (c in (a.text, a.id) or field_key(c) not in ANSWER_NAMES or is_blank(row[c])):
            continue
        value = row[c]
        if kind(value) != "scalar" or is_blank(value) or not (reads_as(value, old) or reads_as(value, key)):
            return "live", None, "answer_conflict", f"{c} disagrees with the published and replacement keys"
        if isinstance(value, str) and "####" in value and (value.count("####") != 1 or
                not re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", value.split("####")[1])):
            return "live", None, "postcondition_failed", f"ambiguous answer suffix in {c}"
        # The diagnostic parser accepts a trailing number. Never authorize a
        # write from that alone (e.g. "1/12" or "12%" for an anchor of 12).
        suffix = str(value).split("####")[-1].strip()
        if not re.fullmatch(r"-?\d+(?:\.\d+)?", suffix):
            return "live", None, "dependent_fields_missing", "cannot safely restate " + str(c)
        if not all(isinstance(k, (int, float)) and Decimal(str(k)).is_finite() for k in (old, key)):
            return "live", None, "invalid_key", "need finite numeric keys"
        if Decimal(suffix) != Decimal(str(key)):
            if Decimal(suffix) != Decimal(str(old)):
                return "live", None, "answer_conflict", "published value mismatch in " + str(c)
            updates[c] = restate(value, key)
    if not updates: return "carried", None, None, None
    stuck = [c for c, v in updates.items() if v is None]
    if stuck: return "live", None, "dependent_fields_missing", "cannot restate the old answer in " + names(stuck)
    for c, v in updates.items():
        if not reads_as(v, key) or ("####" in str(row[c]) and str(v).split("####")[0] != str(row[c]).split("####")[0]):
            return "live", None, "postcondition_failed", f"{c} would not read back as the corrected answer"
    return "live", updates, None, None

def plan_tests(rec, row, a, payload):
    tid = rec["fix"]["payload_ref"].split("#")[1].rsplit(":", 1)[0]; new = (payload or {}).get(tid); old = row[a.test]
    if "inputs = [" in str(old) or (isinstance(new, str) and not is_blank(new) and kind(old) == "scalar" and str(old) == new):
        return "carried", None, None, None
    if new is None: return "live", None, "payload_missing", f"no corrected test for {tid}; pass --payload"
    if not isinstance(new, str) or is_blank(new): return "live", None, "empty_replacement", f"the corrected test for {tid} is empty"
    if is_list(old):  # A list-to-program migration needs a different consumer.
        return "live", None, "field_type_changed", f"{a.test} changes from a list to one test program; code that iterates over it must change"
    return "live", {a.test: new}, None, None

def holds_text(v, text):
    if isinstance(v, str): return text in v
    if isinstance(v, dict): v = list(v.values())
    return is_list(v) and any(holds_text(x, text) for x in v)
def swap(v, old, new):
    if isinstance(v, str): return v.replace(old, new)
    if isinstance(v, dict): return {k: swap(x, old, new) for k, x in v.items()}
    return [swap(x, old, new) for x in v] if is_list(v) else v

def plan_answers(rec, row, a):
    pair = rec["fix"].get("replace")
    if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(x, str) and x.strip() for x in pair):
        return "live", None, "empty_replacement", "need both source and replacement text"
    old, new = pair
    answer_fields = ANSWER_NAMES | {"best_answer", "correct_answers", "incorrect_answers", "mc1_targets", "mc2_targets"}
    updates = {c: swap(row[c], old, new) for c in row.index if c not in (a.text, a.id)
               and (c == a.answer or field_key(c) in answer_fields) and holds_text(row[c], old)}
    if not updates: return "carried", None, None, None
    if any(holds_text(v, old) for v in updates.values()):
        return "live", None, "postcondition_failed", "the replacement still contains the text it replaces"
    return "live", updates, None, None

def plan_question(rec, row, a):
    f = rec["fix"]; new_text = f.get("new_text")
    if not a.text or is_blank(new_text): return "live", None, "empty_replacement", "no new question text, or no --text field"
    given = {field_key(k): v for k, v in f.items() if k not in NOT_FIELDS}
    for block in ("new_fields", "fields"): given.update({field_key(k): v for k, v in (f.get(block) or {}).items()})
    dependent = [c for c in row.index if c not in (a.text, a.id) and not str(c).startswith("_") and field_key(c) not in METADATA]
    missing = [c for c in dependent if field_key(c) not in given]
    target = {a.text: new_text, **{c: given[field_key(c)] for c in dependent if field_key(c) in given}}
    updates = {c: v for c, v in target.items() if canon(row[c]) != canon(v)}
    if not updates:  # the new wording is there; without reference values the tool cannot tell whether the answers followed
        return ("carried", None, "dependent_fields_unverified", "new wording found, no reference values for " + names(missing)) if missing \
            else ("carried", None, None, None)
    if a.text in updates and h(row[a.text]) != rec["item"]["content_hash"]:  # id join to a reworded or translated question
        return "live", None, "source_text_changed", "the row holds neither the old nor the new wording"
    blank = [c for c, v in updates.items() if is_blank(v)]
    if blank: return "live", None, "empty_replacement", "empty new value for " + names(blank)
    mixed = [c for c, v in updates.items() if kind(row[c]) != kind(v)]
    if mixed: return "live", None, "field_type_mismatch", "the record and the copy store different types in " + names(mixed)
    before = f.get("before") or []
    before = [{field_key(k): canon(v) for k, v in b.items()} for b in ([before] if isinstance(before, dict) else before)]
    edited = [c for c in updates if c != a.text and before and all(b.get(field_key(c)) != canon(row[c]) for b in before)]
    if edited: return "live", None, "dependent_fields_changed", "not a known old value in " + names(edited)
    if missing: return "live", None, "dependent_fields_missing", "no new value for " + names(missing)
    return "live", updates, None, None

def plan(rec, row, a, payload):
    t = rec["fix"]["type"]
    if t == "drop":
        if not a.allow_drop: return "live", None, "drop_disabled", "deletion requires --allow-drop"
        return "live", DROP, None, None
    if t == "relabel": return plan_relabel(rec, row, a)
    if t == "tests": return plan_tests(rec, row, a, payload)
    if t == "question": return plan_question(rec, row, a)
    if t == "answers": return plan_answers(rec, row, a)
    return "live", None, "unsupported_action", "unknown correction type"

# ---------------- checking the candidate copy -----------------
def json_value(v):
    if isinstance(v, np.ndarray): return json_value(v.tolist())
    if isinstance(v, np.generic): return json_value(v.item())
    if isinstance(v, dict): return {k: json_value(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)): return [json_value(x) for x in v]
    if isinstance(v, float) and np.isnan(v): return None
    return v


def json_lines(d):
    """Serialize once, without rounding unrelated floats or inventing missing fields."""
    columns = list(d.columns)
    return [json.dumps({c: json_value(v) for c, v in zip(columns, row) if v is not pd.NA},
                       allow_nan=False, ensure_ascii=False, separators=(",", ":"))
            for row in d.itertuples(index=False, name=None)]


def copy_problems(before, after, dropped, edited):
    """Compare a candidate copy with its source (both json_lines). dropped: source row numbers, edited: {row number: columns}.
    Returns every violation; an empty list means that only the planned rows and columns changed."""
    dropped = set(dropped); kept = [i for i in range(len(before)) if i not in dropped]
    if len(after) != len(kept): return [f"{len(after)} rows instead of {len(kept)}"]
    out = []
    for i, new in zip(kept, after):
        if i in edited:
            x, y = json.loads(before[i]), json.loads(new)
            changed = {c for c in x.keys() | y.keys() if (c in x) != (c in y) or x[c] != y[c]}
            if changed != set(map(str, edited[i])): out.append(f"row {i}: changed {sorted(changed)}, planned {sorted(map(str, edited[i]))}")
        elif new != before[i]: out.append(f"row {i} changed but is not a target")
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--family", required=True); ap.add_argument("--file", required=True)
    ap.add_argument("--records", default=os.path.join(ROOT, "results/errata_records_v3.jsonl"))
    ap.add_argument("--text", help="item text field for content hashing"); ap.add_argument("--id", help="documented id field")
    ap.add_argument("--id-format", default="{}", help="format turning the id field into the record source_id, e.g. 'gsm8k/{}'")
    ap.add_argument("--answer"); ap.add_argument("--entry"); ap.add_argument("--label"); ap.add_argument("--test")
    ap.add_argument("--payload", help="local copy holding the corrected tests (for fix type 'tests')"); ap.add_argument("--payload-id", default="task_id")
    ap.add_argument("--payload-test", default="test"); ap.add_argument("--apply-disputed", action="store_true")
    ap.add_argument("--fix", metavar="OUT.jsonl", help="write a candidate patched copy; records that fail a check are left unpatched and reported as REVIEW")
    ap.add_argument("--json", metavar="REPORT.json", help="write the per-record report (status, decision, reason, written, ...)")
    ap.add_argument("--allow-drop", action="store_true", help="allow explicit drop records with unique matching content")
    a = ap.parse_args()
    validate_paths(ap, a, [a.file, a.records, a.payload])
    if any(c and c in (a.text, a.id) for c in (a.answer, a.test)):
        ap.error("answer and test fields must be separate from text and ID")
    d = read(a.file, a.id).reset_index(drop=True); R, n_wd, n_dis = load_records(a.records, a.family, a.apply_disputed)
    if len({r["id"] for r in R}) != len(R): ap.error("duplicate active record id")
    byhash = {}
    for r in R:
        keys = {r["item"]["content_hash"]}
        if r["fix"]["type"] == "question" and not is_blank(r["fix"].get("new_text")):
            keys.add(h(r["fix"]["new_text"]))  # a rewritten question stays visible to later runs
        for k in keys: byhash.setdefault(k, []).append(r)
    byid = {r["item"]["source_id"]: r for r in R}
    source_counts = Counter(r["item"]["source_id"] for r in R)
    id_counts = Counter(a.id_format.format(v) for v in d[a.id]) if a.id else Counter()
    hits, refused, hash_refused = {}, 0, 0  # record id -> [(row, link evidence, id agreement)], every matching row
    for i, row in d.iterrows():
        named = byid.get(a.id_format.format(row[a.id])) if a.id is not None else None  # the record this row's id stands for
        found, how = [], "content-hash+anchor"
        if a.text and h(row[a.text]) in byhash:
            # round 6: hash links are checked by the record's anchor too (two MBPP tasks share a prompt text, so a hash alone
            # can point to the wrong task); a hash link that fails every candidate's anchor is refused
            found = [x for x in byhash[h(row[a.text])] if anchor_ok(x, row, a) is not False]
            if any(x is named for x in found): found = [named]
            if not found: hash_refused += 1
        if not found and named is not None:
            ok = anchor_ok(named, row, a)
            if ok is False: refused += 1; continue
            found, how = [named], "id+anchor" if ok else "id"
        for x in found: hits.setdefault(x["id"], []).append((int(i), how, None if named is None else "agree" if x is named else "conflict"))
    P = None
    if a.payload:
        pp = read(a.payload, a.payload_id)
        if pp[a.payload_id].astype(str).duplicated().any(): ap.error("duplicate payload id")
        P = dict(zip(pp[a.payload_id].astype(str), pp[a.payload_test]))
    rep, edits = [], []
    for r in R:
        t = r["fix"]["type"]; e = dict(id=r["id"], source_id=r["item"]["source_id"], fix=t, status="absent", reason="absent"); edit = None
        if r["id"] in hits:
            for need, value in (("relabel", a.answer), ("tests", a.test)):
                if t == need and value is None: ap.error(f"{need} records need --{'answer' if t == 'relabel' else 'test'}")
            rows = [x[0] for x in hits[r["id"]]]; plans = [plan(r, d.loc[i], a, P) for i in rows]
            first = next((k for k, p in enumerate(plans) if p[0] == "live"), 0)  # a fixed row must not hide a live duplicate
            (i, how, agreement), (st, edit, why, detail) = hits[r["id"]][first], plans[first]
            if st == "live":  # whatever the action, the target row has to be certain
                doubt = ("ambiguous_target", "matches rows " + names(rows[:10])) if len(rows) > 1 \
                    else ("id_conflict", "the text and the id of this row belong to different records") if agreement == "conflict" \
                    else ("anchor_not_checked", "no anchor confirms the id join; pass --text, --answer, --entry or --label") if how == "id" else None
                if not doubt and how == "id+anchor":
                    doubt = ("unverified_content", "an id and anchor alone cannot authorize an edit")
                if not doubt and a.id and a.id_format.format(d.at[i, a.id]) != r["item"]["source_id"]:
                    doubt = ("id_mismatch", "documented ID points elsewhere")
                if not doubt and a.id and id_counts[r["item"]["source_id"]] != 1:
                    doubt = ("id_mismatch", "documented ID must agree and be unique")
                if not doubt and (not a.text or not isinstance(d.at[i, a.text], str) or is_blank(d.at[i, a.text])):
                    doubt = ("unverified_content", "need non-empty source text")
                if not doubt and source_counts[r["item"]["source_id"]] > 1:
                    doubt = ("conflicting_records", "multiple active instructions for the same item")
                if not doubt and r["item"].get("anchors") and anchor_ok(r, d.loc[i], a) is not True:
                    doubt = ("anchor_not_checked", "cannot verify the declared anchor")
                if doubt: edit, (why, detail) = None, doubt
            e.update(status=st, row=i, link=how, id_agreement=agreement, reason=why or (st if st == "carried" else None), detail=detail)
        rep.append(e); edits.append(edit)
    claims = Counter(e["row"] for e in rep if e["status"] == "live")
    for k, e in enumerate(rep):
        if e["status"] == "live" and claims[e["row"]] > 1 and e["reason"] != "ambiguous_target":
            edits[k] = None; e.update(reason="conflicting_records", detail=f"{claims[e['row']]} live records claim this row")
        decision = "SKIP" if e["status"] != "live" else "REVIEW" if e["reason"] or not edits[k] else "AUTO"
        if decision != "AUTO": edits[k] = None
        e.update(decision=decision, action=patch_action(decision), written=bool(a.fix) and edits[k] is not None,
                 policy="active+disputed" if a.apply_disputed else "active")
    Rp = pd.DataFrame(rep, columns=["id", "source_id", "fix", "status", "row", "link", "id_agreement", "decision", "action", "reason", "detail", "written", "policy"])
    live = int((Rp.status == "live").sum()); n = Counter(Rp.decision)
    print(f"errata-lint[{a.family}]: {len(d)} rows; {len(R)} active records ({n_wd} withdrawn ignored, {n_dis} disputed); "
          f"{int((Rp.status != 'absent').sum())} linked ({refused} id joins and {hash_refused} hash links refused by the anchor check)")
    print(Rp.groupby(["fix", "status"]).size().unstack(fill_value=0).to_string())
    print(f"decisions: {n['AUTO']} AUTO, {n['REVIEW']} REVIEW, {n['SKIP']} SKIP")
    flagged = Rp[(Rp.decision == "REVIEW") | (Rp.reason == "dependent_fields_unverified")]
    for x in flagged.head(5).itertuples(): print(f"   check {x.source_id}, row {int(x.row)}: {x.reason} ({x.detail})")
    if len(flagged) > 5: print(f"   ... and {len(flagged) - 5} more (see --json)")
    if a.fix:
        out = d.copy(); changed = {}; drop = []
        for e, edit in zip(rep, edits):
            if edit is None: continue
            if isinstance(edit, str): drop.append(e["row"]); continue
            for c, v in edit.items():
                if out[c].dtype != object: out[c] = out[c].astype(object)  # a new value must not recast the other rows
                out.at[e["row"], c] = v
            changed[e["row"]] = list(edit)
        lines = json_lines(out.drop(index=drop))
        bad = copy_problems(json_lines(d), lines, drop, changed)
        if bad: ap.exit(2, "errata-lint: final check failed, no copy written\n  " + "\n  ".join(bad[:10]) + "\n")
        write_candidate(a.fix, lines)
        unpatch = [e["source_id"] for e, edit in zip(rep, edits) if e["status"] == "live" and edit is None]
        print(f"wrote candidate patched copy to {a.fix} ({len(changed)} items changed, {len(drop)} dropped, {len(unpatch)} unpatchable"
              + (f": {', '.join(unpatch[:5])}{', ...' if len(unpatch) > 5 else ''})" if unpatch else ")"))
    if a.json: Rp.to_json(a.json, orient="records", indent=1)
    sys.exit(1 if live else 0)

if __name__ == "__main__":
    main()
