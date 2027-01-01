"""Check the released ReadBench Redux pool, before sampling. No model responses needed."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

URL = ("https://huggingface.co/datasets/answerdotai/ReadBench/resolve/"
       "302becea484a2068bbbe85222a3c23076555a8e5/readbench.zip")
SIZE = 7_362_051_870
LEDGER = Path(__file__).resolve().parents[1] / "study" / "redux_alignment.csv"


class RemoteZip:
    """A seekable view for zipfile. Refuse full downloads and cache adjacent reads."""

    def __init__(self, session):
        self.session = session
        self.pos = self.start = 0
        self.block = b""

    def tell(self):
        return self.pos

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        pos = (0, self.pos, SIZE)[whence] + offset
        if not 0 <= pos <= SIZE:
            raise ValueError("Invalid ZIP offset")
        self.pos = pos
        return pos

    def read(self, n=-1):
        end = SIZE if n < 0 else min(self.pos + n, SIZE)
        if end == self.pos:
            return b""
        if self.pos < self.start or end > self.start + len(self.block):
            lo = min(self.pos, SIZE - 65536)
            hi = max(end, lo + 65536) - 1
            if hi - lo >= 20_000_000:
                raise ValueError("Unexpectedly large ZIP range")
            headers = {"Range": f"bytes={lo}-{hi}", "Accept-Encoding": "identity"}
            with self.session.get(URL, headers=headers, timeout=60, stream=True) as reply:
                if (reply.status_code != 206 or
                        reply.headers.get("Content-Range") != f"bytes {lo}-{hi}/{SIZE}"):
                    raise ValueError("Expected a partial response. Use --archive with a local ZIP.")
                block = reply.content
                if len(block) != hi - lo + 1:
                    raise ValueError("Incomplete ZIP range")
                self.start, self.block = lo, block
        result = self.block[self.pos - self.start:end - self.start]
        self.pos = end
        return result


def check_pool(archive, ledger=LEDGER):
    with ledger.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    expected = {f"mmlu_redux_{r['subject']}_{r['redux_idx']}": r for r in rows}
    if len(rows) != len(expected):
        raise ValueError("Duplicate Redux ID in the alignment ledger")
    subjects = sorted({r["subject"] for r in rows})
    seen = set()
    replacements = 0
    for subject in subjects:
        name = f"rendered_images_ft12/mmlu_redux_{subject}/metadata.json"
        for rec in json.loads(archive.read(name)):
            uid = rec["id"]
            if uid in seen or uid not in expected:
                raise ValueError(f"Duplicate or unexpected ID {uid}")
            r = expected[uid]
            choices = json.dumps(rec["choices"], ensure_ascii=False, separators=(",", ":"))
            if not (rec["dataset"] == "mmlu_redux" and rec["split"] == "test"
                    and subject == rec["category"] == r["subject"]
                    and hashlib.sha256(rec["prompt_text"].encode()).hexdigest() == r["question_sha256"]
                    and hashlib.sha256(choices.encode()).hexdigest() == r["ordered_options_sha256"]
                    and rec["ground_truth"] == "ABCD"[int(r["published_index"])]):
                raise ValueError(f"Input or published key mismatch for {uid}")
            seen.add(uid)
            replacements += r["policy_group"] == "single_replacement"
    if len(seen) != len(expected):
        raise ValueError("Incomplete ReadBench pool")
    return {"subjects": len(subjects), "matched_inputs_and_keys": len(seen),
            "single_replacements_with_published_key": replacements}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path, help="Local readbench.zip")
    source.add_argument("--remote", action="store_true", help="Use HTTP ranges on the pinned ZIP")
    args = parser.parse_args()
    if args.remote:
        import requests
        with requests.Session() as session:
            session.mount("https://", requests.adapters.HTTPAdapter(max_retries=2))
            with ZipFile(RemoteZip(session)) as archive:
                result = check_pool(archive)
    else:
        with ZipFile(args.archive) as archive:
            result = check_pool(archive)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
