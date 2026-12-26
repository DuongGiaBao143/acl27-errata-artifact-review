"""Create a local, write-once hash manifest before screening final sources."""
import json
import argparse
from datetime import datetime, timezone
from cases import HERE, legacy_check, sha, verify_freeze


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seal", action="store_true")
    args = p.parse_args()
    f = HERE/"freeze.json"
    legacy_check()
    if args.seal:
        files = sorted(HERE.glob("*.py")) + [HERE/n for n in (
            "DESIGN.md", "legacy.json", "dev_results.csv", "validation_results.csv",
            "dev_curve.csv", "validation_curve.csv", "environment.txt")]
        manifest = dict(utc=datetime.now(timezone.utc).isoformat(), files={p.name:sha(p) for p in files})
        with f.open("x", encoding="utf8", newline="\n") as output:
            output.write(json.dumps(manifest, indent=2)+"\n")
    verify_freeze()
    print("Verified", f.name, sha(f))


if __name__ == "__main__":
    main()
