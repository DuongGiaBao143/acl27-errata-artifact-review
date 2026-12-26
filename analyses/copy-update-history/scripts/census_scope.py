"""Resolve the exact frozen census input paths and their evaluated configurations."""
import json
import re
from functools import lru_cache
from pathlib import PurePosixPath

from build_roster import ARCHIVE, read_rows

DATA = ARCHIVE / "data"
RESULTS = ARCHIVE / "results"


def manifest(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class Census:
    def __init__(self):
        self.main = manifest("manifest.json")
        self.cross = manifest("xfam/manifest.json")
        self.supp = manifest("xfam/manifest_mmlu_supp.json")
        self.configs = {}
        for file, field in [("propagation_summary.csv", "config"),
                            ("mmlu_supplement_copies.csv", "cfg"),
                            ("xfam_copies.csv", "config")]:
            for r in read_rows(RESULTS / file):
                if field == "cfg" and r.get("linkable") != "True":
                    continue
                key = (r.get("family", "mmlu"), r["copy"])
                self.configs.setdefault(key, set()).add(r[field])

    def scope(self, row):
        family, repo, copy = row["family"], row["repo_id"], row["copy"]
        cfgs = self.configs.get((family, copy), set())
        slug = repo.replace("/", "__")
        if family == "mmlu" and repo in self.main:
            info = self.main[repo]
            root = DATA / "raw" / slug
            # propagation.py pools subject configs as "all"; the loader skips the aggregate shard.
            if repo in {"hails/mmlu_no_train", "tasksource/mmlu", "jadeyang12/mmlu",
                        "lighteval/mmlu", "navitrix/mmlu", "nthngdy/mmlu_shuffled"}:
                cfgs = {p.split("/")[0] for p in local_paths(root, "*/test-*.parquet")} - {"all"}
            paths = primary_mmlu(repo, root, cfgs)
            source = "load_copies.py + propagation_summary.csv"
            snapshot = "2026-11-10"
        elif family == "mmlu":
            info = self.supp[repo]
            paths = supplement(repo, info["files"], cfgs)
            source = "mmlu_supplement.py + mmlu_supplement_copies.csv (linkable)"
            snapshot = self.supp["_accessed"]
        else:
            if copy.endswith(" [mirror]"):
                cfgs = {"python"}
            key = family + "::" + repo
            if key in self.cross:
                info = self.cross[key]
                paths = cross_paths(repo, info["files"], cfgs)
                source = "xfam_census.py + xfam_copies.csv"
            else:
                info = self.main[repo]
                paths = gsm_paths(repo, DATA / "raw" / slug, cfgs)
                source = "gsm8k_case.py + xfam_copies.csv"
            snapshot = self.cross["_accessed"]
        actual = {c for values in paths.values() for c in values}
        if not paths or actual != cfgs:
            raise ValueError(f"Config coverage differs: missing={sorted(cfgs-actual)}, extra={sorted(actual-cfgs)}")
        split = {"hellaswag": "validation", "truthfulqa": "validation",
                 "bbh": "object_counting (full task file)"}.get(family, "test")
        if repo == "MBZUAI/human_translated_arabic_mmlu":
            split = "MMLU test (stored as train)"
        if repo == "baber/multilingual_mmlu":
            split = "MMLU test; Hub split = locale, Hub config = subject"
        if repo == "iNeil77/HumanEval-XL":
            split = "HumanEval test; Hub config = python, Hub split = language"
        return info["sha"], snapshot, paths, split, source


@lru_cache(maxsize=1)
def archived_file_names():
    return [r["path"] for r in read_rows(ARCHIVE / "raw_inventory.csv")]


def local_paths(root, pattern):
    # The compact archive records the original filenames and checksums.
    # All original glob patterns are relative and have a fixed directory depth.
    if (ARCHIVE / "raw_inventory.csv").is_file():
        prefix = root.relative_to(ARCHIVE).as_posix() + "/"
        depth = len(PurePosixPath(pattern).parts)
        names = (PurePosixPath(name[len(prefix):]) for name in archived_file_names()
                 if name.startswith(prefix))
        return sorted(p.as_posix() for p in names if len(p.parts) == depth and p.match(pattern))
    return sorted(p.relative_to(root).as_posix() for p in root.glob(pattern) if p.is_file())


def primary_mmlu(repo, root, configs):
    # Patterns and configuration extraction mirror each registered load_copies.py reader.
    rule = {
        "EC-DGT-AI/EU-MMLU": ("data/test/*/*.parquet", "parent"),
        "Eurolingua/mmlux": ("hendrycks_*_test.jsonl", "mmlux"),
        "MBZUAI/human_translated_arabic_mmlu": ("*/train-*.parquet", "single"),
        "NiniCat/MMLU-SR": ("*_test/*.csv", "sr"),
        "OVHaiLLM/MMLU_ru": ("*/test/data.parquet", "single"),
        "OpenLLM-Ro/ro_mmlu": ("ro_test.json", "single"),
        "TIGER-Lab/MMLU-Pro": ("data/test-*.parquet", "single"),
        "baber/multilingual_mmlu": ("*/*/*.parquet", "top"),
        "giovanivaldrighi/mmlu": ("data/test-00000-of-00001.parquet", "single"),
        "jon-tow/okapi_mmlu": ("data/*_test.json", "okapi"),
        "openai/MMMLU": ("test/mmlu_*.csv", "mmmlu"),
        "sapienzanlp/mmlu_italian": ("mmlu.test.json", "single"),
        "sarvamai/mmlu-indic": ("en/test-*.parquet", "single"),
    }
    pattern, mode = rule.get(repo, ("*/test-*.parquet", "parent"))
    paths = {}
    for path in local_paths(root, pattern):
        p = PurePosixPath(path)
        if repo in {"MBZUAI/human_translated_arabic_mmlu", "OVHaiLLM/MMLU_ru"} and "all" in p.parts:
            continue
        if mode == "single":
            cfg, = configs
        elif mode == "parent":
            cfg = p.parent.name
        elif mode == "sr":
            cfg = p.parent.name.removesuffix("_test")
        elif mode == "top":
            cfg = p.parts[0]
        elif mode == "okapi":
            cfg = p.name.split("_")[0]
        elif mode == "mmmlu":
            cfg = p.stem[5:]
        else:
            cfg = p.name.split("_")[-2].lower()
        if cfg in configs:
            paths[path] = [cfg]
    return paths


def supplement(repo, files, configs):
    paths = {}
    for path in files:
        if "all" in path.split("/") or "auxiliary" in path:
            continue
        if repo == "INSAIT-Institute/rit-mmlu":
            cfg = path.split("/")[0]
        elif repo in {"LumiOpen/opengpt-x_mmlux", "akanepajs/mmlux-research"}:
            m = re.search(r"_([A-Z]{2})_test\.jsonl$", path)
            cfg = m[1] if m else "multi"
        else:
            cfg, = configs
        if cfg in configs:
            paths[path] = [cfg]
    return paths


def gsm_paths(repo, root, configs):
    patterns = {"Eurolingua/gsm8kx": "gsm8k_*_test.jsonl", "juletxara/mgsm": "*/test-*.parquet",
                "sarvamai/gsm8k-indic": "*/test-*.parquet", "OpenLLM-Ro/ro_gsm8k": "*test*",
                "pss0204/gsm8k_test": "*/test-*", "zhuzilin/gsm8k": "test.parquet"}
    paths = {}
    for path in local_paths(root, patterns[repo]):
        if len(configs) == 1:
            cfg, = configs
        elif repo == "Eurolingua/gsm8kx":
            cfg = path.split("_")[1]
        else:
            cfg = path.split("/")[0]
        if cfg in configs:
            paths[path] = [cfg]
    return paths


def cross_paths(repo, files, configs):
    paths = {}
    for path in files:
        p = PurePosixPath(path)
        if repo == "Joschka/big_bench_hard" and p.parent.name != "object_counting":
            continue
        if repo == "zai-org/humaneval-x" and path != "data/python/data/humaneval.jsonl":
            continue
        if repo == "bigcode/humanevalpack" and p.parent.name != "python":
            continue
        if repo == "ai4bharat/indic-gsm8k":
            paths[path] = sorted(configs)  # parallel language columns in one test file
            continue
        if len(configs) == 1:
            cfg, = configs
        elif repo == "iNeil77/HumanEval-XL":
            cfg = p.name.split("-")[0]
        elif "truthfulqax" in repo:
            cfg = "_".join(p.name.split("_")[1:3])
        elif repo == "Eurolingua/hellaswagx":
            cfg = p.name.split("_")[-2]
        else:
            cfg = p.parent.name
        if cfg in configs:
            paths[path] = [cfg]
    return paths
