"""Cross-check archived IDs against available Hub model metadata, without downloading weights."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen


def lookup(name):
    try:
        with urlopen(f"https://huggingface.co/api/models/{name}?blobs=true", timeout=40) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code not in (401, 403, 404):
            raise
        return dict(name=name, status=error.code)
    hashes = [s["lfs"]["sha256"] for s in data.get("siblings", [])
              if s["rfilename"].endswith((".safetensors", ".bin")) and "lfs" in s]
    return dict(name=name, rev=data["sha"], weights=hashes)


def screen(models, cards):
    seen = {}
    result = []
    for name in models:
        card = cards[name]
        weights = sorted(card.get("weights", []))
        key = hashlib.sha256("\n".join(weights).encode()).hexdigest() if weights else None
        duplicate = seen.get(key) if key else None
        if key:
            seen.setdefault(key, name)
        result.append(dict(model=name, revision=card.get("rev"), http_status=card.get("status", 200),
                           files=len(weights), weights_digest=key, matches=duplicate))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("--cards", type=Path, help="Optional cached API metadata in JSON Lines format")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    study = Path(__file__).resolve().parent.parent/"study"
    models = [r["model"] for p in (study/"model_sources.json", args.manifest)
              for r in json.loads(p.read_text())["models"] if r["included"]]
    if args.cards:
        cards = {c["name"]: c for c in map(json.loads, args.cards.read_text().splitlines())}
    else:
        with ThreadPoolExecutor(6) as pool:
            cards = {c["name"]: c for c in pool.map(lookup, models)}
    rows = screen(models, cards)
    args.out.write_text(json.dumps(rows, indent=2)+"\n")
    print("metadata", len(rows), "weight lists", sum(bool(r["files"]) for r in rows),
          "duplicates", [r["model"] for r in rows if r["matches"]])
