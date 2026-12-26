"""Verify the NVIDIA NeMo Skills Challenge19 path for CMIMC problem 7."""
import ast, hashlib, json, re, urllib.request
from pathlib import Path
from source_paths import OUTPUT
from huggingface_hub import HfApi, hf_hub_download
from latex2sympy2_extended import NormalizationConfig, normalize_latex
from math_verify import LatexExtractionConfig, StringExtractionConfig, parse, verify as verify_math
import pyarrow.parquet as pq

COMMIT = "b123c1ac994f105a0624c099725229bfd1fd19d8"
BASE = f"https://raw.githubusercontent.com/NVIDIA-NeMo/Skills/{COMMIT}"
CORRECTED = "7b3ca7c4b417d31b1f97f781f39fc4f97f1b9185"
DATASET = "MathArena/cmimc_2025"
PREP = "nemo_skills/dataset/challenge19/prepare.py"
IDS = "nemo_skills/dataset/challenge19/test.txt"
GRADER = "nemo_skills/evaluation/math_grader.py"
EVALUATOR = "nemo_skills/evaluation/evaluator/math.py"
def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    contents = {}
    for path in (PREP, IDS, GRADER, EVALUATOR):
        with urllib.request.urlopen(f"{BASE}/{path}", timeout=25) as req:
            contents[path] = req.read()
    hashes = ("785643d3b0f3b4929458b1eaba00f51e4700f2a1ba1821f9feb432679aa177cc",
              "585e3276b4e4ddf8686330374eb36113ac9c5c4d1680e2c5ae71d6479272b050",
              "3878306ca260de66bc30135cd468e12a2789a4b2e8215f419e23031b1aeb23c4",
              "1c4f437b4b7eb97934e1c48b087e69d0e3e4894bef106e87df74b546ced8b3f3")
    assert tuple(sha(contents[p]) for p in (PREP, IDS, GRADER, EVALUATOR)) == hashes
    names = {"process_row", "_additional_normalization", "math_equal", "extract_answer", "search_boxed", "search_regex"}
    nodes = [n for path in (PREP, GRADER) for n in ast.parse(contents[path]).body
             if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == names
    assert "cmimc_2025-7" in contents[IDS].decode().splitlines()
    main_rev = HfApi().dataset_info(DATASET, revision="main").sha
    source_file = Path(hf_hub_download(DATASET, "data/train-00000-of-00001.parquet",
                                        repo_type="dataset", revision=CORRECTED))
    assert sha(source_file.read_bytes()) == "36b33008bef3a52aad73a6c78bdfb7def581cd52fc55592ccbc74670970c1f06"
    row, = [v for v in pq.read_table(source_file).to_pylist() if str(v["problem_idx"]) == "7"]
    # Two fixed integer literals only. Use the sync path to avoid Windows
    # worker timeouts in this module-level fixture.
    def parse_sync(*args, **kwargs):
        kwargs.setdefault("parsing_timeout", None)
        return parse(*args, **kwargs)

    def verify_sync(*args, **kwargs):
        kwargs.setdefault("timeout_seconds", None)
        return verify_math(*args, **kwargs)

    for key in ("930", "932"):
        assert parse_sync("$" + key + "$", [LatexExtractionConfig()])

    ns = dict(re=re,NormalizationConfig=NormalizationConfig,normalize_latex=normalize_latex,
              parse=parse_sync,verify=verify_sync,LatexExtractionConfig=LatexExtractionConfig,
              StringExtractionConfig=StringExtractionConfig)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),BASE,"exec"),ns)
    rec = ns["process_row"](row,"cmimc_2025")
    assert rec["id"] == "cmimc_2025-7" and rec["expected_answer"].isdigit() and rec["expected_answer"] == "932"
    fixtures = {}
    for fixture in ("930","932"):
        cand = ns["extract_answer"](r"\boxed{"+fixture+"}")
        fixtures[fixture] = {key: bool(ns["math_equal"](key,cand)) for key in ("930","932")}
    assert fixtures == {"930":{"930":True,"932":False},"932":{"930":False,"932":True}}
    output = {"source_commit":COMMIT,"source_hashes":{p:sha(b) for p,b in contents.items()},
              "challenge19_source_id":rec["id"],"challenge19_loader_pin":None,
              "hub_main_checked":main_rev,"observed_main_is_corrected_revision":main_rev==CORRECTED,
              "revision_used_for_replay":CORRECTED,"expected_answer":rec["expected_answer"],
              "question_sha256":sha(rec["problem"].encode()),"native_symbolic_controls":fixtures,
              "scope":"AST-executed upstream record conversion, extraction and symbolic checker. The prepare.py loader uses unpinned main. Math-Verify execution timeouts are disabled for these two fixed integer fixtures to use synchronous parsing on Windows. No end-to-end prediction pipeline or historical run."}
    print(json.dumps(output,indent=2))
    (OUTPUT/"nemo_cmimc.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")

if __name__ == "__main__":
    main()
