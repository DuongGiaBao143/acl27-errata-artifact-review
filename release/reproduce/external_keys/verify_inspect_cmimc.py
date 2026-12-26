"""Run the registered Inspect CMIMC loader functions against exact pinned local HF rows."""
import ast, functools, hashlib, json, urllib.request
from collections import UserDict
from pathlib import Path
from source_paths import OUTPUT
from types import SimpleNamespace
from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq

INSPECT_COMMIT = "04caa94"
URI = f"https://raw.githubusercontent.com/Mamiglia/inspect-matharena/{INSPECT_COMMIT}/src/matharena/matharena.py"
DATA = "MathArena/cmimc_2025"
OLD = "8f27517ce4ad1d05e023c0e7eca4344754ba2a04"
NEW = "7b3ca7c4b417d31b1f97f781f39fc4f97f1b9185"
DATA_HASH = {
    OLD: "7f290e5564265e57b0fe91c72bde2f1a06ca147148b7787084c54a0354abfcce",
    NEW: "36b33008bef3a52aad73a6c78bdfb7def581cd52fc55592ccbc74670970c1f06",
}
def digest(data):
    return hashlib.sha256(data).hexdigest()

def verify():
    source = urllib.request.urlopen(URI, timeout=25).read()
    assert digest(source) == "84332b37846d6b34cdd4e0d71ef0c606d464b360b63279506efb15d9d32238b1"
    tree = ast.parse(source)
    selection = {"HF_REVISIONS", "_PromptFields", "competition_dataset", "record_to_sample"}
    selected = []
    for node in tree.body:
        name = getattr(node, "name", None)
        if isinstance(node, ast.AnnAssign):
            name = getattr(node.target, "id", None)
        if name in selection:
            selected.append(node)
    assert len(selected) == len(selection)
    data = {}
    for revision, expected in DATA_HASH.items():
        p = Path(hf_hub_download(DATA, "data/train-00000-of-00001.parquet", repo_type="dataset", revision=revision))
        assert digest(p.read_bytes()) == expected
        data[revision] = pq.read_table(p).to_pylist()
    calls = []
    def dataset(path, *, split, revision, sample_fields):
        assert path == DATA and split == "train"
        calls.append(revision)
        return [sample_fields(row) for row in data[revision]]
    instruction = "{problem}"
    ns = {
        "hf_dataset": dataset,
        "partial": functools.partial,
        "Sample": SimpleNamespace,
        "UserDict":UserDict,
        "_supported_config": lambda c: {"dataset_path": DATA, "instruction": instruction, "n_problems": 40},
    }
    import __future__
    exec(compile(ast.Module(body=selected,type_ignores=[]),URI,"exec",flags=__future__.annotations.compiler_flag),ns)
    a = {v.id: v for v in ns["competition_dataset"]("cmimc/cmimc_2025")}
    b = {v.id: v for v in ns["competition_dataset"]("cmimc/cmimc_2025", revision=NEW)}
    assert len(a) == len(b) == 40 and a.keys() == b.keys()
    assert calls == [OLD, NEW]
    qdiff = [k for k in a if a[k].input != b[k].input]
    adiff = [k for k in a if a[k].target != b[k].target]
    assert qdiff == ["23"] and adiff == ["7"]
    assert a["7"].input == b["7"].input and (a["7"].target,b["7"].target) == ("930","932")
    output = {
        "code": URI,
        "source_sha256": digest(source),
        "data_sha256": DATA_HASH,
        "configured_default_revision": calls[0],
        "corrected_revision_override": calls[1],
        "split": "train",
        "items": len(a),
        "different_question_ids": qdiff,
        "different_reference_ids": adiff,
        "focus_question_sha256": digest(a["7"].input.encode()),
        "default_target": a["7"].target,
        "corrected_target": b["7"].target,
        "boundary_substitutions": "Config instruction held to the problem only. Hugging Face I/O replaced with hash-verified cached rows and the Sample type by a record container. Upstream revision selection and target mapping execute verbatim."
    }
    print(json.dumps(output,indent=2))
    (OUTPUT/"inspect_cmimc.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")

if __name__ == "__main__":
    verify()
