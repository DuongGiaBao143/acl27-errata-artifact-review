"""Per-candidate inclusion/exclusion log for the cross-family census (round 6).
Every Hub discovery hit (data/xfam/discover.json, top 60 per search term, accessed 2026-11-19) with >= 300 downloads in 30
days, plus every census copy below that threshold, gets one row: decision (included / excluded) and a reason from a fixed
list. Reasons were assigned by reading each repo's file list and dataset card (cached by `--fetch` in
data/xfam/candidates_info.json; one request per repo, 1 s apart).
The MMLU census (top 200, data/copies/registry.json) is logged from its own registry and skip list.
Output results/xfam_candidates.csv"""
import os, sys, json, time
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda *a: os.path.join(ROOT, *a)
INFO = P("data/xfam/candidates_info.json")
THRESH = 300

# Exclusion reasons (fixed vocabulary)
R_TRAIN = "training/SFT data or model outputs built from the train split (not the evaluated split)"
R_DUMP = "model predictions, rollouts, hidden states or annotations of model outputs (not a benchmark copy)"
R_SYNTH = "new synthetic items seeded from the benchmark (no item is a copy of a source item)"
R_TASK = "reformulated as a different task (retrieval/embedding, error localisation, sycophancy, vision)"
R_SOLONLY = "code solutions only, no tests (cannot carry a test fix)"
R_NOSCOPE = "does not contain the corrected subset (BBH: no object_counting)"
R_NOID = "translation without ids, row order differs from the source (not linkable by our anchors)"
R_GATED = "gated or no loadable evaluation files"
R_OTHERB = "different benchmark matched by the search term"
R_BELOW = "below 300 downloads and no harness reference"
R_TRAINSPLIT = "fetched and checked: its test split holds no item of the evaluated split (drawn from the train split)"
R_LOADER = "loading script only, no data files (the rule requires loading without a custom script)"
R_PLONLY = "fetched configurations are programming-language translations only"

# hand-assigned decisions for discovery hits that are not in the census (read from file lists and cards; see --fetch)
EXCLUDE = {
 # GSM8K
  "LazyAGI/GSM8K_Deepseek_R1_Distill-Data-7148": R_TRAIN,
 "horus-ai-labs/R1-Dstill-SFT-gsm8k": R_TRAIN, "N8Programs/gsm8k-r1": R_TRAIN, "gretelai/gretel-math-gsm8k-v1": R_SYNTH,
 "praneethd7/gsm8k_sycophancy": R_TASK,
 "Mathoctopus/GSM8KInstruct_Parallel": R_TRAIN, "oaksharks/qwen3-32b-gsm8k-cot": R_DUMP, "zaydzuhri/OpenMathInstruct-2-GSM8K-Text": R_SYNTH, "lorn666/maxrl_smollm2_360m_gsm8k_rollouts": R_DUMP,
 "Orion-zhen/gsm8k-r1-qwen-32b": R_DUMP, "jerryjsjsj/gsm8k-qwen3.5-teacher-traces": R_DUMP, "keskin-oguzhan/gsm8k_rft": R_TRAIN,
 "meta-math/MetaMathQA_GSM8K_zh": R_SYNTH, "hkust-nlp/dart-math-pool-gsm8k": R_TRAIN,
 "sfanm/gsm8k-boxed-b16r1k-val-dumps": R_DUMP, "divelab/combined_gsm8k_math_dataset_dapo_math_17k_Qwen3-4B_ntokens2048_sft": R_TRAIN,
 "fchaubard/GSM8k_expanded": R_DUMP, "llama-lang-adapt/Translated-GSM8K": R_TRAINSPLIT,
 "PursuitOfDataScience/gsm8k-thinking": R_DUMP, "PaddlePaddle/GSM8K_distilled_zh": R_DUMP, "mcding-org/Easy2Hard-GSM8K-GPT": R_DUMP,
 "mudkip02/gsm8k-multilingual-filtered-all-lang": R_TRAIN, "zen-E/GSM8k-Aug-NL": R_TRAIN, "3mmyzhou/gsm8k-error-localization": R_TASK, "Undi95/gsm8k-R1": R_DUMP,
  "ZJU-REAL/GSM8K-V": R_TASK, "thesven/gsm8k-reasoning": R_DUMP,
 # HumanEval
 "SimulatedScience/secret-loyalties_humaneval_hidden-states": R_DUMP, "ljvmiranda921/gsd-humaneval-annotations": R_DUMP,
 "embedding-benchmark/HumanEval": R_TASK, "loubnabnl/humaneval_infilling": R_TASK, "BOB12311/kodcode-humaneval-like": R_SYNTH,
 "lesserafimlover/humaneval_style_10k": R_SYNTH, "liu-hanghang/human-eval-results": R_DUMP,
 "dslighfdsl/human_eval_cpp": R_DUMP, "dslighfdsl/humaneval_java": R_DUMP, "dslighfdsl/humaneval_go": R_DUMP, "dslighfdsl/humaneval_js": R_DUMP,
 "dslighfdsl/humaneval_python": R_DUMP, "floatai/HumanEval-XL": R_LOADER,
 # MBPP
 "allenai/multilingual_mbpp": R_SOLONLY, "redwoodresearch/mbpp_extended": R_TRAIN, "lmarena-ai/PPE-MBPP-Plus-Best-of-K": R_DUMP,
 "chrisjcundy/mbpp-synthetic-v3": R_SYNTH, "embedding-benchmark/MBPP": R_TASK, "RL-Forgetting-Experiments-3/mbpp-code-sft-artifacts": R_DUMP,
 "RL-Forgetting-Experiments-3/mbpp-code-rl-artifacts": R_DUMP,
 # HellaSwag
 "ellamind/hellaswag-multilingual": R_SYNTH, "mteb/HellaSwag": R_TASK,
 # TruthfulQA
 "alexandrainst/m_truthfulqa": R_NOID, "fair-forward/truthfulqa-autotranslated": R_NOID, "jon-tow/okapi_truthfulqa": R_NOID,
 "britllm/truthfulqa_welsh": R_NOID, "EleutherAI/truthful_qa_mc": R_LOADER,
 # BBH
 "lighteval/bbh": R_NOSCOPE, "bengaliAI/BigBenchHard": R_DUMP, "maveriq/bigbenchhard": R_LOADER, "JaeWooShin/qwen3-14b-mmlupro-lcb-bbh": R_DUMP, "JaeWooShin/llama-3.1-8b-mmlupro-lcb-bbh": R_DUMP,
}
R_DUP = "same repository under a renamed organisation (an included repo)"
R_PRO = "copy of MMLU-Pro (a derived benchmark); MMLU-Pro and MMLU-ProX are in the census, further MMLU-Pro copies are not followed"
R_EARLIER = "earlier release of the correction itself (MMLU-Redux 1.0) or a copy built on it"
R_MODAL = "different modality (speech, video) or a different benchmark that reuses the name"
R_SELF = "the correction itself (fix source, not a copy); fetched directly, not via the name query"
R_KNOWN = "meets the rule (known derivative added by hand: not among the name query's top-60 hits)"
R_NOLINK = "eligible translation, not linkable with exact text or key-validated row position (needs the GPU cascade); logged, not in the census"
EXCLUDE_MMLU = {
 "CohereLabs/Global-MMLU": R_DUP, "CohereLabs/Global-MMLU-Lite": R_DUP,
 "gililior/mmlu-prox-eval-predictions": R_DUMP, "PromptEval/PromptEval_MMLU_full": R_DUMP, "PromptEval/PromptEval_MMLU_correctness": R_DUMP,
 "3ae3ae3ae/mmlu-prox-lite-evals": R_DUMP, "TIGER-Lab/mmlu_pro_leaderboard_submission": R_DUMP, "dnarso/v100-ds-mmlu": R_DUMP,
 "JaeWooShin/qwen3-14b-mmlupro-lcb-bbh": R_DUMP, "JaeWooShin/llama-3.1-8b-mmlupro-lcb-bbh": R_DUMP, "leafspark/MMLU-Pro-Results": R_DUMP,
 "guanning-ai/DeepSeek-1.5B_mmlu-pro_16384_train0test8": R_DUMP, "lmarena-ai/PPE-MMLU-Pro-Best-of-K": R_DUMP, "Mumon/mmlu-pro-self-cot-deepseek-r1": R_DUMP,
 "PRHW/loom-benchmark-mmlu-pro": R_TASK, "JRQi/Global-MMLU-emb": R_TASK,
 "Brench/MMLU-Pro-CoT-Train-43K": R_TRAIN, "Brench/MMLU-Pro-CoT-Train-84K": R_TRAIN, "kz919/mmlu-auxiliary-train-auto-labelled": R_TRAIN,
 "UW-Madison-Lee-Lab/MMLU-Pro-CoT-Train-Labeled": R_TRAIN, "UW-Madison-Lee-Lab/MMLU-Pro-CoT-Eval": R_DUMP, "andresnowak/mmlu-auxiliary-train-10-choices": R_TRAIN,
 "HPAI-BSC/MMLU-medical-cot-llama31": R_DUMP, "ankner/mmlu-pro-CoT": R_TRAIN, "recogna-nlp/dpo-mmlu-ptbr": R_TRAIN,
 "Portuguese-MMLU/mmlu-pt-knowledge-annotated": R_TRAIN, "Portuguese-MMLU/mmlu-pt-deduplicated": R_TRAIN, "Portuguese-MMLU/mmlu-pt-revised": R_TRAIN,
 "Portuguese-MMLU/mmlu-pt-undergraduate": R_MODAL, "mmlu-pt/mmlu-pt-undergraduate-full": R_MODAL, "hishab/titulm-bangla-mmlu": R_MODAL,
 "MBZUAI-LLM/Mobile-MMLU": R_MODAL, "microsoft/MMLU-CF": R_MODAL, "Enxin/Video-MMLU": R_MODAL, "mistralai/mmlu_speech": R_MODAL,
 "MBZUAI/Dialectal-Arabic-MMLU": R_MODAL,
 "tokyotech-llm/MMLU-ProX-Japanese": R_PRO, "tokyotech-llm/MMLU-Pro-English": R_PRO, "tokyotech-llm/MMLU-ProX-English": R_PRO, "JudSacr/MMLU-ProX": R_PRO,
 "sjyuxyz/MMLU-Pro-with-subset": R_PRO, "hirundo-io/mmlu-pro-multi-choice": R_PRO, "ilsp/MMLU-Pro_greek": R_PRO,
 "edinburgh-dawg/mmlu-redux": R_EARLIER, "Green-Sky/mmlu-redux-for-llama.cpp": R_EARLIER,
 "lukaemon/mmlu": R_LOADER, "NLPCoreTeam/mmlu_ru": R_LOADER,
}
# reasons that were re-checked in round 6 and led to inclusion (added to xfam_fetch.COPIES / xfam_census.py)
# in the census with < 300 downloads: included through a harness reference (evidence file in data/harness/)

def fetch():
    from huggingface_hub import HfApi
    api = HfApi(); D = json.load(open(P("data/xfam/discover.json")))
    info = json.load(open(INFO)) if os.path.exists(INFO) else {}
    extra = [dict(id=r, downloads=THRESH) for r in pd.read_csv(P("results/xfam_table_copies.csv")).repo.dropna().unique() if "/" in str(r)]
    DM = json.load(open(P("data/xfam/discover_mmlu.json"))) if os.path.exists(P("data/xfam/discover_mmlu.json")) else {}
    for k, v in list(D.items()) + [("census", extra)] + [(k, v) for k, v in DM.items() if not k.startswith("_")]:
        if k.startswith("_"): continue
        for r in v:
            if (r["downloads"] or 0) < THRESH or r["id"] in info: continue
            for attempt in range(4):
                try:
                    di = api.dataset_info(r["id"], files_metadata=False)
                    card = (di.card_data.to_dict() if di.card_data else {})
                    info[r["id"]] = dict(files=[s.rfilename for s in (di.siblings or [])][:300], tags=list(di.tags or [])[:60],
                                         configs=[c.get("config_name") for c in card.get("configs", [])][:60] if isinstance(card.get("configs"), list) else [],
                                         gated=str(getattr(di, "gated", "")), sha=di.sha)
                    break
                except Exception as e:
                    info[r["id"]] = dict(error=repr(e)[:200]); time.sleep(2 ** attempt)
            json.dump(info, open(INFO, "w"), indent=1); time.sleep(1.0)
    info["_accessed"] = "2026-11-19"; json.dump(info, open(INFO, "w"), indent=1)

def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xfam_fetch as XF, xfam_analysis as XA
    ADDED = {r for v in XF.ADDED_R6.values() for r in v}
    HARNESS_REF = {r: f"included: referenced by a harness task ({f.split('/tasks/')[-1]})" for r, f in XA.HARNESS_REF.items()}
    D = json.load(open(P("data/xfam/discover.json")))
    T = pd.read_csv(P("results/xfam_table_copies.csv"))
    incl = T[T.downloads_30d.notna()].groupby("repo").agg(family=("family", lambda s: ",".join(sorted(set(s)))), edge=("edge", "first"),
                                                       downloads=("downloads_30d", "max")).reset_index()
    inrepo = set(incl.repo)
    rows, seen = [], set()
    for k, v in D.items():
        if k.startswith("_"): continue
        fam = k.split(":")[0]
        for r in v:
            key = (fam, r["id"])
            if key in seen: continue
            seen.add(key); dl = r["downloads"] or 0
            if r["id"] in inrepo:
                e = incl[incl.repo == r["id"]].edge.iloc[0]
                reason = "included" if dl >= THRESH else (HARNESS_REF.get(r["id"]) or "below threshold, no harness reference: reported apart, not in any denominator")
                rows.append(dict(family=fam, repo=r["id"], downloads_30d=dl, created=r["created"][:10], decision="included", edge=e,
                                 reason=reason, added_round6=r["id"] in ADDED))
            elif dl >= THRESH:
                rows.append(dict(family=fam, repo=r["id"], downloads_30d=dl, created=r["created"][:10], decision="excluded", edge="",
                                 reason=EXCLUDE.get(r["id"], "UNREVIEWED"), added_round6=False))
    # MMLU: re-run of the top-200 query (data/xfam/discover_mmlu.json); lineage-frame copies, supplement copies, exclusions
    DM = json.load(open(P("data/xfam/discover_mmlu.json")))["mmlu:mmlu"]
    SC = pd.read_csv(P("results/mmlu_supplement_copies.csv")) if os.path.exists(P("results/mmlu_supplement_copies.csv")) else pd.DataFrame(columns=["copy", "linkable"])
    link_ok = set(SC[SC.linkable == True]["copy"]); supp = set(SC["copy"])
    mm = T[T.family == "mmlu"]; frame = set(mm.repo.dropna()) | {"Stevross/mmlu", "sarvamai/mmlu-indic", "edinburgh-dawg/mmlu-redux-2.0", "cais/mmlu"}
    seen_m = set()
    for r in DM:
        dl = r["downloads"] or 0; rid = r["id"]; seen_m.add(rid)
        if (mm.repo == rid).any() and mm[mm.repo == rid].downloads_30d.notna().any():
            dl = float(mm[mm.repo == rid].downloads_30d.max())  # lineage-frame repos: the count of the census snapshot (2026-11-10)
        if rid in frame and rid not in supp:
            e = mm[mm.repo == rid].edge.iloc[0] if (mm.repo == rid).any() else ("correction" if "redux" in rid else ("original" if rid == "cais/mmlu" else "mirror"))
            rows.append(dict(family="mmlu", repo=rid, downloads_30d=dl, created=r["created"][:10], decision="included", edge=e,
                             reason="meets the rule (MMLU lineage frame, linked by the full cascade)" if dl >= THRESH or rid in HARNESS_REF else (HARNESS_REF.get(rid) or "below threshold, no harness reference: reported apart, not in any denominator"), added_round6=False))
        elif rid in supp:
            ok_ = rid in link_ok
            rows.append(dict(family="mmlu", repo=rid, downloads_30d=dl, created=r["created"][:10], decision="included" if ok_ else "excluded",
                             edge=SC[SC["copy"] == rid].edge.iloc[0], reason="meets the rule (MMLU, linked by exact text or key-validated row position)" if ok_ else R_NOLINK, added_round6=True))
        elif dl >= THRESH:
            rows.append(dict(family="mmlu", repo=rid, downloads_30d=dl, created=r["created"][:10], decision="excluded", edge="",
                             reason=EXCLUDE_MMLU.get(rid, "UNREVIEWED"), added_round6=False))
    for _, r in mm[mm.downloads_30d.notna()].iterrows():  # lineage-frame copies not among the re-run's top 200
        if r.repo in seen_m: continue
        rows.append(dict(family="mmlu", repo=r.repo, downloads_30d=r.downloads_30d, created=r.created, decision="included", edge=r.edge,
                         reason=("meets the rule (MMLU lineage frame; outside the re-run's top 200)" if (r.downloads_30d >= THRESH or r.repo in HARNESS_REF) else "below threshold, no harness reference: reported apart, not in any denominator"),
                         added_round6=False))
    # final consolidation (R3 #2/W5): census copies of the six new families that were added from known derivatives
    # (tinyBenchmarks subsets, MGSM, MultiPL-E, InstructHumanEval) and are not among the name query's top-60 hits
    for _, r in T[T.downloads_30d.notna() & (T.family != "mmlu")].drop_duplicates(["family", "repo"]).iterrows():
        if (r.family, r.repo) in seen: continue
        seen.add((r.family, r.repo)); dl = float(r.downloads_30d)
        rows.append(dict(family=r.family, repo=r.repo, downloads_30d=dl, created=str(r.created)[:10], decision="included", edge=r.edge,
                         reason=(R_SELF if r.edge in ("correction", "original") else R_KNOWN if dl >= THRESH or r.repo in HARNESS_REF else "below threshold, no harness reference: reported apart, not in any denominator"),
                         added_round6=False))
    L = pd.DataFrame(rows)
    L.loc[L.reason.str.startswith("below threshold"), "decision"] = "reported apart"
    L.loc[L.reason.isin([R_NOLINK, R_NOID]), "decision"] = "not linked"
    L.loc[L.reason == "included", "reason"] = "meets the rule (Hub search, top 60)"
    L = L.sort_values(["family", "decision", "downloads_30d"], ascending=[True, False, False])
    L.to_csv(P("results/xfam_candidates.csv"), index=False)
    print(L.groupby(["family", "decision"]).size()); print(L[L.reason == "UNREVIEWED"].to_string())
    print(L.reason.value_counts().to_string())

if __name__ == "__main__":
    fetch() if "--fetch" in sys.argv else main()
