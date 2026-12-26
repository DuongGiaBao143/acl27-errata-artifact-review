"""Checks for the single-checkpoint Redux comparison."""
import csv
from pathlib import Path
import shutil
import sys

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'reproduce'))
from verify_qwen14 import verify_qwen14


def test_both_paths():
    out = verify_qwen14()
    left, right = (out['paired'][key] for key in ('light','scope'))
    assert left['revised']-left['original'] == 60
    assert right['revised']-right['original'] == 58
    assert right['single_replacement']['gains'] == 64
    assert right['multiple']['gains'] == 12
    assert out['net_correct'] == -166 + 58 == 60 - 168
    assert out['filter_pp'] + out['retained_input_pp'] == pytest.approx(100*(4324/5330-4564/5700))


@pytest.mark.parametrize('case',['duplicate','wrong_set','impossible','swapped'])
def test_detects_edits(tmp_path,case):
    src = ROOT/'study'
    shutil.copyfile(src/'redux_alignment.csv',tmp_path/'redux_alignment.csv')
    with (src/'qwen14_grades.csv').open() as f:
        rows=list(csv.DictReader(f))
    kept=[r for r in rows if r['lm_original'] and r['light_revised']]
    if case=='duplicate':
        rows[1]['uid']=rows[0]['uid']
    elif case=='wrong_set':
        next(r for r in rows if not r['lm_original'])['lm_original']='0'
    elif case=='impossible':
        kept[0]['light_revised']=str(1-int(kept[0]['light_original']))
    else:
        rows[0],rows[1]=rows[1],rows[0]
    with (tmp_path/'qwen14_grades.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(ValueError):
        verify_qwen14(tmp_path)
