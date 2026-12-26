"""Licence and terms inventory of every census entry, from the offline study archive (R4-W3 / B2).

  python analyses/asset-terms/census_terms.py --archive <archive>/artifact [--private-out FILE] [--check]

Writes census.md and census_entries.csv next to this script (personal copies masked). --private-out also writes the
unmasked inventory; it must lie outside the repository. --check compares instead of writing. No network access.
Declared terms come only from the entry's own archived card, Hub tags or licence file, except for the two pinned
repository licences in EXTERNAL, which were checked online. A parent's licence is never used.
"""
import argparse
import collections
import csv
import io
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

FIELDS = ["entry", "family", "class", "edge", "name", "source", "version", "declared_terms", "basis",
          "use_scope", "redistribution_scope", "note"]

# declared licence id -> (use, redistribution). A short reading of the licence family, not legal advice.
SCOPE = {
    "mit": ("any purpose, commercial included", "allowed with the copyright and licence notice"),
    "apache-2.0": ("any purpose, commercial included", "allowed with licence, notices and a statement of changes"),
    "cc-by-4.0": ("any purpose, commercial included", "allowed with attribution and indication of changes"),
    "cc-by-sa-4.0": ("any purpose, commercial included", "allowed with attribution; adaptations share-alike"),
    "cc-by-nc-4.0": ("non-commercial only", "non-commercial only, with attribution"),
    "cc-by-nc-sa-4.0": ("non-commercial only", "non-commercial only, with attribution; adaptations share-alike"),
    "other": ("custom terms, not interpreted here", "not established"),
}
NO_SCOPE = ("not established", "not established")

# Statements in the body of a public organisation's card that the metadata field does not carry. Read by hand.
# repo -> (terms to use when the metadata field is empty, or None; note)
BODY = {
    "ilsp/mmlu_greek": ("cc-by-nc-sa-4.0", "stated in the card body"),
    "juletxara/mgsm": (None, "card licensing section names MIT for GSM8K only; the metadata value is kept for this repository"),
    "sarvamai/mmlu-indic": (None, "card body also says it follows the original MMLU licence"),
}

# Cards whose body limits or splits what the single metadata value says. These replace it.
# repo -> (declared terms, use scope, redistribution scope, note)
SPLIT = {
    "madrylab/gsm8k-platinum": (
        "mit (original GSM8K); cc-by-sa-4.0 (added annotations)",
        "any purpose, commercial included, under the terms of each component",
        "original content: keep the MIT notice; added annotations: attribution and share-alike",
        "the MIT metadata value covers the original GSM8K content only"),
    "madrylab/platinum-bench": (
        "per source dataset (mit, cc-by-4.0, cc-by-sa-4.0); cc-by-sa-4.0 (added annotations)",
        "any purpose, commercial included, under the terms of each component",
        "source items: the terms of their source dataset; added annotations: attribution and share-alike",
        "the card table gives a licence for each source dataset"),
    "EC-DGT-AI/EU-MMLU": (
        "cc-by-4.0 (translations); mit (EN_GB)",
        "any purpose, commercial included, under the terms of each component",
        "translations: attribution and indication of changes; EN_GB: keep the MIT notice",
        "the MIT metadata value does not describe the translations"),
    "li-lab/MMLU-ProX-Lite": (
        "unclear (card states MIT for MMLU-ProX)",
        "not established", "not established",
        "the statement names MMLU-ProX; whether it applies to the Lite repository is not stated"),
}

# Harness repositories: archived directory and public project.
HARNESS = {
    "lm-eval": ("EleutherAI_lm-evaluation-harness", "EleutherAI/lm-evaluation-harness", "lm-evaluation-harness"),
    "lighteval": ("huggingface_lighteval", "huggingface/lighteval", "lighteval"),
    "OpenCompass": ("open-compass_opencompass", "open-compass/opencompass", "opencompass"),
    "simple-evals": ("openai_simple-evals", "openai/simple-evals", "simple-evals"),
    "HELM": ("stanford-crfm_helm", "stanford-crfm/helm", "helm"),
    "EvalScope": ("modelscope_evalscope", "modelscope/evalscope", "evalscope"),
}

# Licence files that are not in the offline archive, checked online. Valid only for the pinned commit in the URL;
# the script itself does not fetch them. project -> (commit, terms)
EXTERNAL = {
    "modelscope/evalscope": ("fb61a8ddb4127e56162873d3c3bf1a6293e68ea1", "apache-2.0"),
    "sylinrl/TruthfulQA": ("d71c110897f5d31c5d7f309e7bc316c152f6f031", "apache-2.0"),
}
EXTERNAL_BASIS = "repository LICENSE at the pinned commit, checked online (not in archive)"


def external(project, commit):
    """(terms, licence URL) if an online check covers exactly this repository and commit, else None."""
    pin, terms = EXTERNAL.get(project, (None, None))
    if pin != commit:
        return None
    return terms, f"https://raw.githubusercontent.com/{project}/{commit}/LICENSE"


# Dataset files distributed outside the Hub, with the location recorded by the study code or by the archived harness
# snapshot (mgsm_eval.py, mmlu_eval.py, OpenCompass datasets_info.py). A location says nothing about the licence.
OC_DATA = "http://opencompass.oss-cn-shanghai.aliyuncs.com/datasets/data/"
SIMPLE_EVALS = "https://openaipublic.blob.core.windows.net/simple-evals/"
OC_LISTED = " (download URL listed by the archived OpenCompass loader)"
TRUTHFULQA_CAVEAT = "source repository terms only; third-party content inside the dataset is not reviewed"
FILE_SOURCES = {
    "HELM source (berkeley data.tar)": "https://people.eecs.berkeley.edu/~hendrycks/data.tar",
    "OpenCompass mmlu.zip": OC_DATA + "mmlu.zip",
    "simple-evals CSVs (openaipublic)": SIMPLE_EVALS + "mmlu.csv and " + SIMPLE_EVALS + "mmlu_{language}.csv",
    "simple-evals mgsm": SIMPLE_EVALS + "mgsm_{language}.tsv",
    **{f"OpenCompass {name} (file)": OC_DATA + archive + ".zip" + OC_LISTED for name, archive in (
        ("bbh", "BBH"), ("gsm8k", "gsm8k"), ("hellaswag", "hellaswag"), ("humaneval", "humaneval"),
        ("mbpp", "mbpp"), ("sanitized_mbpp", "mbpp"), ("mbpp_plus", "mbpp_plus"))},
    "HELM truthful_qa (file)": "https://github.com/sylinrl/TruthfulQA (data/v1/TruthfulQA.csv)",
}


def front_matter(card):
    """Return (licence ids, license_name, license_link) from a dataset card's metadata block."""
    text = card.lstrip("﻿").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return [], "", ""
    block = text[4:].split("\n---", 1)[0]
    ids = []
    m = re.search(r"(?m)^license:[ \t]*(.*)((?:\n[ \t]*-[ \t]+.*)*)", block)
    if m:
        inline = m.group(1).strip().strip("[]")
        ids = [x for x in inline.split(",")] if inline else re.findall(r"-[ \t]+(.*)", m.group(2))
    ids = [x.strip().strip("'\"").lower() for x in ids if x.strip()]

    def field(name):
        m = re.search(rf"(?m)^{name}:[ \t]*(.*)$", block)
        return m.group(1).strip().strip("'\"") if m else ""
    return ids, field("license_name"), field("license_link")


def declared(repo, card, tags):
    """(terms, basis, note) for a Hub dataset. card is None if not archived, tags is None if not collected."""
    ids, name, link = front_matter(card) if card is not None else ([], "", "")
    tag_ids = sorted(t.split(":", 1)[1].lower() for t in tags or [] if t.startswith("license:"))
    if card is not None and repo in SPLIT:
        return SPLIT[repo][0], "card body", SPLIT[repo][3]
    body_terms, note = BODY.get(repo, (None, ""))
    notes = [note] if note else []
    if ids:
        basis = "card metadata"
        if tags is not None and sorted(ids) != tag_ids:
            notes.append("Hub tags say: " + (", ".join(tag_ids) or "no licence"))
        if name or link:
            notes.append(" ".join(x for x in (name, link) if x))
    elif body_terms:
        ids, basis = [body_terms], "card body"
    elif tag_ids:
        ids, basis = tag_ids, "Hub tag"
    else:
        looked = [w for w, seen in (("card", card is not None), ("Hub tags", tags is not None)) if seen]
        if not looked:
            return "unavailable", "neither card nor tags archived", "; ".join(notes)
        return "none located", "checked " + " and ".join(looked) + ("" if card is not None else "; card not archived"), "; ".join(notes)
    return " + ".join(ids), basis, "; ".join(notes)


def scope(terms):
    for split in SPLIT.values():
        if terms == split[0]:
            return split[1], split[2]
    if terms in ("none located", "unavailable"):
        return NO_SCOPE
    pairs = [SCOPE.get(t, ("unrecognised licence id, not interpreted", "not established")) for t in terms.split(" + ")]
    return tuple(" / ".join(dict.fromkeys(p[i] for p in pairs)) for i in (0, 1))


def entry_class(row):
    if row["harness"] == "file":
        return "harness file"
    if row["harness"]:
        return "harness task"
    if row["edge"] in ("original", "correction"):
        return "reference release"
    return "copy"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def masked_labels(archive, rows):
    """repo -> public label for repositories that must not be named. Same numbering as the paper's display_names.py,
    and fail closed: anything not known to be an organisation's and not known to have 1,000+ downloads is masked."""
    sys.path.insert(0, str(REPO / "artifact" / "code"))
    import display_names
    display_names.ROOT, display_names._CACHE = str(archive), None
    paper = display_names.names()
    types = load_json(archive / "data/xfam/owner_types.json")
    out, extra = {}, 0
    for row in sorted(rows, key=lambda r: (r["family"], r["copy"])):
        repo = row["repo"]
        if "/" not in repo or row["harness"] == "file" or repo in out:
            continue
        downloads = float(row["downloads_30d"]) if row["downloads_30d"] else None
        if repo in paper:
            out[repo] = paper[repo]
        elif types.get(repo.split("/")[0]) != "organization" and (downloads is None or downloads < 1000) \
                and row["edge"] not in ("original", "correction"):
            extra += 1
            out[repo] = f"masked copy {extra}"
    return out


class Archive:
    def __init__(self, root):
        self.root = root
        self.sha, self.tags = {}, {}
        for name in ("data/manifest.json", "data/xfam/manifest.json", "data/xfam/manifest_mmlu_supp.json"):
            for key, v in load_json(root / name).items():
                if isinstance(v, dict) and v.get("sha"):
                    self.sha.setdefault(v.get("repo") or key.split("::")[-1], v["sha"])
        for repo, v in load_json(root / "data/xfam/candidates_info.json").items():
            if "tags" in v:
                self.tags[repo] = v["tags"]
                if v.get("sha"):
                    self.sha.setdefault(repo, v["sha"])
        self.commits = load_json(root / "results/harness_commits.json")
        self.truthfulqa_sha = load_json(root / "data/xfam/github.json")["truthfulqa_sha"]

    def card(self, repo):
        for base in ("data/raw", "data/raw/xfam", "data/raw/xfam_mmlu"):
            for name in ("README.md", "README.txt"):  # the archive holds some cards under .txt
                path = self.root / base / repo.replace("/", "__") / name
                if path.is_file():
                    return path.read_text(encoding="utf-8", errors="replace")
        return None

    def software_licence(self, directory):
        for name in ("LICENSE", "LICENSE.txt", "LICENSE.md"):
            path = self.root / "data/harness" / directory / name
            if path.is_file():
                head = path.read_text(encoding="utf-8", errors="replace")[:300]
                if "MIT License" in head:
                    return "mit"
                if "Apache License" in head:
                    return "apache-2.0"
                return "other"
        return None


def inventory(root):
    with open(root / "results/xfam_table_copies.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    archive, masks = Archive(root), masked_labels(root, rows)
    out = []
    for row in rows:
        kind, repo, copy = entry_class(row), row["repo"], row["copy"]
        item = dict(family=row["family"], edge=row["edge"], name=copy, note="", repo=repo, masked=False)
        item["class"] = kind
        if kind == "harness task":
            directory, project, key = HARNESS[row["harness"]]
            licence = archive.software_licence(directory)
            item["source"] = "https://github.com/" + project
            item["version"] = archive.commits.get(key, "not recorded")
            item["declared_terms"] = licence or "unavailable"
            item["basis"] = "harness repository licence file" if licence else "no licence file archived"
            item["note"] = "covers the harness code and task file only, not the dataset the task loads"
            checked = None if licence else external(project, item["version"])
            if checked:
                item["declared_terms"], item["basis"] = checked[0], EXTERNAL_BASIS
                item["note"] += "; " + checked[1]
        elif kind == "harness file" or "/" not in repo or " (GitHub" in repo:
            item["source"] = FILE_SOURCES.get(copy, "location not recorded in this inventory")
            pinned = copy == "HELM truthful_qa (file)" or "sylinrl" in repo
            item["version"] = archive.truthfulqa_sha if pinned else "no publisher version recorded"
            item["declared_terms"], item["basis"] = "unavailable", "no terms file archived for this download"
            # both TruthfulQA rows are files of the publisher repository at the pin (xfam_fetch_github.py, xfam_census.py);
            # other downloaded files get no repository terms
            release = repo.startswith("sylinrl/TruthfulQA (GitHub")
            checked = external("sylinrl/TruthfulQA", item["version"]) if release or copy == "HELM truthful_qa (file)" else None
            if checked:
                if release:
                    item["source"] = "https://github.com/sylinrl/TruthfulQA"
                item["declared_terms"], item["basis"] = checked[0], EXTERNAL_BASIS
                item["note"] = TRUTHFULQA_CAVEAT + "; " + checked[1]
        else:
            item["source"] = "https://huggingface.co/datasets/" + repo
            item["version"] = archive.sha.get(repo, "not recorded")
            item["declared_terms"], item["basis"], item["note"] = declared(repo, archive.card(repo), archive.tags.get(repo))
        item["use_scope"], item["redistribution_scope"] = scope(item["declared_terms"])
        if repo in masks:
            item["masked"], item["label"] = True, masks[repo]
        out.append(item)
    out.sort(key=lambda i: (i["family"], i["class"], i.get("label", i["name"]).lower()))
    for n, item in enumerate(out, 1):
        item["entry"] = f"T{n:03d}"
    return out


def public_row(item):
    row = {k: item[k] for k in FIELDS}
    if item["masked"]:
        suffix = re.search(r" [\[(][^\])]*[\])]$", item["name"])
        row["name"] = item["label"] + (suffix.group(0) if suffix else "")
        row["source"] = "Hugging Face dataset (identity withheld)"
        row["version"] = "recorded privately" if item["version"] != "not recorded" else "not recorded"
        row["note"] = "note withheld; see private inventory" if item["note"] else ""
    return row


def to_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fields, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def leaks(items, text):
    """Masked repository ids, names, owners or commits that occur in text."""
    found = set()
    public_owners = {i["repo"].split("/")[0] for i in items if not i["masked"] and "/" in i["repo"]}
    for i in (i for i in items if i["masked"]):
        owner = i["repo"].split("/")[0]
        needles = [i["repo"], i["version"] if len(i["version"]) == 40 else ""]
        if owner not in public_owners:
            needles.append(owner)
        for n in needles:
            if n and re.search(rf"(?<![A-Za-z0-9_-]){re.escape(n)}(?![A-Za-z0-9_-])", text, re.I):
                found.add(n)
    return sorted(found)


def table(counter_rows, head):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in counter_rows])


def landing(items):
    classes = ["copy", "reference release", "harness file", "harness task"]
    by = collections.Counter((i["declared_terms"], i["class"]) for i in items)
    terms = sorted({t for t, _ in by}, key=lambda t: (-sum(by[t, c] for c in classes), t))
    term_rows = [[t, *(by[t, c] for c in classes), sum(by[t, c] for c in classes)] for t in terms]
    term_rows.append(["**Total**", *(sum(i["class"] == c for i in items) for c in classes), len(items)])
    basis = collections.Counter(i["basis"] for i in items)
    hub = [i for i in items if i["source"].startswith("https://huggingface.co/")]
    repos = {i["repo"] for i in hub}
    none = sum(i["declared_terms"] == "none located" for i in items)
    unavailable = sum(i["declared_terms"] == "unavailable" for i in items)
    return f"""# Licence and terms inventory of the census

One row per census entry in [census_entries.csv](census_entries.csv): family, class, edge, source, recorded version, declared terms, basis, use scope and redistribution scope. The inventory is generated offline from the study archive by [census_terms.py](census_terms.py), with the exception listed below. The archive is private, so only the author can regenerate it.

## Coverage

{len(items)} of {len(items)} rows of `results/xfam_table_copies.csv` have an inventory row: {sum(i['class'] == 'copy' for i in items)} copies, {sum(i['class'] == 'harness file' for i in items)} harness files (together the {sum(i['class'] in ('copy', 'harness file') for i in items)} census copies and files), {sum(i['class'] == 'harness task' for i in items)} harness tasks and {sum(i['class'] == 'reference release' for i in items)} reference releases (originals and corrections). A row is covered even when no terms were found. **{none} rows have no licence located and {unavailable} are unavailable.** {sum(i['masked'] for i in items)} rows are masked. A repository split by configuration has one row per part.

## Declared terms

{table(term_rows, ["Declared terms", "Copy", "Reference", "Harness file", "Harness task", "All"])}

## Basis

{table(sorted(basis.items(), key=lambda x: (-x[1], x[0])), ["Basis", "Rows"])}

Hugging Face rows: {len(hub)} rows from {len(repos)} repositories; {sum(i['version'] != 'not recorded' for i in hub)} rows have a recorded commit.

## Evidence from outside the archive

The archive holds no licence file for two repositories. Their `LICENSE` files at the pinned commits were checked online (Apache-2.0); these rows carry the basis `{EXTERNAL_BASIS}`:

{table([[p, sum(i["basis"] == EXTERNAL_BASIS and EXTERNAL[p][0] == i["version"] for i in items), f"[LICENSE]({external(p, EXTERNAL[p][0])[1]})"] for p in EXTERNAL], ["Repository", "Rows", "Evidence"])}

The EvalScope rows cover code and task files only. The two TruthfulQA rows (the correction release and the `data/v1` file that HELM downloads) carry the terms of the source repository only; third-party content inside the dataset is not reviewed. Data files that a harness downloads never receive the licence of its code. The script records this check and does not repeat it.

## Reading the table

- `declared_terms` is what the entry's own card, Hub tags or licence file declare. A parent's licence is never carried over. A declared licence does not show that the publisher had the right to grant it.
- Where one card gives different terms to different parts, each part is listed and the scopes apply per part. `unclear` means a statement exists but does not say that it covers this repository.
- `none located` means the named places were checked and hold no licence. `unavailable` means the archive has nothing to check. Neither grants permission to use or redistribute.
- `use_scope` and `redistribution_scope` are a short reading of the licence family, not legal advice.
- A harness task row gives the licence of the harness code. The dataset it loads has its own terms.
- This project redistributes none of these entries: the software release is [code only](../../release/README.md).

## Limitations

- Snapshot of the archived cards and tags, not of the publishers' current pages. Only the two licence files above were checked online.
- Cards were not archived for every repository; those rows rest on Hub tags, as their basis says.
- Card bodies were read by hand only for the notes on public organisations' repositories; other prose terms may be missed.
- Gated-access conditions, website terms of service and the terms of upstream sources inside a dataset are not reviewed.
- Correction records, excluded candidates and research outputs are not census entries and are not covered.

## Masking

Personal copies keep the paper's `personal copy N` labels ([display_names.py](../../artifact/code/display_names.py)). Their ids, links and commits, and their free-text notes, appear only in the private inventory.

## Reproduce

```sh
python analyses/asset-terms/census_terms.py --archive <archive>/artifact --private-out <outside-the-repository>/census_private.csv
python analyses/asset-terms/census_terms.py --archive <archive>/artifact --check
python -m pytest -q analyses/asset-terms/census_test.py
```

The script needs Python 3.12 and pandas. The tests use invented data and need no archive.
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", default=os.environ.get("ERRATA_ARCHIVE"))
    ap.add_argument("--private-out")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if not a.archive:
        ap.error("--archive or ERRATA_ARCHIVE is required")
    if a.private_out and Path(a.private_out).resolve().is_relative_to(REPO):
        ap.error("--private-out must lie outside the repository")
    items = inventory(Path(a.archive))
    files = {"census_entries.csv": to_csv([public_row(i) for i in items], FIELDS), "census.md": landing(items)}
    bad = leaks(items, "".join(files.values()))
    if bad:
        raise SystemExit(f"refusing to write: {len(bad)} masked identifiers occur in the public files")
    if a.check:
        stale = [n for n, text in files.items()
                 if not (HERE / n).is_file() or (HERE / n).read_text(encoding="utf-8").replace("\r\n", "\n") != text]
        print("stale: " + ", ".join(stale) if stale else f"up to date: {len(items)} entries")
        return 1 if stale else 0
    for name, text in files.items():
        (HERE / name).write_text(text, encoding="utf-8", newline="\n")
    if a.private_out:
        Path(a.private_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.private_out).write_text(to_csv(items, FIELDS + ["repo", "masked", "label"]), encoding="utf-8", newline="\n")
    counts = collections.Counter(i["declared_terms"] for i in items)
    print(f"{len(items)} entries, {sum(i['masked'] for i in items)} masked; terms: {dict(counts.most_common())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
