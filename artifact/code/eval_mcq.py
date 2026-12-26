"""Log-likelihood letter scoring for 4-way MCQ items (lm-eval-harness style).
For each item we store the log-probabilities of the next tokens ' A',' B',' C',' D'
after the prompt, so that any label set (original / errata-forwarded) can be scored offline.

usage: python code/eval_mcq.py --model Qwen/Qwen2.5-0.5B-Instruct --items data/items/eval_en.parquet --tag en [--template t1]
"""
import argparse, os, time, json
import numpy as np, pandas as pd, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = "ABCD"

def prompt(row, template):
    subj = row["subject"].replace("_", " ")
    ch = list(row["choices"])
    if template == "t1":  # lm-eval-harness / original MMLU style
        s = f"The following are multiple choice questions (with answers) about {subj}.\n\n"
        s += row["question"].strip() + "\n" + "".join(f"{L[i]}. {c}\n" for i, c in enumerate(ch)) + "Answer:"
    elif template == "t2":  # alternative format for robustness
        s = f"Question: {row['question'].strip()}\n" + "".join(f"({L[i]}) {c}\n" for i, c in enumerate(ch))
        s += "Respond with the letter of the correct option.\nAnswer:"
    else:
        raise ValueError(template)
    return s

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--template", default="t1")
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--outdir", default="results/preds")  # e.g. results/preds_determinism for the batch-size check
    a = ap.parse_args()
    out_dir = os.path.join(ROOT, a.outdir, a.model.split("/")[-1])
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{a.tag}_{a.template}.parquet")
    if os.path.exists(out):
        print("exists", out); return
    df = pd.read_parquet(a.items)
    if a.limit: df = df.head(a.limit)
    tok = AutoTokenizer.from_pretrained(a.model)
    tok.padding_side = "left"
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    DEV = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")  # round 4: also runs on CUDA
    model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16).to(DEV).eval()
    # candidate token ids for " A".." D" (and "A".."D" fallback): take logsumexp of both variants
    cand = []
    for l in L:
        ids = set()
        for v in (" " + l, l):
            t = tok.encode(v, add_special_tokens=False)
            if len(t) == 1: ids.add(t[0])
        cand.append(sorted(ids))
    prompts = [prompt(r, a.template) for _, r in df.iterrows()]
    # sort by length for efficient batching
    order = np.argsort([len(p) for p in prompts])[::-1]
    lp = np.zeros((len(df), 4), dtype=np.float32)
    t0 = time.time()
    with torch.no_grad():
        for b in range(0, len(order), a.bs):
            idx = order[b:b + a.bs]
            enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, truncation=True, max_length=2048).to(DEV)
            logits = model(**enc).logits[:, -1, :].float()
            logp = torch.log_softmax(logits, -1)
            for k, c in enumerate(cand):
                lp[idx, k] = torch.logsumexp(logp[:, c], -1).cpu().numpy()
            if b % (a.bs * 50) == 0:
                print(f"{b}/{len(order)} {time.time()-t0:.0f}s", flush=True)
    res = pd.DataFrame({"uid": df["uid"].values, "lpA": lp[:, 0], "lpB": lp[:, 1], "lpC": lp[:, 2], "lpD": lp[:, 3]})
    res["pred"] = lp.argmax(1)
    res.to_parquet(out)
    meta = {"model": a.model, "items": a.items, "n": len(df), "template": a.template, "seconds": time.time() - t0,
            "cand_ids": cand, "device": DEV, "torch": torch.__version__, "bs": a.bs}
    json.dump(meta, open(out.replace(".parquet", ".json"), "w"), indent=1)
    print("done", out, f"{time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
