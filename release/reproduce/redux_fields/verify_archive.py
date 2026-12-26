"""Verify the two archived sources used by the intervention."""
import csv
import sys
import json
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from public_redux import load, read_table, check, sha, evalscope, helm, LETTERS


def verify(cache, output):
    from fields import HERE, alignment
    rows = list(alignment().values())
    stamps = {k:v for k,v in load(HERE.parent/'public_sources.json')['files'].items() if k.startswith(('evalscope/bonsai/','helm/','redux/'))}
    for name,(_,expected) in stamps.items():
        check(sha((cache/name).read_bytes())==expected,name)
    subjects={}
    for r in rows:
        subjects.setdefault(r['subject'],[]).append(r)
    check(len(subjects)==57 and all([int(r['redux_idx']) for r in group]==list(range(100))
                                   for group in subjects.values()),'order')
    summary=dict(files_verified=len(stamps),bonsai=evalscope(cache/'evalscope/bonsai',subjects),
                 helm=helm(cache,subjects))
    archive=read_table(cache/'redux/all.csv')
    cuts={}
    letters=[]
    for r,h in zip(rows,archive,strict=True):
        c=h['openai_gpt-4o-2024-05-13']
        letters.append((r['uid'],c))
        original=int(c==LETTERS[int(r['published_index'])])
        revised=int(r['evalscope_mask'][LETTERS.index(c)])
        if r['policy_group']=='rewrite':
            continue
        for name,keep in [('all',True),('same_normalized_input',r['normalized_input_mismatch']=='0'),
                          ('single_only',r['policy_group']=='single_replacement'),
                          ('multi_only',r['policy_group']=='multiple'),
                          ('free_text_fallback',r['empty_target_fallback']=='1'),
                          ('same_input_excl_virology',r['normalized_input_mismatch']=='0' and r['subject']!='virology')]:
            if keep:
                cuts.setdefault(name,Counter()).update(n=1,original=original,revised=revised,
                      gain=int(revised>original),loss=int(revised<original),
                      gain_single=int(revised>original and r['policy_group']=='single_replacement'),
                      gain_multi=int(revised>original and r['policy_group']=='multiple'))
    summary['paired']=cuts
    # Secondary sensitivities specified after examining the archived totals.
    jackknife={}
    for removed in subjects:
        kept=[(r,c) for r,(_,c) in zip(rows,letters,strict=True)
              if r['subject']!=removed and r['normalized_input_mismatch']=='0'
              and r['policy_group']!='rewrite']
        net=sum(int(r['evalscope_mask'][LETTERS.index(c)])-int(c==LETTERS[int(r['published_index'])])
                for r,c in kept if r['policy_group']=='single_replacement')
        jackknife[removed]=dict(n=len(kept),net_single=net,pp=100*net/len(kept))
    summary['single_only_effect_leaving_one_subject_out']=jackknife
    check(cuts['all']['n']==5679 and cuts['all']['gain']==summary['helm']['gains'] and
          cuts['all']['loss']==summary['helm']['losses'],'paired grades')
    with (output/'helm_fixed.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['uid','helm'])
        w.writerows(letters)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    import sys
    verify(*map(Path,sys.argv[1:]))
