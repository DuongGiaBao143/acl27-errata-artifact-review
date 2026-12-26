"""Item-level lineage matcher: link items of a source table (English MMLU / MMLU-Pro) to the rows
of a copy (same-language or translated), and align their answer options.

Cascade: exact hash -> normalised hash (order-invariant options) -> MinHash/rapidfuzz -> cross-lingual
embedding retrieval re-ranked with option alignment (Hungarian) + numeric anchors, with subject blocking
and a global one-to-one constraint.
"""
import os, re, json, unicodedata, hashlib
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "emb_cache")

def norm(s):
    s = unicodedata.normalize("NFKC", str(s))
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("�", "'")
    s = s.lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s

def h(s): return hashlib.md5(s.encode()).hexdigest()

def exact_key(q, ch): return h(str(q) + "\x1f" + "\x1f".join(map(str, ch)))
def norm_key(q, ch): return h(norm(q) + "\x1f" + "\x1f".join(sorted(norm(c) for c in ch)))

NUM = re.compile(r"\d+(?:[.,]\d+)?")
def anchors(q, ch):
    return set(NUM.findall(str(q) + " " + " ".join(map(str, ch))))

def jacc(a, b):
    if not a and not b: return 0.0
    return len(a & b) / max(1, len(a | b))

# ---------------- option alignment -----------------
def align_options_str(src, tgt):
    from rapidfuzz import fuzz
    S = np.array([[fuzz.ratio(norm(a), norm(b)) / 100 for b in tgt] for a in src])
    r, c = linear_sum_assignment(-S)
    perm = [-1] * len(src); sims = []
    for i, j in zip(r, c):
        if S[i, j] >= 0.6: perm[i] = int(j)
        sims.append(S[i, j])
    return perm, float(np.mean(sims)) if sims else 0.0

def align_options_emb(Es, Et, src_txt=None, tgt_txt=None):
    S = Es @ Et.T
    if src_txt is not None:  # exact string identity (numbers, formulas, names) overrides
        for i, a in enumerate(src_txt):
            for j, b in enumerate(tgt_txt):
                if norm(a) == norm(b): S[i, j] = max(S[i, j], 1.0)
    r, c = linear_sum_assignment(-S)
    perm = [-1] * Es.shape[0]; sims = []
    for i, j in zip(r, c):
        perm[i] = int(j); sims.append(S[i, j])
    return perm, float(np.mean(sims))

# ---------------- encoders -----------------
_enc = {}
def encoder(name):
    if name not in _enc:
        if name in ("mexma", "harrier"):
            from errata_mexma import HarrierEncoder, MexmaEncoder

            _enc[name] = (HarrierEncoder if name == "harrier" else MexmaEncoder)(_paths.get(name))
            return _enc[name]
        from sentence_transformers import SentenceTransformer
        path = {"bge-m3": "BAAI/bge-m3", "e5": "intfloat/multilingual-e5-base"}[name]
        import torch
        dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        _enc[name] = SentenceTransformer(path, device=dev)
        _enc[name].max_seq_length = 256
    return _enc[name]

_mem = {}
_paths = {}


def configure_translation(harrier=None, mexma=None):
    # Embeddings from a previous invocation may belong to different local weights.
    for name, path in (("harrier", harrier), ("mexma", mexma)):
        _paths[name] = path
        release_encoder(name)


def release_encoder(name):
    _enc.pop(name, None)
    for key in [k for k in _mem if k[0] == name]:
        del _mem[key]


def clear_cache(keep_prefix=None):
    for k in list(_mem):
        if keep_prefix is None or not k[1].startswith(keep_prefix): del _mem[k]

def embed(texts, name, tag=None):
    """Embeds with an in-memory cache keyed by (encoder, text)."""
    miss = sorted({t for t in texts if (name, t) not in _mem}, key=len)
    if miss:
        if name in ("mexma", "harrier"):
            miss.sort(key=lambda t: (len(t), t))
            E = encoder(name).encode(miss)
        else:
            pre = "query: " if name == "e5" else ""
            E = encoder(name).encode([pre + t for t in miss], batch_size=64, normalize_embeddings=True,
                                     show_progress_bar=False, convert_to_numpy=True).astype(np.float32)
        for t, e in zip(miss, E): _mem[(name, t)] = e
    return np.stack([_mem[(name, t)] for t in texts]) if texts else np.zeros((0, 1024), np.float32)

def item_text(q, ch): return str(q) + "\n" + " | ".join(map(str, ch))

# ---------------- matcher -----------------
DEFAULT = dict(use_exact=True, use_norm=True, use_minhash=True, use_embed=True, use_optalign=True,
               use_anchor=True, use_block=True, one_to_one=True, encoder="bge-m3", k=10, tau=0.62,
               w_q=0.6, w_opt=0.3, w_anchor=0.1)

def link(src, tgt, cfg=None, tag=None, verbose=False):
    """src: DataFrame[sid, subject, question, choices]; tgt: DataFrame[tid, subject, question, choices].
    Returns DataFrame[sid, tid, stage, score, perm] (one row per linked src item)."""
    cfg = {**DEFAULT, **(cfg or {})}
    src = src.reset_index(drop=True); tgt = tgt.reset_index(drop=True)
    links = {}; used = set()
    def add(si, ti, stage, score, perm):
        links[si] = (ti, stage, score, perm); used.add(ti)
    if cfg["use_exact"]:
        km = {}
        for j, r in enumerate(tgt.itertuples()): km.setdefault(exact_key(r.question, r.choices), []).append(j)
        for i, r in enumerate(src.itertuples()):
            for j in km.get(exact_key(r.question, r.choices), []):
                if j not in used or not cfg["one_to_one"]:
                    add(i, j, "exact", 1.0, list(range(len(r.choices)))); break
    if cfg["use_norm"]:
        km = {}
        for j, r in enumerate(tgt.itertuples()): km.setdefault(norm_key(r.question, r.choices), []).append(j)
        for i, r in enumerate(src.itertuples()):
            if i in links: continue
            for j in km.get(norm_key(r.question, r.choices), []):
                if j not in used or not cfg["one_to_one"]:
                    perm, s = align_options_str(r.choices, tgt.at[j, "choices"]); add(i, j, "norm", 1.0, perm); break
    if cfg["use_minhash"]:
        from datasketch import MinHash, MinHashLSH
        from rapidfuzz import fuzz
        def mh(t):
            m = MinHash(num_perm=64, seed=1); t = norm(t)
            m.update_batch([t[k:k + 5].encode() for k in range(max(1, len(t) - 4))])
            return m
        lsh = MinHashLSH(threshold=0.5, num_perm=64); tm = {}
        for j, r in enumerate(tgt.itertuples()):
            if j in used: continue
            tm[j] = mh(r.question if cfg.get("mh_question_only") else item_text(r.question, r.choices)); lsh.insert(str(j), tm[j])
        cand = []
        for i, r in enumerate(src.itertuples()):
            if i in links: continue
            for js in lsh.query(mh(r.question if cfg.get("mh_question_only") else item_text(r.question, r.choices))):
                j = int(js)
                qs = fuzz.ratio(norm(r.question), norm(tgt.at[j, "question"])) / 100
                perm, os_ = align_options_str(r.choices, tgt.at[j, "choices"])
                sc = 0.7 * qs + 0.3 * os_
                if qs >= cfg.get("mh_qmin", 0.8) and sum(p >= 0 for p in perm) >= min(cfg.get("mh_minopt", 3), len(r.choices)):
                    cand.append((sc, i, j, perm))
        for sc, i, j, perm in sorted(cand, key=lambda x: -x[0]):
            if i in links or (cfg["one_to_one"] and j in used): continue
            add(i, j, "minhash", sc, perm)
    if cfg["use_embed"]:
        todo = [i for i in range(len(src)) if i not in links]
        free = [j for j in range(len(tgt)) if j not in used]
        if todo and free:
            name = cfg["encoder"]
            Es = embed([item_text(src.at[i, "question"], src.at[i, "choices"]) for i in range(len(src))], name, f"{tag}_src" if tag else None)
            Et = embed([item_text(tgt.at[j, "question"], tgt.at[j, "choices"]) for j in range(len(tgt))], name, f"{tag}_tgt" if tag else None)
            S = Es[todo] @ Et[free].T
            if cfg["use_block"] and src.subject.notna().all() and tgt.subject.notna().all():
                ss = np.asarray(src.subject, dtype=object)[todo][:, None]; ts = np.asarray(tgt.subject, dtype=object)[free][None, :]
                S = np.where(ss == ts, S, S - 1.0)
            k = min(cfg["k"], len(free))
            top = np.argpartition(-S, k - 1, axis=1)[:, :k]
            need_opt = cfg["use_optalign"]
            opt_cache = {}
            def opt_emb(df, idx, side):
                key = (side, idx)
                if key not in opt_cache:
                    opt_cache[key] = embed(list(map(str, df.at[idx, "choices"])), name)
                return opt_cache[key]
            if need_opt:  # batch-embed options of all touched rows
                rows_s = sorted(set(todo)); rows_t = sorted(set(free[t] for t in top.ravel()))
                allopt = []
                for i in rows_s: allopt += [("s", i, o) for o in src.at[i, "choices"]]
                for j in rows_t: allopt += [("t", j, o) for o in tgt.at[j, "choices"]]
                E = embed([str(x[2]) for x in allopt], name)
                p = 0
                for i in rows_s:
                    n = len(src.at[i, "choices"]); opt_cache[("s", i)] = E[p:p + n]; p += n
                for j in rows_t:
                    n = len(tgt.at[j, "choices"]); opt_cache[("t", j)] = E[p:p + n]; p += n
            cand = []
            for a, i in enumerate(todo):
                anc_s = anchors(src.at[i, "question"], src.at[i, "choices"]) if cfg["use_anchor"] else None
                for t in top[a]:
                    j = free[t]; qs = float(S[a, t])
                    if need_opt:
                        perm, os_ = align_options_emb(opt_cache[("s", i)], opt_cache[("t", j)], src.at[i, "choices"], tgt.at[j, "choices"])
                    else:
                        perm, os_ = list(range(min(len(src.at[i, "choices"]), len(tgt.at[j, "choices"])))), 0.0
                    an = jacc(anc_s, anchors(tgt.at[j, "question"], tgt.at[j, "choices"])) if cfg["use_anchor"] else 0.0
                    if need_opt:
                        sc = cfg["w_q"] * qs + cfg["w_opt"] * os_ + cfg["w_anchor"] * an
                        sc /= (cfg["w_q"] + cfg["w_opt"] + (cfg["w_anchor"] if cfg["use_anchor"] else 0))
                    else:
                        sc = (cfg["w_q"] * qs + (cfg["w_anchor"] * an if cfg["use_anchor"] else 0)) / (cfg["w_q"] + (cfg["w_anchor"] if cfg["use_anchor"] else 0))
                    cand.append((sc, i, j, perm))
            cand.sort(key=lambda x: -x[0])
            if cfg.get("taus"):  # sweep mode (code/lineage_sweep.py): one scoring pass, greedy acceptance per tau
                outs = {}
                for t_ in cfg["taus"]:
                    L_, U_ = dict(links), set(used)
                    for sc, i, j, perm in cand:
                        if sc < t_: break
                        if i in L_ or (cfg["one_to_one"] and j in U_): continue
                        L_[i] = (j, "embed", sc, perm); U_.add(j)
                    outs[t_] = pd.DataFrame([dict(sid=src.at[i, "sid"], tid=tgt.at[v[0], "tid"], stage=v[1], score=v[2], perm=v[3]) for i, v in L_.items()],
                                            columns=["sid", "tid", "stage", "score", "perm"])
                return outs
            for sc, i, j, perm in cand:
                if sc < cfg["tau"]: break
                if i in links or (cfg["one_to_one"] and j in used): continue
                add(i, j, "embed", sc, perm)
    out = [dict(sid=src.at[i, "sid"], tid=tgt.at[v[0], "tid"], stage=v[1], score=v[2], perm=v[3]) for i, v in links.items()]
    return pd.DataFrame(out, columns=["sid", "tid", "stage", "score", "perm"])

def map_answer(perm, tgt_ans):
    """Given perm (src option i -> tgt option perm[i]) and tgt answer index, return src option index (or -1 = new option)."""
    if tgt_ans is None: return None
    for i, j in enumerate(perm):
        if j == tgt_ans: return i
    return -1
