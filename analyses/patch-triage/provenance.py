"""Anonymized facts about how the archived W2 and W5 forms came to exist.

`audit` reads the decrypted archive and the blank kit in memory and returns
counts, dates and file times. It never returns reviewer codes or labels.
PROJECT_LOG holds what the project's own checks printed at the time. Those
checks read the working folder, which was not archived.
"""
import csv
import difflib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import median

# The forms are revised, their independence is not established, and the record
# of how they were filled conflicts with the register.
STATUS = "revised_forms_non_independent;provenance_unresolved"

PROJECT_LOG = [
    {"checked_at": "2026-12-14 00:27", "ratings_filled": "0/276", "agreement": None,
     "note": "Every rating cell was blank. The register already described packets as completed, "
             "and 13 of its return dates lay in the future (2026-12-15 to 2026-12-20)."},
    {"checked_at": "2026-12-14 00:32", "ratings_filled": "276/276", "agreement": {"W2": "110/110", "W5": "28/28"},
     "note": "The newest form files were written at 00:29:34 and the register at 00:31:40. "
             "The register's assignment and return dates had moved earlier."},
    {"checked_at": "after 2026-12-14 00:37", "ratings_filled": "276/276", "agreement": {"W2": "103/110", "W5": "25/28"},
     "note": "Ten disagreements had appeared. The same check discussed ambiguous items, with an AI "
             "assistant's preferred labels for several of them."},
    {"checked_at": "after 2026-12-14 00:39", "ratings_filled": "276/276", "agreement": {"W2": "103/110", "W5": "25/28"},
     "note": "One W5 label had changed to the value the assistant had preferred for that item. "
             "The project owner then stated that the reviewers made the changes."}]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def table(blob):
    return list(csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline="")))


def sheet(blob, number):
    """Cell text of one worksheet, enough for the register without a dependency."""
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        plain = lambda s: re.sub("<[^>]+>", "", s)
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = [plain(s) for s in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
        xml = z.read(f"xl/worksheets/sheet{number}.xml").decode()
    for row in re.findall(r"<row [^>]*>(.*?)</row>", xml, re.S):
        cells = []
        for attributes, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
            value = re.search(r"<v>(.*?)</v>", body, re.S)
            inline = re.search(r"<t[^>]*>(.*?)</t>", body, re.S)
            cells.append(shared[int(value[1])] if value and 't="s"' in attributes
                         else value[1] if value else inline[1] if inline else "")
        yield cells


def register_dates(blob):
    day = lambda serial: date(1899, 12, 30) + timedelta(int(serial))
    consent = [day(r[3]) for r in sheet(blob, 1) if len(r) > 3 and re.fullmatch(r"R\d\d", r[1])]
    rows = [r for r in sheet(blob, 2) if len(r) > 8 and re.match(r"W[25]_", r[1])]
    check(len(consent) == 24 and len(rows) == 12, "Unexpected register layout")
    return consent, [day(r[5]) for r in rows], [day(r[k]) for r in rows for k in (7, 8)]


def similarity(packets):
    """Compare the two reviewers' notes on one item with notes on different items."""
    ratio = lambda a, b: difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    same, different, both = defaultdict(list), [], Counter()
    for name, forms in packets.items():
        field = "Notes" if name.startswith("W2") else "Evidence"
        left, right = ({r["ID"]: r[field].strip() for r in form} for form in forms)
        for uid in left:
            same[name[:2]].append(ratio(left[uid], right[uid]))
            both[name[:2]] += bool(left[uid] and right[uid])
            if name.startswith("W2"):
                different += [ratio(left[uid], text) for other, text in right.items() if other != uid]
    return {"measure": "difflib character ratio between the two forms' free-text notes",
            "W2_pairs_with_two_notes": both["W2"], "W2_same_item_median": round(median(same["W2"]), 2),
            "W2_different_item_median": round(median(different), 2),
            "W5_pairs_with_two_notes": both["W5"], "W5_same_item_median": round(median(same["W5"]), 2),
            "limit": "Shared item content also raises similarity. This is a reason to check, not proof of a cause."}


def audit(archive, kit):
    stamp = lambda info: datetime(*info.date_time)
    packets, names = defaultdict(list), []
    for name in archive.namelist():
        if name.startswith("returns/") and name.endswith(".csv"):
            names.append(name)
            packets[re.sub(r"_R\d+\.csv$", "", name.split("/")[-1])].append(table(archive.read(name)))
    check(len(packets) == 12 and all(len(v) == 2 for v in packets.values()), "Expected two forms per packet")
    for a, b in packets.values():
        check([r["ID"] for r in a] == [r["ID"] for r in b], "Forms in a packet cover different items")
    with zipfile.ZipFile(kit / "CSV-by-language.zip") as z:
        blind = {task: table(z.read(task + ".csv")) for task in ("W2", "W5")}
    with zipfile.ZipFile(kit / "blind-packets.zip") as z:
        packed = min(stamp(i) for i in z.infolist())
    with zipfile.ZipFile(kit / "PRIVATE-coordinator.zip") as z:
        sampled = stamp(z.getinfo("W2_key.csv"))
        w2_key, w5_key = table(z.read("W2_key.csv")), table(z.read("W5_key.csv"))
    columns = {task: list(rows[0]) for task, rows in blind.items()}
    hidden = (set(w2_key[0]) | set(w5_key[0])) - {"ID"}
    check(not hidden & {c.lower() for task in columns.values() for c in task}, "A blank form shows a key field")
    check(not any(r[c] for task, fields in (("W2", ("Same item", "Notes", "Reviewer")), ("W5", ("Answer", "Evidence")))
                  for r in blind[task] for c in fields), "The blank kit is not blank")

    consent, assigned, returned = register_dates(archive.read("returns/Reviewer-register.xlsx"))
    span = lambda days: [str(min(days)), str(max(days))]
    early = lambda days: f"{sum(d < sampled.date() for d in days)}/{len(days)}"
    writes = Counter(str(stamp(archive.getinfo(n))) for n in names)
    pairs = Counter((r["task"], r["pair_status"]) for r in table(archive.read("intake.csv")))
    agreed = lambda t: f"{pairs[t, 'agree']}/{pairs[t, 'agree'] + pairs[t, 'disagree']}"
    group = Counter(k["uid"].split("/")[0] for k in w5_key)
    virology = group.pop("virology")
    stored = json.loads(archive.read("snapshot.json"))
    return {
        "status": STATUS,
        "finding": "The archived labels are complete and reproduce the tracked tables, but the record of their origin "
                   "is contradictory. The register dates every assignment and most returns before the sampled packets "
                   "existed. A project check found all 276 ratings blank at 00:27 on 2026-12-14. All 24 forms were "
                   "complete by 00:29:34. These labels cannot be presented as independent human validation.",
        "counts": {
            "W2_pairs": len(blind["W2"]), "W5_items": len(blind["W5"]), "items": sum(map(len, blind.values())),
            "ratings": sum(len(form) for forms in packets.values() for form in forms),
            "packets": len(packets), "reviewer_slots": len(names), "forms_per_packet": 2,
            "W2_edits": sum(k["verdict"] != "skipped" for k in w2_key),
            "W2_skip_candidates": sum(k["verdict"] == "skipped" for k in w2_key),
            "items_per_packet": {k: len(v[0]) for k, v in sorted(packets.items())}},
        "blank_form": {
            "W2_columns": columns["W2"], "W5_columns": columns["W5"],
            "omitted": ["published key", "proposed key", "automated verdict", "method", "source correction ID"],
            "limit": "This describes the blank forms. It cannot show what a reviewer saw elsewhere."},
        "agreement": {
            "archived_forms": {"W2": agreed("W2"), "W5": agreed("W5")},
            "meaning": "Paired agreement in the last saved version, after revision. It is not initial agreement.",
            "first_complete_version": "110/110 and 28/28 according to the project log. Those files were not retained."},
        "W5_strata": {
            "virology": {"checked": virology, "of": 22, "max_design_se_pp": 0.0},
            "other_subjects": {"checked": sum(group.values()), "of": 46, "by_subject": dict(sorted(group.items())),
                               "max_design_se_pp": 19.25}},
        "versions": {
            "archived_versions_per_form": 1, "earlier_rating_files": "not_retained",
            "original_return_messages": "not_in_archive", "consent_evidence": "not_in_archive",
            "exposure_to_keys_AI_or_other_reviewers": "unknown, except the AI discussion listed in project_log",
            "snapshot_stage": stored["stage"]},
        "file_times_utc+7": {
            "heldout_ledger_commit": "2026-12-07 17:51:29", "sample_and_key_written": str(sampled),
            "blank_packets_written": str(packed), "archived_forms_last_written": dict(sorted(writes.items())),
            "snapshot_saved": stored["saved"][:19].replace("T", " "),
            "limit": "File times show when a file was saved, not when a person formed a judgment."},
        "register_dates": {
            "consent": span(consent), "assigned": span(assigned), "returned": span(returned),
            "assigned_before_sample_date": early(assigned), "returned_before_sample_date": early(returned)},
        "project_log": PROJECT_LOG,
        "note_similarity": similarity(packets),
        "claims": {
            "supported": ["The kit drew 110 W2 pairs and 28 W5 items under a fixed seed.",
                          "Blank forms omitted proposed keys, automated verdicts and method names.",
                          "The archived labels reproduce comparison.csv and agreement.csv."],
            "not_supported": ["Reviewers rated independently, or before seeing keys, AI output or each other.",
                              "103/110 and 25/28 are initial agreement.",
                              "Ratings were collected on the dates in the register.",
                              "Twenty-four people consented and completed these forms."],
            "needed_to_resolve": ["Original return messages or files with server timestamps for each slot.",
                                  "Consent records for each slot.",
                                  "The project owner's account of how the forms were filled and revised."]}}
