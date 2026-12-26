"""Compare native traces, keeping acceptance masks and actual grades separate."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys
from fields import read, alignment, intervene, TASKS, ARMS, ABC, GROUPS, signature


def grade(mask, c):
    assert c in list(ABC)+['-']
    return 0 if c=='-' else int(mask[ABC.index(c)])


def change(counts, old, new):
    counts.update(n=1,before=old,after=new,gain=int(new>old),loss=int(new<old))


def compare(task, ref, base, row, arm):
    edit, predicted = intervene(ref,arm)
    assert row['answer']==edit.get('answer',base['answer'])
    assert row['correction']==(signature(edit['correct_answer']) if 'correct_answer' in edit else base['correction'])
    assert all(row[k]==base[k] for k in ('question','options','rendered','error'))
    return dict(changed=int(base['mask']!=row['mask']),
                prompt_changed=int(base['prompt']!=row['prompt']),
                unexpected=int(row['mask']!=predicted[TASKS.index(task)]),
                decisions=sum(a!=b for a,b in zip(base['mask'],row['mask'])))


def check_public(ref, base, row, arm, public):
    for model,observed in row['public'].items():
        source = base['public'][model]
        assert source['logged']==source['observed'], (ref['uid'],model,source)
        assert source['extracted']==observed['extracted']
        assert source['logged']==observed['logged']
        group = ref['policy_group']
        stream = public.setdefault(model,{})
        for key in ('all',group):
            count = stream.setdefault(key,Counter())
            change(count,source['logged'],observed['observed'])
            count['extraction_mismatch_vs_log']+=int(source['saved']!=source['extracted'])
        if arm=='null' and group=='single_replacement':
            expected = int(source['saved']==ABC[int(ref['published_index'])])
            stream['single_replacement']['original_mismatch']+=int(observed['observed']!=expected)
            stream.setdefault('replacement_ids',[]).append(ref['uid'])


def main(out):
    refs = {r['uid']:r for r in alignment().values()}
    with (out/'helm_fixed.csv').open() as f:
        choices = {r.pop('uid'):r for r in csv.DictReader(f)}
    assert choices.keys()==refs.keys()
    report = {}
    compact = []
    for task in TASKS:
        orig = read(out/f'{task}-source.json')
        assert orig.keys()==refs.keys()
        report[task]={}
        for arm in ARMS:
            rows = read(out/f'{task}-{arm}.json')
            assert list(rows)==list(orig)
            summary = {g:Counter() for g in (*GROUPS,'controls')}
            public, fixed = {}, {}
            for uid,ref in refs.items():
                base, row = orig[uid],rows[uid]
                g = ref['policy_group']
                block = g if g in GROUPS else 'controls'
                delta = compare(task,ref,base,row,arm)
                summary[block].update(n=1,**delta)
                if g in GROUPS or any(delta.values()):
                    compact.append(dict(task=task,arm=arm,uid=uid,group=g,source=base['mask'],
                                        observed=row['mask'],**delta))
                if task=='evalscope' and int(ref['redux_idx'])<6:
                    check_public(ref,base,row,arm,public)
                if g=='rewrite':
                    continue
                for stream,letter in choices[uid].items():
                    stream_counts = fixed.setdefault(stream,{})
                    before, after = grade(base['mask'],letter),grade(row['mask'],letter)
                    for subset in ('paired',block)+(() if int(ref['normalized_input_mismatch']) else ('aligned',)):
                        change(stream_counts.setdefault(subset,Counter()),before,after)
            report[task][arm]=dict(groups=summary,public=public,fixed=fixed)
            print(task,arm,json.dumps(summary))
            if task=='evalscope':
                for model,data in public.items():
                    assert data['all']['n']==342 and data['single_replacement']['n']==5
                    assert data['all']['before']==298
                    if arm=='null':
                        print('public',model,json.dumps(data))
                        print('public single-only',model,data['all']['before']+
                              data['single_replacement']['gain']-data['single_replacement']['loss'])
            if arm=='null':
                print(task,'fixed HELM restored',json.dumps(fixed))
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    with (out/'interventions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(compact[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(compact)
    errors = sum(c['prompt_changed']+c['unexpected'] for v in report.values()
                 for a in v.values() for c in a['groups'].values())
    for task in TASKS:
        for arm in ARMS:
            groups=report[task][arm]['groups']
            assert [g['n'] for g in groups.values()]==[100,30,5570]
            assert not groups['controls']['changed']
            if arm in ('source','roundtrip'):
                assert not any(g['changed'] for g in groups.values())
    # One item passes only if all eight active field/missingness and sham comparisons agree.
    failed = {r['uid'] for r in compact if r['group']=='single_replacement'
              and (r['prompt_changed'] or r['unexpected'])}
    public_null=report['evalscope']['null']['public']
    mismatches=sum(v['single_replacement']['original_mismatch'] for v in public_null.values())
    metrics=dict(confirmed_single=100-len(failed),unexpected=errors,public_mismatch=mismatches)
    print('::orx:: '+json.dumps(dict(phase='compare',step=1,of=1,m=metrics)))
    print('Results',json.dumps(metrics),'output',out)


if __name__=='__main__':
    assert __debug__
    main(Path(sys.argv[1]))
