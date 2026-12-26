import json
import hashlib
import sys
import numpy as np
import pytest
from verify import audit
import v5


def mc(q="Choose the city", gold=0, opts=("A", "B", "C"), **extra):
    return dict(question=q, choices=list(opts), gold=gold, **extra)


def edit(a, b, name="p"):
    return {"id":name, "before":a, "after":b}


def run(rows, patches, **kw):
    return v5.apply(rows, patches, approved=True, **kw)


def test_permutation_and_idempotence():
    rows = [mc(opts=("C","A","B"), gold=1, source_id=4, extra={"meta":[1,2]})]
    patch = [edit(mc(), mc(gold=1))]
    out, report = run(rows, patch)
    assert out == [dict(rows[0], gold=2)] and report[0]["action"] == "AUTO"
    assert rows[0]["gold"] == 1
    assert run(out, patch)[0] == out


def test_unknown_and_duplicate():
    patch = [edit(mc(), mc(gold=1))]
    for r in (mc(gold=2), mc(opts=("A","B","B")), mc(opts=("A","B","D"))):
        out, status = run([r], patch)
        assert out == [r] and status[0]["action"] == "REVIEW"


def test_disambiguation():
    rows = [mc(context="X"), mc(context="Y")]
    a = rows[1]
    out, report = run(rows,[edit(a,dict(a,gold=1))])
    assert out == [rows[0], dict(a,gold=1)]
    assert report[0]["row"] == 1
    assert run(rows,[edit(mc(),mc(gold=1))])[0] == rows
    d = mc(opts=("D","E","F"))
    assert run([mc(),d],[edit(mc(),mc(gold=2))])[0] == [mc(gold=2),d]


def test_replacement_preserves_local_positions():
    row = mc(opts=("C","A","B"),gold=1)
    out, _ = run([row],[edit(mc(),mc(opts=("X","B","C")))])
    assert out == [mc(opts=("C","X","B"),gold=1)]
    out, d = run([row],[edit(mc(),mc(opts=("B","B","C")))])
    assert out == [row] and d[0]["action"] == "REVIEW"


def test_qa_encoding_and_partial():
    a = dict(question="It’s a question", answer="old")
    b = dict(a, answer="new")
    row = dict(a, question="It‚Äôs a question")
    assert run([row], [edit(a,b)])[0] == [dict(row,answer="new")]
    b["question"] += "?"
    for row in (a, dict(a,question=b["question"]), dict(a,answer=b["answer"])):
        assert run([row],[edit(a,b)])[0] == [b]
    assert run([a], [edit(a,dict(question="Unrelated",answer="Y"))])[0] == [a]


def test_collision_and_approval():
    p = edit(mc(),mc(gold=1))
    assert v5.apply([mc()], [p])[0] == [mc()]
    assert run([mc()],[p,edit(mc(),mc(gold=2),"q")])[0] == [mc()]
    with pytest.raises(ValueError):
        run([mc()],[p,p])


def test_embedding_alone_is_insufficient():
    src = mc("Which is the largest city in 2020?")
    for q in ["Which is not the largest city in 2020?", "Which is the largest city in 2021?", "Completely different"]:
        r = mc(q)
        vecs = {key:np.array([1.,0.]) for key in [src["question"],q]}
        assert run([r],[edit(src,dict(src,gold=1))],vectors=vecs)[0] == [r]
    q = "Which is the largest city in 2020 please?"
    vecs = {key:np.array([1.,0.]) for key in [src["question"],q]}
    assert run([mc(q)],[edit(src,dict(src,gold=1))],vectors=vecs)[0] == [mc(q,gold=1)]


def test_metadata_and_foreign_write_rejected():
    rows = [mc(),mc("Other")]
    p = [edit(mc(),mc(gold=1))]
    out, d = run(rows,p)
    for corrupt in ([dict(out[0], leak=1),rows[1]], [out[0],mc("Other",1)], [mc(gold=2),rows[1]]):
        with pytest.raises(ValueError):
            audit(rows,corrupt,p,d)


def test_invalid_format():
    with pytest.raises(ValueError):
        v5.load(b'{"answer":1,"answer":2}')
    with pytest.raises(ValueError):
        run([mc(gold=-1)], [])
    with pytest.raises(ValueError):
        run([mc()],[edit(mc(),mc(opts=("X","Y","C")))])


def test_cli(tmp_path, monkeypatch):
    copy, ledger, report, result = [tmp_path / s for s in ("copy", "records", "report", "output")]
    copy.write_text(json.dumps(mc()))
    ledger.write_text(json.dumps(edit(mc(),mc(gold=2))))
    args = ["v5","--no-encoder","--file",str(copy),"--records",str(ledger),"--fix",str(result),"--report",str(report)]
    for bad in ([],["--approved-sha256","0"*64]):
        monkeypatch.setattr(sys,"argv",args+bad)
        with pytest.raises(SystemExit):
            v5.main()
        assert not result.exists()
    monkeypatch.setattr(sys,"argv",args+["--approved-sha256",hashlib.sha256(ledger.read_bytes()).hexdigest()])
    v5.main()
    assert json.loads(result.read_text()) == mc(gold=2)
    with pytest.raises(SystemExit):
        v5.main()
