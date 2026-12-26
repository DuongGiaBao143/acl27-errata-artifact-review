"""Round 6 (R3 #42, R2 minor): which census repositories belong to individual Hub users rather than organisations.
Low-download (< 1,000 in 30 days) repositories of individual users are shown as "personal copy A, B, ..." in the paper's
tables (the artefact keeps the ids); the rule is applied to every table. One API call per owner, 0.5 s apart, cached in
data/xfam/owner_types.json."""
import os, json, time
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
OUT = P("data/xfam/owner_types.json")
def main():
    from huggingface_hub import HfApi
    api = HfApi(); T = json.load(open(OUT)) if os.path.exists(OUT) else {}
    repos = set(pd.read_csv(P("results/xfam_table_copies.csv")).repo.dropna().astype(str))
    owners = sorted({r.split("/")[0] for r in repos if "/" in r} - set(T))
    for o in owners:
        kind = "unknown"
        try: api.get_organization_overview(o); kind = "organization"
        except Exception:
            try: api.get_user_overview(o); kind = "user"
            except Exception: kind = "unknown"
        T[o] = kind; json.dump(T, open(OUT, "w"), indent=1); time.sleep(0.5)
    print(json.dumps(T, indent=1))
if __name__ == "__main__":
    main()
