import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reproduce"))
import public_lighteval as lighteval
import public_redux as public


def test_public_counts():
    record = public.verify_public()
    assert record['helm']['ok_correct'] == 4591
    assert record['evalscope']['bonsai']['changed'] == record['evalscope']['qwen-iq2xxs']['changed']


def test_counts_reject_inconsistent_rollback(tmp_path):
    counts = public.verify_public()
    counts['evalscope']['bonsai']['restored'] += 1
    (tmp_path / 'public_counts.json').write_text(json.dumps(counts))
    (tmp_path / 'redux_alignment.csv').write_bytes((HERE / 'study/redux_alignment.csv').read_bytes())
    with pytest.raises(ValueError, match='bonsai'):
        public.verify_public(tmp_path)


def test_source_pins():
    files = public.pins()['files']
    assert len(files) == 348
    assert {name.split("/")[0] for name in files} == {"evalscope", "helm", "redux"}
    for name, (url, digest) in files.items():
        assert len(digest) == 64 and len(bytes.fromhex(digest)) == 32
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert url.startswith(('https://raw.githubusercontent.com/',
                               'https://storage.googleapis.com/crfm-helm-public/'))


def test_extract():
    assert public.extract("Earlier idea A.\nANSWER: C.") == "C"
    assert public.extract("ANSWER: C,D") == ""
    assert public.extract("unparsed") == ""
    assert public.extract("stopped after J") == "J"


def test_no_missing_or_corrupt_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(public, "pins", lambda: {"files": {"sample": ["unused", "0" * 64]}})
    with pytest.raises(FileNotFoundError):
        public.sources(tmp_path, False)
    (tmp_path / 'sample').write_bytes(b'changed')
    with pytest.raises(ValueError, match='sample'):
        public.sources(tmp_path, False)


def test_version_and_weight_decomposition():
    from check_versions import verify_weights
    result = verify_weights()
    for key, gains in [("original", (64, 63)), ("extension", (87, 83))]:
        row = result["panels"][key]
        assert (row["within_positive"], row["filter_positive"]) == gains
        assert row["within"] + row["weight"] == pytest.approx(row["filter"], abs=2e-8)
        assert row["weight"] < 0
        assert row["target"] < row["target_equal"] < row["target_mixed"]


def test_version_change_in_public_sample_rejected(tmp_path):
    from check_versions import verify_weights
    for name in ("original_subject_counts.csv", "extension_subject_counts.csv", "redux_alignment.csv"):
        (tmp_path / name).write_bytes((HERE / "study" / name).read_bytes())
    path = "version_weights.json"
    data = json.loads((HERE / "study" / path).read_bytes())
    data["versions"]["changes"][0]["index"] = 3
    (tmp_path / path).write_text(json.dumps(data))
    with pytest.raises(ValueError, match="international_law"):
        verify_weights(tmp_path)


def test_lighteval_counts():
    record = lighteval.verify_lighteval()
    run = record['limopro']
    assert (run['original'], run['gains'], run['losses']) == (2510, 54, 25)
    assert (round(run['target_pp'], 2), round(run['filter_pp'], 2)) == (.51, .56)
    files = public.load(HERE / 'reproduce/public_lighteval_sources.json')['files']
    assert len(files) == 115 and all(len(bytes.fromhex(h)) == 32 for _, h in files.values())


@pytest.mark.parametrize('field', ['original', 'gains', 'single_revised', 'choice_A'])
def test_lighteval_rejects_inconsistent_counts(tmp_path, field):
    counts = public.load(HERE / 'study/public_lighteval.json')
    counts['limopro'][field] += 1
    (tmp_path / 'public_lighteval.json').write_text(json.dumps(counts))
    (tmp_path / 'redux_alignment.csv').write_bytes((HERE / 'study/redux_alignment.csv').read_bytes())
    with pytest.raises(ValueError, match='limopro'):
        lighteval.verify_lighteval(tmp_path)


def test_lighteval_prompt_parsing():
    prompt = ('The following are multiple choice questions (with answers) about formal logic.\n\n'
              'Pick.\nA. old\nA. one\nB. two\nC. three\nD. four \nAnswer:')
    question, options = lighteval.parse(prompt, 'formal_logic')
    assert question == 'Pick.\nA. old' and options == ['one', 'two', 'three', 'four ']
    assert lighteval.first_max([-2, -1, -1, -3]) == 1
