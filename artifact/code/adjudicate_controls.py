"""Round 5: harder checks on the LLM adjudicators (NOT human adjudication). Same models and settings as adjudicate.py.

(H) Hard control. 100 Redux-ok items drawn at random (seed 2028, excluding the round-4 control items), each paired with its
    most plausible distractor: the option most picked by the strongest third of the 69 Open LLM Leaderboard v1 models (by
    accuracy on ok items; ties broken by picks of all models). The published key (Redux: ok) vs that distractor,
    same two-reviewer prompt and seeded order as adjudicate.py. This is equivalent to a deliberately mis-keyed item whose
    wrong key is the leaderboard-preferred option. Reported: share of verdicts that pick the published key / the distractor.
(M) Memorisation test. Each adjudicator answers the 100 wrong-key items and the 100 hard-control items with NO reviewer
    proposals and keys hidden, once in source option order and once with options permuted (seeded; the published key
    always moves to a different letter). If verdicts rested on a memorised published letter, picks of the published key
    would fall under permutation and picks of the published key's OLD LETTER would exceed the baseline rate of picking the
    corrected key's old letter.
Keys come only from env vars (ANTHROPIC_API_KEY / ANTHROPIC_KEY_FILE, OPENAI_API_KEY / OPENAI_KEY_FILE). Raw replies are
cached in results/adjudication_raw/<model>.r5.jsonl (re-runs do not re-bill). Outputs results/adjudication_controls.csv,
results/adjudication_memo.csv, results/adjudication_controls_summary.json"""
import os, re, json, hashlib, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adjudicate as AJ
from scipy.stats import beta as B_
P = AJ.P; L = AJ.L

FREE = """Below is a multiple-choice question from an exam benchmark. Using your own expertise, choose the correct option.

Subject: {subject}
Question: {question}
{options}

Reply with only a JSON object, no other text:
{{"answer": "<option letter>" | "none", "confidence": <integer 1-5>}}
Use "none" if no option is correct or the question cannot be answered as written."""

def cp(k, n): return [0.0 if k == 0 else float(B_.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(B_.ppf(0.975, k + 1, n - k))]

def hard_items():
    can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
    er = pd.read_parquet(P("data/errata/errata.parquet")); rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    ok = sorted(set(rx[rx.error_type == "ok"].uid) - set(er.uid))
    man = json.load(open(P("data/olb/manifest.json"))); PR, models = [], []
    uids = list(can.index)
    for m, info in man.items():
        if "error" in info: continue
        d = pd.read_parquet(P("data/olb", m.replace("/", "__") + ".parquet")).drop_duplicates("uid").set_index("uid").reindex(uids)
        PR.append(d[["llA", "llB", "llC", "llD"]].values.argmax(1)); models.append(m)
    PR = np.stack(PR); key = can.answer.values.astype(int); pos = {u: i for i, u in enumerate(uids)}
    oki = np.array([pos[u] for u in ok]); accok = (PR[:, oki] == key[oki]).mean(1)
    strong = np.argsort(-accok)[: len(models) // 3]
    prev = set(pd.read_csv(P("results/adjudication_control.csv")).uid)
    pool = [u for u in ok if u not in prev and len(can.at[u, "choices"]) == 4]
    rng = np.random.RandomState(2028); pick = sorted(rng.choice(pool, 100, replace=False)); rows = []
    for u in pick:
        i = pos[u]
        cnt = np.bincount(PR[strong, i], minlength=4) * 1000 + np.bincount(PR[:, i], minlength=4); cnt[key[i]] = -1
        d = int(cnt.argmax()); rows.append((float((PR[strong, i] == d).mean()), u, d))
    out = []
    for share, u, d in rows:
        c = can.loc[u]; a = int(c.answer)
        coin = int(hashlib.sha256(("adj:" + u).encode()).hexdigest(), 16) % 2
        c1, c2 = (d, a) if coin else (a, d)
        out.append(dict(id="hard:" + u, uid=u, set="hard", subject=c.subject, question=c.question, choices=list(c.choices),
                        published=a, corrected=d, cand1=c1, cand2=c2, strong_share=float(share)))
    return out

def perm_for(uid, n, a):
    rng = np.random.RandomState(int(hashlib.sha256(("perm:" + uid).encode()).hexdigest(), 16) % 2**31)
    while True:
        p = rng.permutation(n)  # new position j shows source option p[j]
        if p[a] != a and list(p).index(a) != a: return [int(x) for x in p]

def memo_items(wk, hard):
    out = []
    for r in wk + hard:
        n = len(r["choices"])
        for order in ("orig", "perm"):
            p = list(range(n)) if order == "orig" else perm_for(r["uid"], n, r["published"])
            out.append(dict(id=f"memo:{order}:{r['set']}:{r['uid']}", uid=r["uid"], set=r["set"], order=order, perm=p,
                            subject=r["subject"], question=r["question"], choices=[r["choices"][j] for j in p],
                            published=r["published"], corrected=r["corrected"]))
    return out

def build_free(r):
    opts = "\n".join(f"{L[i]}. {c}" for i, c in enumerate(r["choices"]))
    return FREE.format(subject=r["subject"].replace("_", " "), question=r["question"], options=opts)

def parse_free(text):
    m = re.search(r'"answer"\s*:\s*"?([A-Ja-j]|none)"?', text or "")
    return m.group(1).upper() if m and m.group(1).lower() != "none" else ("none" if m else "invalid")

def run(model, items, prompt_fn, fn, workers=8):
    from concurrent.futures import ThreadPoolExecutor
    f = os.path.join(AJ.RAW, model + ".r5.jsonl"); C = {}
    if os.path.exists(f):
        for line in open(f): d = json.loads(line); C[d["id"]] = d
    todo = [r for r in items if r["id"] not in C]
    def one(r):
        txt, i, o, sr = fn(prompt_fn(r)); d = dict(id=r["id"], text=txt, in_tok=i, out_tok=o, stop=sr)
        with AJ.lock:
            with open(f, "a") as fh: fh.write(json.dumps(d) + "\n")
        return d
    with ThreadPoolExecutor(workers) as ex:
        for d in ex.map(one, todo): C[d["id"]] = d
    return C

def main():
    import anthropic, openai
    ac = anthropic.Anthropic(api_key=AJ.key_from("ANTHROPIC_API_KEY", "ANTHROPIC_KEY_FILE", r"sk-ant-[A-Za-z0-9_\-]+"))
    oc = openai.OpenAI(api_key=AJ.key_from("OPENAI_API_KEY", "OPENAI_KEY_FILE", r"sk-[A-Za-z0-9_\-]+"))
    wk = [r for r in AJ.items() if r["set"] == "wrongkey"]; hard = hard_items(); memo = memo_items(wk, hard)
    fH = lambda p: AJ.call_claude(ac, "claude-haiku-5-5", p, "medium"); fX = lambda p: AJ.call_codex(oc, p)
    res = {}
    for name, fn in [("claude-haiku-5-5", fH), ("gpt-5.3-codex", fX)]:
        C = run(name, hard, AJ.build_prompt, fn); C.update(run(name, memo, build_free, fn)); res[name] = C
    # (H) hard control verdicts
    rows = []
    for r in hard:
        h = AJ.parse(res["claude-haiku-5-5"][r["id"]]["text"]); x = AJ.parse(res["gpt-5.3-codex"][r["id"]]["text"])
        rows.append(dict(uid=r["uid"], published=r["published"], distractor=r["corrected"], strong_share=r["strong_share"],
                         haiku=AJ.to_label(h[0], r), codex=AJ.to_label(x[0], r), haiku_conf=h[1], codex_conf=x[1]))
    H = pd.DataFrame(rows).replace({"original": "published", "corrected": "distractor"})
    H.to_csv(P("results/adjudication_controls.csv"), index=False)
    # (M) memorisation
    A = pd.read_csv(P("results/adjudication.csv")).set_index("uid"); rows = []
    for r in memo:
        for m in res:
            a = parse_free(res[m][r["id"]]["text"])
            src = r["perm"][L.index(a)] if a in L[: len(r["perm"])] else -1
            rows.append(dict(model=m, uid=r["uid"], set=r["set"], order=r["order"], answer=a, src_pick=src,
                             pick_pub=int(src == r["published"]), pick_cor=int(src == r["corrected"]),
                             pick_old_pub_letter=int(r["order"] == "perm" and a == L[r["published"]]),
                             pick_old_cor_letter=int(r["order"] == "perm" and a == L[r["corrected"]]),
                             verdict=A.at[r["uid"], "final"] if r["set"] == "wrongkey" else None,
                             both_upheld=int(r["set"] == "wrongkey" and A.at[r["uid"], "haiku"] == "corrected" and A.at[r["uid"], "codex"] == "corrected")))
    M = pd.DataFrame(rows); M.to_csv(P("results/adjudication_memo.csv"), index=False)
    S = dict(n_hard=len(H), hard_strong_share_mean=float(H.strong_share.mean()), hard_strong_share_min=float(H.strong_share.min()))
    for m in ("haiku", "codex"):
        k = int((H[m] == "published").sum()); S[f"hard_{m}_published"] = k; S[f"hard_{m}_published_ci"] = cp(k, len(H))
        S[f"hard_{m}_distractor"] = int((H[m] == "distractor").sum()); S[f"hard_{m}_neither"] = int((H[m] == "neither").sum())
    both = (H.haiku == "distractor") & (H.codex == "distractor"); S["hard_both_distractor"] = int(both.sum())
    S["hard_both_distractor_ci"] = cp(int(both.sum()), len(H))
    S["hard_both_published"] = int(((H.haiku == "published") & (H.codex == "published")).sum())
    S["hard_agree"] = float((H.haiku == H.codex).mean()); S["hard_kappa"] = AJ.kappa(H.haiku, H.codex)
    for m in res:
        mm = M[M.model == m]; o = {}
        for st in ("wrongkey", "hard"):
            for order in ("orig", "perm"):
                q = mm[(mm.set == st) & (mm.order == order)]
                o[f"{st}_{order}_pub"] = int(q.pick_pub.sum()); o[f"{st}_{order}_cor"] = int(q.pick_cor.sum())
                o[f"{st}_{order}_none"] = int((q.answer == "none").sum()); o[f"{st}_{order}_invalid"] = int((q.answer == "invalid").sum())
            q = mm[(mm.set == st) & (mm.order == "perm")]
            o[f"{st}_perm_old_pub_letter"] = int(q.pick_old_pub_letter.sum()); o[f"{st}_perm_old_cor_letter"] = int(q.pick_old_cor_letter.sum())
            qo = mm[(mm.set == st) & (mm.order == "orig")].set_index("uid"); qp = q.set_index("uid")
            o[f"{st}_same_source_option"] = int((qo.src_pick == qp.src_pick.reindex(qo.index)).sum())
        w = mm[(mm.set == "wrongkey") & (mm.order == "perm")]
        for lab, sel in [("upheld68", w.both_upheld == 1), ("upheld79", w.verdict == "corrected"), ("rejected", w.verdict == "original")]:
            o[f"free_perm_{lab}_n"] = int(sel.sum()); o[f"free_perm_{lab}_cor"] = int(w[sel].pick_cor.sum()); o[f"free_perm_{lab}_pub"] = int(w[sel].pick_pub.sum())
        S[m] = o
    use = {}
    for m, C in res.items():
        ii = sum(d["in_tok"] for d in C.values()); oo = sum(d["out_tok"] for d in C.values())
        use[m] = dict(calls=len(C), input_tokens=ii, output_tokens=oo, errors=sum(1 for d in C.values() if str(d["stop"]).startswith("error")),
                      cost_usd=(AJ.PRICE[m][0] * ii / 1e6 + AJ.PRICE[m][1] * oo / 1e6) if m in AJ.PRICE else None)
    S["usage"] = use
    json.dump(S, open(P("results/adjudication_controls_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(S, indent=1, default=str))

if __name__ == "__main__":
    main()
