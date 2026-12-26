"""Independently recompute the post-hoc subject exclusions from saved native grades."""
import json
from collections import Counter
import csv
import sys
from pathlib import Path


def rows(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def main(study, choices, report):
    refs = {r['uid']:r for r in rows(study/'redux_alignment.csv')}
    letters = {r['uid']:r['helm'] for r in rows(choices)}
    masks = {(r['uid'],r['harness']):r for r in rows(study/'native_acceptance_masks.csv')}
    assert len(masks)==17100 and len(letters)==len(refs)==5700
    total=Counter()
    by_subject={}
    for uid,item in refs.items():
        if int(item['normalized_input_mismatch']) or int(item['rewritten_options']):
            continue
        light = masks[uid,'lighteval']
        scope = masks[uid,'evalscope']
        col = 'grade_'+letters[uid]
        d = int(scope[col])-int(light[col])
        single = item['error_type']=='wrong_groundtruth' and scope['actual_mask']!=light['actual_mask']
        sub=by_subject.setdefault(item['subject'],Counter())
        for counts in (total,sub):
            counts.update(n=1,single=int(single),gain=int(d>0 and single),
                          loss=int(d<0 and single),net_all=d)
    assert total['single']==100 and total['gain']==67 and total['loss']==19
    data=json.loads(report.read_bytes())['single_only_effect_leaving_one_subject_out']
    assert len(data)==len(by_subject)==57
    for name,c in by_subject.items():
        n=total['n']-c['n']
        gain,loss=total['gain']-c['gain'],total['loss']-c['loss']
        assert (n,gain-loss)==(data[name]['n'],data[name]['net_single'])
        assert abs(100*(gain-loss)/n-data[name]['pp'])<1e-12
    print('Verified 57 omissions from native decision columns.',dict(total))
    print('Virology alone',dict(by_subject['virology']))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
