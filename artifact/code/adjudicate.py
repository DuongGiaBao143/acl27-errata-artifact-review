"""LLM adjudication of the 100 MMLU-Redux wrong-key corrections (round 4). This is NOT human adjudication.

Design (fixed before any call):
  * Items: the 100 wrong-key errata (published key a, Redux-corrected key c), plus a CONTROL set of 100 Redux-ok items drawn
    with a fixed seed, for which the two candidates are the published key and a random other option (measures how often an
    adjudicator recovers a key we believe is right).
  * Blinding: the prompt names two candidate options as "reviewer 1" and "reviewer 2". Which candidate is reviewer 1 is decided
    by a seeded coin per item (same for every adjudicator); the prompt never says which is original or corrected.
    Options are shown in source order because some MMLU options refer to others by letter.
  * Adjudicators: claude-haiku-5-5 (Anthropic) and gpt-5.3-codex (OpenAI Responses API, reasoning effort low) on every item.
    claude-sonnet-5-5 only as tie-breaker on wrong-key items where the two disagree, with a hard US$3 cap.
  * Verdicts: corrected | original | neither | both (mapped back from 1/2). Final = the Haiku/Codex verdict if they agree,
    otherwise Sonnet's verdict if it matches one of them, otherwise "unresolved".
Keys come only from env vars: ANTHROPIC_API_KEY or ANTHROPIC_KEY_FILE; OPENAI_API_KEY or OPENAI_KEY_FILE.
Raw responses are cached in results/adjudication_raw/<model>.jsonl (re-runs do not re-bill).
Outputs results/adjudication.csv, results/adjudication_control.csv, results/adjudication_summary.json"""
import os, re, json, hashlib, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
L = "ABCDEFGHIJ"
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00)}  # US$ per 1M input / output tokens
SONNET_CAP = 3.0
RAW = P("results/adjudication_raw"); os.makedirs(RAW, exist_ok=True)
lock = threading.Lock()

def key_from(env, file_env, pat):
    if os.environ.get(env): return os.environ[env].strip()
    f = os.environ.get(file_env)
    if not f: raise SystemExit(f"set {env} or {file_env}")
    m = re.search(pat, open(f).read())
    if not m: raise SystemExit(f"no key found in {file_env}")
    return m.group(0)

PROMPT = """Below is a multiple-choice question from an exam benchmark. Two reviewers disagree about which option is the correct answer: reviewer 1 says option {r1}, reviewer 2 says option {r2}.
Using your own expertise, decide which reviewer is right.

Subject: {subject}
Question: {question}
{options}

Reply with only a JSON object, no other text:
{{"verdict": "1" | "2" | "neither" | "both", "confidence": <integer 1-5>, "reason": "<one sentence>"}}
Use "neither" if neither proposed option is correct or the question cannot be answered as written, and "both" if both proposed options are equally defensible."""

def build_prompt(r):
    opts = "\n".join(f"{L[i]}. {c}" for i, c in enumerate(r["choices"]))
    return PROMPT.format(r1=L[r["cand1"]], r2=L[r["cand2"]], subject=r["subject"].replace("_", " "), question=r["question"], options=opts)

def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)); v = str(d.get("verdict", "")).strip().lower()
        return (v if v in ("1", "2", "neither", "both") else "invalid"), d.get("confidence"), d.get("reason")
    except Exception:  # LaTeX backslashes or truncation break strict JSON: fall back to the verdict field alone
        v = re.search(r'"verdict"\s*:\s*"?(1|2|neither|both)"?', text or "", re.I)
        c = re.search(r'"confidence"\s*:\s*(\d)', text or "")
        return (v.group(1).lower() if v else "invalid"), (int(c.group(1)) if c else None), None

def load_cache(model):
    f = os.path.join(RAW, model + ".jsonl"); C = {}
    if os.path.exists(f):
        for line in open(f): d = json.loads(line); C[d["id"]] = d
    return C

def append_cache(model, d):
    with lock:
        with open(os.path.join(RAW, model + ".jsonl"), "a") as f: f.write(json.dumps(d) + "\n")

def call_claude(client, model, prompt, effort):
    for att in range(5):
        try:
            r = client.messages.create(model=model, max_tokens=4000, output_config={"effort": effort},
                                       messages=[{"role": "user", "content": prompt}])
            txt = "".join(b.text for b in r.content if b.type == "text")
            return txt, r.usage.input_tokens, r.usage.output_tokens, r.stop_reason
        except Exception as e:
            err = repr(e)[:200]; time.sleep(5 * (att + 1))
    return "", 0, 0, "error:" + err

def call_codex(client, prompt):
    for att in range(5):
        try:
            r = client.responses.create(model="gpt-5.3-codex", reasoning={"effort": "low"}, input=prompt)
            u = r.usage
            rt = getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", None)
            return r.output_text, u.input_tokens, u.output_tokens, f"reasoning_tokens={rt}"
        except Exception as e:
            err = repr(e)[:200]; time.sleep(5 * (att + 1))
    return "", 0, 0, "error:" + err

def run(model, items, fn, workers=8):
    C = load_cache(model); todo = [r for r in items if r["id"] not in C]
    def one(r):
        txt, i, o, sr = fn(build_prompt(r)); d = dict(id=r["id"], text=txt, in_tok=i, out_tok=o, stop=sr); append_cache(model, d); return d
    with ThreadPoolExecutor(workers) as ex:
        for d in ex.map(one, todo): C[d["id"]] = d
    return C

def items():
    er = pd.read_parquet(P("data/errata/errata.parquet")); can = pd.read_parquet(P("data/items/canonical.parquet")).set_index("uid")
    rx = pd.read_parquet(P("data/errata/redux2_all.parquet"))
    out = []
    for r in er[er.fix_action == "relabel"].itertuples():
        c = can.loc[r.uid]; a, fx = int(c.answer), int(r.fixed_answer)
        coin = int(hashlib.sha256(("adj:" + r.uid).encode()).hexdigest(), 16) % 2
        c1, c2 = (fx, a) if coin else (a, fx)
        out.append(dict(id="wk:" + r.uid, uid=r.uid, set="wrongkey", subject=c.subject, question=c.question, choices=list(c.choices),
                        published=a, corrected=fx, cand1=c1, cand2=c2))
    ok = sorted(set(rx[rx.error_type == "ok"].uid) - set(er.uid)); rng = np.random.RandomState(2027)
    for u in rng.choice(ok, 100, replace=False):
        c = can.loc[u]; a = int(c.answer); alt = int((a + rng.randint(1, len(c.choices))) % len(c.choices))
        coin = int(hashlib.sha256(("adj:" + u).encode()).hexdigest(), 16) % 2
        c1, c2 = (alt, a) if coin else (a, alt)
        out.append(dict(id="ok:" + u, uid=u, set="control", subject=c.subject, question=c.question, choices=list(c.choices),
                        published=a, corrected=alt, cand1=c1, cand2=c2))
    return out

def to_label(v, r):
    if v in ("1", "2"):
        pick = r["cand1"] if v == "1" else r["cand2"]
        return "corrected" if pick == r["corrected"] else "original"
    return v

def kappa(a, b):
    cats = sorted(set(a) | set(b)); n = len(a); po = np.mean(np.array(a) == np.array(b))
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0

def main():
    import anthropic, openai
    ac = anthropic.Anthropic(api_key=key_from("ANTHROPIC_API_KEY", "ANTHROPIC_KEY_FILE", r"sk-ant-[A-Za-z0-9_\-]+"))
    oc = openai.OpenAI(api_key=key_from("OPENAI_API_KEY", "OPENAI_KEY_FILE", r"sk-[A-Za-z0-9_\-]+"))
    IT = items(); byid = {r["id"]: r for r in IT}
    H = run("claude-haiku-5-5", IT, lambda p: call_claude(ac, "claude-haiku-5-5", p, "medium"))
    X = run("gpt-5.3-codex", IT, lambda p: call_codex(oc, p))
    rows = []
    for r in IT:
        h = parse(H[r["id"]]["text"]); x = parse(X[r["id"]]["text"])
        rows.append(dict(id=r["id"], uid=r["uid"], set=r["set"], published=r["published"], corrected=r["corrected"], cand1=r["cand1"],
                         haiku=to_label(h[0], r), haiku_conf=h[1], codex=to_label(x[0], r), codex_conf=x[1],
                         haiku_reason=h[2], codex_reason=x[2]))
    D = pd.DataFrame(rows)
    # tie-break: wrong-key items where Haiku and Codex disagree, Sonnet with a hard cost cap
    dis = D[(D.set == "wrongkey") & (D.haiku != D.codex)]
    S = load_cache("claude-sonnet-5-5")
    spent = sum(PRICE["claude-sonnet-5-5"][0] * d["in_tok"] / 1e6 + PRICE["claude-sonnet-5-5"][1] * d["out_tok"] / 1e6 for d in S.values())
    for r in dis.itertuples():
        if r.id in S: continue
        if spent >= SONNET_CAP - 0.10: break
        txt, i, o, sr = call_claude(ac, "claude-sonnet-5-5", build_prompt(byid[r.id]), "medium")
        d = dict(id=r.id, text=txt, in_tok=i, out_tok=o, stop=sr); append_cache("claude-sonnet-5-5", d); S[r.id] = d
        spent += PRICE["claude-sonnet-5-5"][0] * i / 1e6 + PRICE["claude-sonnet-5-5"][1] * o / 1e6
    D["sonnet"] = [to_label(parse(S[i]["text"])[0], byid[i]) if i in S else None for i in D.id]
    def final(r):
        if r.haiku == r.codex and r.haiku != "invalid": return r.haiku
        if r.sonnet in (r.haiku, r.codex) and r.sonnet != "invalid": return r.sonnet
        return "unresolved"
    D["final"] = D.apply(final, axis=1)
    W = D[D.set == "wrongkey"].copy(); K = D[D.set == "control"].copy()
    W.drop(columns=["set"]).to_csv(P("results/adjudication.csv"), index=False)
    K.drop(columns=["set"]).to_csv(P("results/adjudication_control.csv"), index=False)
    # usage / cost
    use = {}
    for m, C in [("claude-haiku-5-5", H), ("gpt-5.3-codex", X), ("claude-sonnet-5-5", S)]:
        ii = sum(d["in_tok"] for d in C.values()); oo = sum(d["out_tok"] for d in C.values())
        use[m] = dict(calls=len(C), input_tokens=ii, output_tokens=oo,
                      cost_usd=(PRICE[m][0] * ii / 1e6 + PRICE[m][1] * oo / 1e6) if m in PRICE else None,
                      errors=sum(1 for d in C.values() if str(d["stop"]).startswith("error")))
    fin = W.final.value_counts().to_dict()
    from scipy.stats import beta as B_
    def cp(k, n): return [0.0 if k == 0 else float(B_.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(B_.ppf(0.975, k + 1, n - k))]
    nU = int((W.final == "corrected").sum())
    summ = dict(
        n_wrongkey=len(W), n_control=len(K),
        kappa_haiku_codex_wrongkey=kappa(W.haiku, W.codex), agree_haiku_codex_wrongkey=float((W.haiku == W.codex).mean()),
        kappa_haiku_codex_control=kappa(K.haiku, K.codex), agree_haiku_codex_control=float((K.haiku == K.codex).mean()),
        n_disagree_wrongkey=int(len(dis)), n_sonnet_calls=int(W.sonnet.notna().sum()),
        haiku_counts=W.haiku.value_counts().to_dict(), codex_counts=W.codex.value_counts().to_dict(),
        sonnet_counts=W.sonnet.value_counts().to_dict(), final_counts=fin,
        n_upheld=nU, share_upheld=nU / len(W), share_upheld_ci=cp(nU, len(W)),
        n_rejected=int((W.final == "original").sum()), n_neither=int((W.final == "neither").sum()),
        n_both=int((W.final == "both").sum()), n_unresolved=int((W.final == "unresolved").sum()),
        control_haiku_published=float((K.haiku == "original").mean()), control_codex_published=float((K.codex == "original").mean()),
        control_final_published=float((K.final == "original").mean()),
        control_both_agree_published=float(((K.haiku == "original") & (K.codex == "original")).mean()),
        position_first_rate_haiku=float(np.mean([parse(H[i]["text"])[0] == "1" for i in D.id])),
        position_first_rate_codex=float(np.mean([parse(X[i]["text"])[0] == "1" for i in D.id])),
        usage=use, sonnet_cap_usd=SONNET_CAP)
    json.dump(summ, open(P("results/adjudication_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))

if __name__ == "__main__":
    main()
