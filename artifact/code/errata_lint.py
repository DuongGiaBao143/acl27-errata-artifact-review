#!/usr/bin/env python
"""errata-lint: report which known MMLU errata (MMLU-Redux 2.0 + Platinum) are not forwarded in a dataset copy.

Examples
  python code/errata_lint.py --hf cais/mmlu --config all --split test
  python code/errata_lint.py --file parallel.parquet --translated --json report.json --fix candidate.jsonl
  python code/errata_lint.py --file custom.parquet --check-format --answer-column ans
  python code/errata_lint.py --file data/copies/openai__MMMLU.parquet --where config=ZH-CN --embed
  python code/errata_lint.py --hf OWNER/DATASET --config all --split test --fix candidate.jsonl
  python code/errata_lint.py --file data/copies/TIGER-Lab__MMLU-Pro.parquet --joint-only --fix-mode relabel --fix pro_candidate.jsonl
Errata come from patch records (results/errata_records.jsonl, schema errata-patch/2); each record's content hash is checked
against the source item before use. --upheld-after-tiebreak applies a relabel only if its record carries
adjudication.verdict == "upheld". --joint-only needs a CSV with columns uid,haiku,codex (--adjudication PATH).

Inspect a translated copy with the default threshold (0.62) and full inventory (373 requests)
  python code/errata_lint.py --file COPY --embed --json report.json
The full inventory contains 100 relabels and 273 drops. --joint-only selects 68 relabels and all 273 drops.
Use --tau 0.65 to inspect links under the separate frozen threshold. Thresholds only affect retrieval.
Agreement with the automated reference cannot establish that the translation preserves the original meaning.

Without --fix the tool only reports. --fix writes a separate candidate copy. Only structurally
verified relabels may be written. MMLU drop requests never delete rows.
--translated uses Harrier proposals with a MEXMA veto at 0.55. When MEXMA
proposes a different row or replacement option, the writer abstains. No MEXMA
proposal leaves the Harrier proposal subject to the usual file and content checks.
--bge-only uses the separate BGE-M3 matching baseline instead.
Translation mode exits 1 on a live finding or an abstention.
--json has one entry per requested erratum:
  link, score    retrieval stage and score, independent of patch authorization
  matcher        translation matcher, if enabled
  veto           agree, conflict, unopposed or no_proposal when using Harrier
  mexma_proposal proposed (row, new option) from MEXMA, if any
  candidate      (row, new option) after the veto, before file and confidence checks
  id_row         row for the documented id (--id, or sample_id if present)
  id_agreement   agree, row_conflict, option_conflict, id_missing, id_duplicate or null
  evidence       item cosine and margins, plus affected option scores when checked
  content_proposal   target row and mapped old and new option positions, zero-based
  action         PATCH, ABSTAIN or UNCHANGED. Check translated edits before use.
  decision       corresponding legacy labels AUTO, REVIEW or SKIP
  reason         why an edit was withheld. written means the edit reached the candidate file.
The source ledger supplies proposed keys. The checks cannot establish their factual validity.

Field auto-detection: question in {question, Question, instruction, input}; options in {choices, options}
or {A..D}/{option_a..option_d}/{Choice_0..3}; answer as int index or letter in {answer, Answer, label, answer_index}.
The column flags override detection and preserve the original column names. The writer updates
recognized and explicitly declared answer columns together. --check-format only inspects the input schema.
Exit code: 0 if every linked erratum is forwarded or removed, 1 otherwise (usable in CI), 2 on a usage error or a failed check."""
import os, sys, csv, json, argparse
from collections import Counter
from dataclasses import dataclass
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lineage as LN
import errata_veto as veto
from errata_lint_x import (copy_problems, is_blank, json_lines, validate_paths, read,
                           write_candidate, patch_action)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = "ABCDEFGHIJ"
LABELS = {"corrected", "original", "neither"}  # adjudicator votes accepted by --joint-only
ANSWER_COLS = ["answer_index", "answer_idx", "answer", "Answer", "label"]  # the first one present is read; a relabel updates all
ANSWER_FIELDS = (*ANSWER_COLS, "answer_letter")
DEPENDENT_FIELDS = ("correct_answer", "target", "gold", "answer_text", "correct_answers", "json")
VERBATIM = ("exact", "norm")  # match stages where question and option set are identical up to normalisation

QUESTION_FIELDS = ["question", "Question", "instruction", "input", "question_ru"]
OPTION_FIELDS = (list("ABCD"), [f"option_{x}" for x in "abcd"], [f"Choice_{i}" for i in range(4)])


@dataclass(frozen=True)
class ColumnMap:
    question: str
    options: str | tuple[str, ...]
    answers: tuple[str, ...]


def resolve_columns(df, *, question=None, choices=None, options=None, answers=None):
    available = list(df.columns)

    def pick(explicit, aliases, flag):
        name = explicit if explicit is not None else next((c for c in aliases if c in df), None)
        if name not in df:
            raise ValueError(f"no recognized column for {flag} ({name!r}); available columns: {available}")
        return name

    question = pick(question, QUESTION_FIELDS, "--question-column")
    if choices is not None:
        options = pick(choices, (), "--choices-column")
    elif options is None:
        options = next((c for c in ("choices", "options") if c in df), None)
        if options is None:
            options = next((group for group in OPTION_FIELDS if all(c in df for c in group)), None)
    if options is None:
        raise ValueError(f"no recognized choices; use --choices-column or --option-columns; available columns: {available}")
    if not isinstance(options, str):
        options = tuple(options)
        if not 2 <= len(options) <= len(L) or len(set(options)) != len(options):
            raise ValueError("--option-columns requires 2 to 10 distinct columns in choice order")
        for c in options:
            pick(c, (), "--option-columns")
    answers = (pick(None, ANSWER_COLS, "--answer-column"),) if answers is None else tuple(
        pick(c, (), "--answer-column") for c in answers)
    mapped_answers = tuple(dict.fromkeys((*answers, *(c for c in ANSWER_FIELDS if c in df))))
    content_fields = (question, *((options,) if isinstance(options, str) else options))
    if len(set(content_fields)) != len(content_fields) or set(content_fields) & set(mapped_answers):
        raise ValueError("question, options and answer columns must be distinct")
    return ColumnMap(question, options, mapped_answers)


def detect(df, columns=None):
    columns = columns or resolve_columns(df)
    if isinstance(columns.options, str):
        raw_options = df[columns.options]
        if not raw_options.map(lambda value: isinstance(value, (list, tuple, np.ndarray))).all():
            raise ValueError(f"choices column {columns.options!r} must contain a list per row; "
                             "for separate choice columns use --option-columns")
        ch = raw_options.map(list)
    else:
        ch = df[list(columns.options)].values.tolist()

    def to_i(x):
        if isinstance(x, (bool, np.bool_)): return None
        if isinstance(x, (int, np.integer)): return int(x)
        x = str(x).strip(); return L.index(x) if len(x) == 1 and x in L else (int(x) if x.isdecimal() else None)
    subj = df["subject"] if "subject" in df.columns else (df["Subject"] if "Subject" in df.columns else None)
    out = pd.DataFrame({"question": df[columns.question].astype(str).values, "choices": list(ch),
                        "answer_idx": df[columns.answers[0]].map(to_i).values})
    out["subject"] = subj.values if subj is not None else None
    return out


def format_errors(raw, detected, columns):
    """Count unsupported rows without running the matcher or reading the correction ledger."""
    errors = Counter()
    for i, (question, choices, key) in enumerate(
            zip(raw[columns.question], detected.choices, detected.answer_idx, strict=True)):
        if not isinstance(question, str) or not question.strip():
            errors["missing or non-text question"] += 1
        if not 2 <= len(choices) <= len(L) or any(not isinstance(v, str) or not v.strip() for v in choices):
            errors["expected 2 to 10 nonempty text choices"] += 1
        if pd.isna(key) or not 0 <= key < len(choices):
            errors["expected one answer letter or zero-based index in range"] += 1
        for column in columns.answers:
            value = raw[column].iat[i]
            if ambiguous_answer_encoding(column, value, choices):
                errors[f"ambiguous answer encoding in {column!r}"] += 1
            elif column != columns.answers[0] and not is_blank(value) and not any(
                    restate(value, j, j, choices) is not None for j in range(len(choices))):
                errors[f"invalid secondary answer in {column!r}"] += 1
    return errors


def load(a):
    if a.hf:
        from datasets import load_dataset
        df = load_dataset(a.hf, a.config, split=a.split).to_pandas()
    else:
        extra_text = [c for c in (a.question_column, *(a.option_columns or ())) if c is not None]
        split_choice_fields = [c for group in OPTION_FIELDS for c in group]
        df = read(a.file, a.id, text_columns=[*QUESTION_FIELDS, *split_choice_fields, *extra_text])
    for w in a.where or []:
        k, v = w.split("="); df = df[df[k].astype(str) == v]
    return df.reset_index(drop=True)

def joint_uids(path):
    """uids that both adjudicators marked "corrected" in a CSV with columns uid, haiku, codex (other columns are ignored).
    Raises ValueError on anything incomplete or ambiguous."""
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = [r for r in csv.reader(stream, strict=True) if r]
    if len(rows) < 2: raise ValueError("no adjudication rows")
    head = rows[0]
    for name in ("uid", "haiku", "codex"):
        if head.count(name) != 1: raise ValueError(f"expected exactly one '{name}' column, found {head.count(name)}")
    seen, joint = set(), set()
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(head): raise ValueError(f"row {n} has {len(row)} fields, expected {len(head)}")
        r = dict(zip(head, row))
        if not r["uid"].strip(): raise ValueError(f"row {n} has an empty uid")
        if r["uid"] in seen: raise ValueError(f"duplicate uid '{r['uid']}'")
        seen.add(r["uid"])
        for name in ("haiku", "codex"):
            if r[name] not in LABELS: raise ValueError(f"row {n}: {name} must be one of {sorted(LABELS)}, got '{r[name]}'")
        if r["haiku"] == r["codex"] == "corrected": joint.add(r["uid"])
    return joint

def records(path, can, upheld_only, joint=None):
    """Read errata patch records (schema errata-patch/2, results/errata_records.jsonl) and check each content hash against the
    canonical item, so a record never patches an item whose text differs from the one the correction was made on."""
    R = read(path)
    c = can.set_index("uid")
    if not c.index.is_unique: raise ValueError("duplicate canonical ID")
    if not len(R): R = pd.DataFrame(columns=["source_id", "content_hash", "error_type", "fix", "key"])
    if "key" not in R: R["key"] = None
    # Check before policy selection, so filtering cannot conceal a competing instruction.
    duplicate = R.source_id.duplicated(keep=False)
    for rec in R.to_dict("records"):
        uid = rec["source_id"]
        if uid not in c.index: raise ValueError(f"unknown source id {uid}")
        choices = list(c.at[uid, "choices"])
        if LN.norm_key(c.at[uid, "question"], choices) != rec["content_hash"]:
            raise ValueError(f"source hash mismatch for {uid}")
        old, new = c.at[uid, "answer"], rec.get("key")
        if (isinstance(old, (bool, np.bool_)) or not isinstance(old, (int, np.integer))
                or not 0 <= old < len(choices)):
            raise ValueError(f"invalid canonical key for {uid}")
        if rec["fix"] not in ("drop", "relabel"): raise ValueError(f"invalid action for {uid}")
        if isinstance(rec.get("published_key"), bool) or rec.get("published_key", old) != old: raise ValueError(f"published key mismatch for {uid}")
        if rec["fix"] == "relabel":
            if type(new) is not int or not 0 <= new < len(choices) or new == old:
                raise ValueError(f"invalid replacement for {uid}")
            if rec.get("key_text", choices[new]) != choices[new]:
                raise ValueError(f"replacement text mismatch for {uid}")
    R["conflict"] = duplicate
    n_before = len(R)
    if upheld_only:  # a relabel is applied only with an explicit "upheld" verdict; a missing or malformed one excludes it
        v = R["adjudication"] if "adjudication" in R.columns else pd.Series(None, index=R.index, dtype=object)
        upheld = v.map(lambda d: isinstance(d, dict) and d.get("verdict") == "upheld").astype(bool)
        R = R[(R.fix != "relabel") | upheld]
    if joint is not None:
        R = R[(R.fix != "relabel") | R.source_id.astype(str).isin(joint)]
    if len(R) < n_before: print(f"note: {n_before - len(R)} relabel records excluded by the selection policy")
    return pd.DataFrame({"conflict": R.conflict.values, "uid": R.source_id.values, "error_type": R.error_type.values, "fix_action": R.fix.values,
                         "fixed_answer": R.key.values, "answer": [int(c.at[u, "answer"]) for u in R.source_id]})

def restate(v, old, new, choices):
    """v names option old as an index, letter, digit string or option text: the same for option new. None if v names another option."""
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (str, int, np.integer)): return None
    if isinstance(v, (int, np.integer)): return new if v == old else None
    s = str(v).strip()
    if len(s) == 1 and s in L: return L[new] if L.index(s) == old else None
    if s.isdecimal(): return str(new).zfill(len(s)) if int(s) == old else None
    return str(choices[new]) if s == choices[old] else None


def ambiguous_answer_encoding(column, value, choices):
    if column in ("answer_index", "answer_idx", "answer_letter") or not isinstance(value, str):
        return False
    token = value.strip()
    return token in choices and (token.isdecimal() or (len(token) == 1 and token in L))


def answer_edit(row, old, new, choices, answer_columns=ANSWER_FIELDS):
    """Edit that moves every answer column of a row from option old to option new: ({column: value}, [columns naming neither])."""
    edit, odd = {}, []
    for c in answer_columns:
        if c not in row.index or is_blank(row[c]) or restate(row[c], new, new, choices) is not None: continue
        v = restate(row[c], old, new, choices)
        if v is None: odd.append(c)
        else: edit[c] = v
    return edit, odd

def unique_keys(frame):
    # Count before the greedy matcher claims a row. A one-to-one assignment
    # cannot certify a one-to-one correspondence in the presence of duplicates.
    return Counter(LN.norm_key(r.question, r.choices) for r in frame.itertuples())


def proposed_options(links, records, target):
    """V1 only proposes replacing a key still present on the linked row."""
    relabels = {r.uid: r for r in records.itertuples() if r.fix_action == "relabel" and not r.conflict}
    out = {}
    for link in links.itertuples():
        rec = relabels.get(link.sid)
        if rec is None:
            continue
        key = target.at[link.tid, "answer_idx"]
        if LN.map_answer(link.perm, key) != rec.answer:
            continue
        after = link.perm[int(rec.fixed_answer)]
        if after is not None and after >= 0:
            out[link.sid] = (int(link.tid), int(after))
    return out


# Retrieval can be exploratory. Write authorization has separate, fixed floors.
MIN_WRITE_SCORE = 0.62
MIN_ITEM_COSINE = 0.55
MIN_OPTION_COSINE = 0.50
MIN_MARGIN = 0.05


def lead(scores, index):
    """Signed distance from this candidate to the best alternative."""
    if len(scores) < 2:
        return None
    return float(scores[index] - max(scores[:index].max(initial=-np.inf),
                                     scores[index + 1:].max(initial=-np.inf)))


def item_evidence(src, tgt, links, encoder):
    """Compare against all competitors, including those claimed by earlier matches."""
    pairs = [(r.sid, int(r.tid)) for r in links.itertuples() if r.stage == "embed"]
    if not pairs:
        return {}
    def vectors(frame):
        return LN.embed([LN.item_text(r.question, r.choices) for r in frame.itertuples()],
                        encoder)
    left, right = vectors(src), vectors(tgt)
    indices = dict(zip(src.sid, range(len(src))))
    result = {}
    for start in range(0, len(pairs), 64):
        batch = pairs[start:start + 64]
        ii = [indices[u] for u, _ in batch]
        jj = [j for _, j in batch]
        forward = left[ii] @ right.T
        backward = right[jj] @ left.T
        for k, (uid, j) in enumerate(batch):
            result[uid] = dict(cosine=float(forward[k, j]), forward_gap=lead(forward[k], j),
                               reverse_gap=lead(backward[k], ii[k]))
    return result


def embedding_block(r, choices, options, evidence, encoder):
    floor = veto.DEFAULT_TAU if encoder == "harrier" else MIN_WRITE_SCORE
    if not evidence or not np.isfinite(r.score) or r.score < floor:
        return "weak_match"
    # Allow the immediate floating-point predecessor at the inclusive boundary.
    if not np.isfinite(evidence["cosine"]) or evidence["cosine"] < np.nextafter(MIN_ITEM_COSINE, -np.inf):
        return "weak_item"
    for name in ("forward_gap", "reverse_gap"):
        gap = evidence[name]
        if gap is not None and (not np.isfinite(gap) or gap < MIN_MARGIN):
            return "ambiguous_" + name
    vectors = LN.embed(list(choices) + list(options), encoder)
    sims = vectors[:len(choices)] @ vectors[len(choices):].T
    for label, i in (("old", int(r.answer)), ("new", int(r.fixed_answer))):
        j = r.perm[i]
        if choices[i] == options[j]:
            evidence[label] = dict(literal=True)
            continue
        score = float(sims[i, j])
        gaps = [lead(sims[i], j), lead(sims[:, j], i)]
        evidence[label] = dict(cosine=score, forward_gap=gaps[0], reverse_gap=gaps[1])
        if not np.isfinite(score) or score < MIN_OPTION_COSINE:
            return "weak_option"
        if any(g is None or not np.isfinite(g) or g < MIN_MARGIN for g in gaps):
            return "ambiguous_option_alignment"
    return None


def relabel_block(r, source, target, row, sources, targets, evidence, encoder, answer_columns=ANSWER_FIELDS):
    """Only textual evidence can authorize a correspondence."""
    if r.conflict: return "conflicting_records"
    if r.stage not in VERBATIM and evidence is None: return "unconfirmed_match"
    choices, options = list(source.choices), target.choices
    if not all(isinstance(x, str) and x.strip() for x in [source.question, *choices, *options]):
        return "invalid_content"
    if len(choices) != len(options) or len(choices) > len(L): return "option_conflict"
    if len({LN.norm(c) for c in choices}) != len(choices): return "ambiguous_options"
    if len({LN.norm(c) for c in options}) != len(options): return "ambiguous_options"
    if r.stage == "embed":
        # Even agreement cannot override a structural failure.
        if sorted(r.perm) != list(range(len(options))): return "incomplete_permutation"
        if any(c in options and options[r.perm[i]] != c for i, c in enumerate(choices)): return "option_conflict"
    else:
        if target.question != source.question or sorted(choices) != sorted(options): return "content_mismatch"
        if list(r.perm) != [options.index(c) for c in choices]: return "option_conflict"
    key = LN.norm_key(source.question, choices)
    if sources[key] != 1: return "ambiguous_source"
    if targets[LN.norm_key(target.question, options)] != 1: return "ambiguous_target"
    # Check every representation present, including alternate question/option columns.
    for name in QUESTION_FIELDS:
        if name in row and (not isinstance(row[name], str) or row[name] != target.question):
            return "question_conflict"
    for name in ("choices", "options"):
        if name in row and (not isinstance(row[name], (list, tuple, np.ndarray)) or list(row[name]) != options):
            return "option_conflict"
    for cols in OPTION_FIELDS:
        if any(c in row for c in cols) and [row.get(c) for c in cols] != options:
            return "option_conflict"
    for name in DEPENDENT_FIELDS:
        if name not in answer_columns and name in row and not is_blank(row[name]):
            return "dependent_fields_unverified"
    old = r.perm[int(r.answer)]
    for name in answer_columns:
        if name not in row or is_blank(row[name]): continue
        if ambiguous_answer_encoding(name, row[name], options):
            return "ambiguous_answer_encoding"
        if restate(row[name], old, old, options) is None:
            return "answer_columns_disagree"
    if r.stage == "embed": return embedding_block(r, choices, options, evidence, encoder)
    return None


def documented_rows(raw, field):
    """{erratum uid: [rows]} from a documented id column, such as Global-MMLU's sample_id 'virology/test/3' for virology/3."""
    rows = {}
    for i, v in enumerate(raw[field]): rows.setdefault(str(v).replace("/test/", "/"), []).append(i)
    return rows

def compare_id(r, id_rows, translated=False):
    """(row the documented id gives, id_agreement) for one merged erratum and link."""
    if id_rows is None: return None, None
    rows = id_rows.get(r.uid, [])
    if len(rows) != 1: return None, "id_duplicate" if rows else "id_missing"
    if pd.isna(r.tid): return rows[0], None
    if rows[0] != int(r.tid): return rows[0], "row_conflict"
    used = [int(r.answer)] + ([int(r.fixed_answer)] if r.fix_action == "relabel" else [])
    moved = (translated or r.stage not in VERBATIM) and any(r.perm[k] != k for k in used)
    return rows[0], "option_conflict" if moved else "agree"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hf"); ap.add_argument("--config"); ap.add_argument("--split", default="test")
    ap.add_argument("--file"); ap.add_argument("--where", action="append")
    ap.add_argument("--check-format", action="store_true", help="show the detected input mapping and validate keys without matching or writing")
    ap.add_argument("--question-column", help="column containing question text")
    choices = ap.add_mutually_exclusive_group()
    choices.add_argument("--choices-column", help="column containing a list of choices")
    choices.add_argument("--option-columns", nargs="+", metavar="COLUMN", help="choice columns in their original order")
    ap.add_argument("--answer-column", action="append", help="column containing a single letter or zero-based key; repeat for additional key columns")
    ap.add_argument("--translated", action="store_true", help="verify translated matches using question and option content only")
    ap.add_argument("--bge-only", action="store_true", help="use BGE-M3 alone for translated matching")
    ap.add_argument("--mexma-path", help="local pinned MEXMA directory for offline translation checks")
    ap.add_argument("--harrier-path", help="local pinned Harrier directory for offline translation checks")
    ap.add_argument("--canonical-order", action="store_true", help="deprecated, ignored; row order never determines a match")
    ap.add_argument("--embed", action="store_true", help="enable cross-lingual embedding matching (bge-m3)")
    ap.add_argument("--tau", type=float,
                    help=f"minimum embedding score (Harrier and MEXMA {veto.DEFAULT_TAU}, BGE-M3 {LN.DEFAULT['tau']})")
    ap.add_argument("--id", help="documented id column naming the source item, e.g. virology/3 or virology/test/3 (default: sample_id if present); "
                                 "report diagnostics only, never used to select or authorize edits")
    ap.add_argument("--fix", metavar="OUT.jsonl", help="write only verified relabels to a separate candidate copy")
    ap.add_argument("--json", metavar="REPORT.json", help="write the per-erratum report (match stage, id agreement, decision, tau, policy, ...)")
    ap.add_argument("--records", default=os.path.join(ROOT, "results/errata_records.jsonl"), help="errata patch records (jsonl)")
    policy = ap.add_mutually_exclusive_group()
    policy.add_argument("--joint-only", action="store_true", help="primary policy: relabel only the 68 keys supported by both LLMs (68 relabels + 273 drops = 341 requests; "
                                                                  "without a policy flag 100 + 273 = 373)")
    policy.add_argument("--upheld-after-tiebreak", action="store_true", help="sensitivity policy: include the 68 jointly supported keys and 11 additional keys supported after tie-breaking")
    ap.add_argument("--adjudication", help="CSV with columns uid,haiku,codex for --joint-only (default: results/adjudication.csv)")
    ap.add_argument("--fix-mode", default="clean", choices=["clean", "relabel"],
                    help="clean: report drop requests as abstentions, relabel: skip them. Neither mode deletes rows")
    a = ap.parse_args()
    if a.check_format and (a.fix or a.json):
        ap.error("--check-format prints to stdout and cannot be combined with --fix or --json")
    if bool(a.file) == bool(a.hf):
        ap.error("provide one input with --file or --hf")
    if a.canonical_order:
        print("warning: --canonical-order is deprecated and ignored", file=sys.stderr)
    if a.bge_only and not a.translated:
        ap.error("--bge-only requires --translated")
    use_veto = a.translated and not a.bge_only
    if (a.mexma_path or a.harrier_path) and not use_veto:
        ap.error("--mexma-path and --harrier-path require --translated without --bge-only")
    encoder = "harrier" if use_veto else LN.DEFAULT["encoder"]
    if a.tau is None:
        a.tau = veto.DEFAULT_TAU if use_veto else LN.DEFAULT["tau"]
    if a.translated: a.embed = True
    if a.adjudication is not None and not a.joint_only: ap.error("--adjudication requires --joint-only")
    if not 0 <= a.tau <= 1: ap.error("--tau must be between 0 and 1")
    if a.joint_only and not a.adjudication: a.adjudication = os.path.join(ROOT, "results/adjudication.csv")
    validate_paths(ap, a, [a.file, a.records, a.adjudication, os.path.join(ROOT, "data/items/canonical.parquet")])
    joint = None
    if a.joint_only and not a.check_format:
        try: joint = joint_uids(a.adjudication)
        except (OSError, ValueError, csv.Error) as e: ap.error(f"cannot use adjudication file '{a.adjudication}': {e}")
    try:
        raw = load(a)
        columns = resolve_columns(raw, question=a.question_column, choices=a.choices_column,
                                  options=a.option_columns, answers=a.answer_column)
        d = detect(raw, columns)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        ap.error(f"cannot read input format: {exc}")
    if a.id is not None and a.id not in raw.columns: ap.error(f"--id {a.id}: no such column in {list(raw.columns)}")
    content_columns = (columns.options,) if isinstance(columns.options, str) else columns.options
    unassigned = [c for c in raw if c.casefold() in {"ans", "answers", "answer_key", "gold_answer"}
                  and c not in (columns.question, *content_columns, *columns.answers)]
    if unassigned:
        if a.fix and not a.answer_column:
            ap.error(f"unmapped answer-like columns {unassigned}; specify the grader's key with --answer-column "
                     "and repeat it for any other key columns")
        print(f"warning: answer-like columns left unchanged: {unassigned}; "
              "use --answer-column if they contain a grader key", file=sys.stderr)
    if a.check_format:
        errors = format_errors(raw, d, columns)
        print(json.dumps({"rows": len(raw), "question": columns.question, "options": columns.options,
                          "primary_answer": columns.answers[0], "answer_columns": columns.answers,
                          "primary_key_encoding": "letter or zero-based index",
                          "unmapped_answer_like_columns": unassigned, "row_issues": dict(errors)}, ensure_ascii=False))
        invalid_key = "expected one answer letter or zero-based index in range"
        if len(raw) and errors[invalid_key] == len(raw):
            ap.error(f"no usable keys in {columns.answers[0]!r}; {invalid_key}")
        return
    if use_veto:
        LN.configure_translation(a.harrier_path, a.mexma_path)
    id_field = a.id or ("sample_id" if "sample_id" in raw.columns else None)
    id_rows = documented_rows(raw, id_field) if id_field else None
    can = pd.read_parquet(os.path.join(ROOT, "data/items/canonical.parquet"))
    try:
        er = records(a.records, can, a.upheld_after_tiebreak, joint)
    except (KeyError, TypeError, ValueError) as exc:
        ap.error(f"invalid correction ledger: {exc}")
    canonical = can.set_index("uid")
    sources, targets = unique_keys(can), unique_keys(d)
    src = can.rename(columns={"uid": "sid"})[["sid", "question", "choices"]]  # full set: siblings claim own rows
    tgt = d.assign(tid=d.index)[["tid", "question", "choices"]]
    # The full candidate pool is available even for copies without subject labels.
    cfg = dict(use_embed=a.embed, mh_question_only=True, use_block=False)
    if encoder != LN.DEFAULT["encoder"]:
        cfg["encoder"] = encoder
    if a.bge_only:
        cfg["use_minhash"] = False
    if a.tau != LN.DEFAULT["tau"]: cfg["tau"] = a.tau
    # Match the entire copy independently for each encoder. Filtering the source
    # to just the relabel requests would change the one-to-one assignment.
    other = {}
    try:
        if use_veto:
            try:
                mexma = LN.link(src, tgt, dict(cfg, encoder="mexma"))
                other = proposed_options(mexma, er, d)
            finally:
                LN.release_encoder("mexma")
        lk = LN.link(src, tgt, cfg)
        lk = lk[lk.sid.isin(set(er.uid))]
        evidence = item_evidence(src, tgt, lk, encoder) if a.translated else {}
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        ap.error(f"retrieval failed, no output written ({exc})")
    m = er.merge(lk.rename(columns={"sid": "uid"}), on="uid", how="left")
    claims = Counter(m.tid.dropna())
    policy_name = "joint-only" if a.joint_only else "upheld-after-tiebreak" if a.upheld_after_tiebreak else "full"
    n_fix = er.fix_action.value_counts()
    print(f"policy {policy_name}: {len(er)} requests ({n_fix.get('relabel', 0)} relabel, {n_fix.get('drop', 0)} drop); "
          + (f"primary embedding matches need a score of at least {a.tau}" if a.embed else "embedding matching off"))
    if a.translated:
        print("Translation matching uses question and choice content only. Metadata is diagnostic.")
    elif a.embed:
        print("Embedding matches are diagnostic only. Even a matching key can hide a wrong-row deletion.")
    rep, edits = [], []
    matcher = "harrier_mexma_veto" if use_veto else "bge-m3" if a.bge_only else None
    for r in m.itertuples():
        edit, blocked, stage = None, None, r.stage if isinstance(r.stage, str) else None
        proposal = None
        proof = evidence.get(r.uid)
        if pd.isna(r.tid):
            st = "absent"; mapped = None
        else:
            tid = int(r.tid); mapped = LN.map_answer(r.perm, d.at[tid, "answer_idx"])
            if r.fix_action == "relabel":
                st = "forwarded" if mapped == r.fixed_answer else ("UNFORWARDED" if mapped == r.answer else "changed")
                old, new = r.perm[int(r.answer)], r.perm[int(r.fixed_answer)]  # copy option index of the published and corrected options
                if st != "changed" and old is not None and old >= 0:
                    if new is None or new < 0: blocked = "corrected_option_missing"  # corrected option does not exist in this copy
                    else:
                        edit, odd = answer_edit(raw.loc[tid], old, new, d.at[tid, "choices"], columns.answers)
                        if edit: st = "UNFORWARDED"  # also when only a secondary answer column kept the published key
                        if odd: edit, blocked = None, "answer_columns_disagree"
            else:
                st = "UNFORWARDED" if mapped == r.answer else "changed"
                if st == "UNFORWARDED": blocked = "no_single_replacement"
        if stage is not None and r.fix_action == "relabel" and mapped == r.answer and new is not None and new >= 0:
            proposal = (tid, int(old), int(new))
        vote, candidate = None, None
        if use_veto and r.fix_action == "relabel":
            writer = (proposal[0], proposal[2]) if proposal and not r.conflict else None
            candidate, vote = veto.decide(writer, other.get(r.uid))
            if vote == "conflict":
                blocked = "mexma_veto"
            elif not writer and edit and not blocked:
                blocked = "no_writer_proposal"
        if a.translated and st == "absent" and r.fix_action == "relabel":
            decision, reason = "REVIEW", "no_content_match"
        elif st == "UNFORWARDED" and r.fix_action == "drop" and a.fix_mode == "relabel": decision, reason = "SKIP", "outside_fix_mode"
        elif st == "UNFORWARDED":
            if r.conflict or claims[tid] > 1: blocked = "conflicting_records"
            if not blocked:
                blocked = relabel_block(r, canonical.loc[r.uid], d.loc[tid], raw.loc[tid], sources, targets,
                                        proof, encoder, columns.answers)
            reason = blocked or (None if edit else "no_verified_edit")
            decision = "REVIEW" if reason else "AUTO"
        else: decision, reason = "SKIP", st
        if decision != "AUTO": edit = None
        # Metadata is inspected only after the decision is final.
        id_row, agreement = compare_id(r, id_rows, a.translated)
        rep.append(dict(matcher=matcher, veto=vote, mexma_proposal=other.get(r.uid), candidate=candidate,
                        evidence=proof, content_proposal=proposal,
                        permutation=list(r.perm) if a.translated and stage is not None else None,
                        uid=r.uid, error_type=r.error_type, fix=r.fix_action, row=None if pd.isna(r.tid) else int(r.tid),
                        link=stage, copy_label=mapped, orig_label=int(r.answer),
                        fixed_label=None if pd.isna(r.fixed_answer) else int(r.fixed_answer), status=st, score=None if stage is None else float(r.score),
                        id_row=id_row, id_agreement=agreement, decision=decision, action=patch_action(decision), reason=reason, written=bool(a.fix) and edit is not None,
                        tau=a.tau if a.embed else None, policy=policy_name))
        edits.append((edit, new) if edit is not None else None)
    R = pd.DataFrame(rep, columns=["uid", "error_type", "fix", "row", "link", "copy_label", "orig_label", "fixed_label", "status", "score",
                                   "id_row", "id_agreement", "decision", "action", "reason", "written", "tau", "policy", "matcher", "veto", "mexma_proposal", "candidate", "evidence", "content_proposal", "permutation"])
    for column in ("row", "id_row"):
        R[column] = R[column].astype("Int64")
    n_link = int((R.status != "absent").sum()); n_un = int((R.status == "UNFORWARDED").sum())
    print(f"errata-lint: {len(d)} items scanned; {n_link}/{len(R)} known errata found in this copy")
    if n_link: print(R[R.status != "absent"].groupby(["error_type", "status"]).size().unstack(fill_value=0).to_string())
    print(f"=> {n_un} known errata are live (unforwarded); {int((R.status=='forwarded').sum())} forwarded; "
          f"{int((R.status=='changed').sum())} changed; {len(R)-n_link} absent")
    for r in R[R.status == "UNFORWARDED"].head(5).itertuples():
        print(f"   e.g. row {int(r.row)}: {r.uid} [{r.error_type}] label={L[int(r.copy_label)]}" + (f" (fix: {L[int(r.fixed_label)]})" if not pd.isna(r.fixed_label) else " (no single key: unchanged)"))
    n = R.decision.value_counts(); why = R[R.decision == "REVIEW"].reason.value_counts()
    print(f"decisions: {n.get('AUTO', 0)} AUTO, {n.get('REVIEW', 0)} REVIEW, {n.get('SKIP', 0)} SKIP"
          + (" (review: " + ", ".join(f"{v} {k}" for k, v in why.items()) + ")" if len(why) else ""))
    if a.fix:
        out = raw.copy(); drop = []; changed = {}
        for e, plan in zip(rep, edits):
            if plan is None: continue
            edit, expected = plan
            if e["decision"] != "AUTO" or not isinstance(edit, dict): ap.error("unauthorized patch")
            for c, v in edit.items(): out.at[e["row"], c] = v
            changed[e["row"]] = list(edit)
            for c in edit:
                value = out.at[e["row"], c]
                if restate(value, expected, expected, d.at[e["row"], "choices"]) is None:
                    ap.error("replacement failed readback")
        lines = json_lines(out)
        bad = copy_problems(json_lines(raw), lines, drop, changed)
        if bad: ap.exit(2, "errata-lint: final check failed, no copy written\n  " + "\n  ".join(bad[:10]) + "\n")
        write_candidate(a.fix, lines)
        unpatchable = [e["uid"] for e, edit in zip(rep, edits) if e["fix"] == "relabel" and e["status"] == "UNFORWARDED" and edit is None]
        print(f"wrote candidate patched copy to {a.fix} ({len(changed)} keys changed, {len(drop)} items dropped, {len(unpatchable)} unpatchable: {unpatchable})")
    if a.json: R.to_json(a.json, orient="records", indent=1)
    sys.exit(1 if n_un or (a.translated and n.get("REVIEW", 0)) else 0)

if __name__ == "__main__":
    main()
