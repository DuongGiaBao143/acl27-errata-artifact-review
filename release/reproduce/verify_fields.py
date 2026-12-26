"""Verify the released per-item A-D field interventions, without any model text."""
import csv
import json
from pathlib import Path


def verify_fields(study):
    root = Path(study)
    def read(name):
        with (root/name).open(encoding='utf8') as f:
            return list(csv.DictReader(f))
    def require(ok, location):
        if not ok:
            raise ValueError('Field intervention mismatch at '+str(location))
    ref = {r['uid']:r for r in read('redux_alignment.csv')
           if r['policy_group'] in ('single_replacement','multiple')}
    require(len(ref)==130,'items')
    summary = json.loads((root/'field_summary.json').read_bytes())
    archive = json.loads((root/'field_archives.json').read_bytes())
    trace = read('field_interventions.csv')
    rows = {(r['task'],r['arm'],r['uid']):r for r in trace}
    require(len(rows)==len(trace)==1300,'unique rows')
    for task in ('lighteval','evalscope'):
        for arm in ('source','roundtrip','answer','correct_answer','null'):
            groups = summary[task][arm]['groups']
            require(groups['controls']==dict(n=5570,changed=0,prompt_changed=0,
                                           unexpected=0,decisions=0),'untouched')
            for group,n in [('single_replacement',100),('multiple',30)]:
                all_changes = decisions = count = 0
                for uid,r in ref.items():
                    if r['policy_group']!=group:
                        continue
                    rec = rows[task,arm,uid]
                    old, new = rec['source'],rec['observed']
                    count+=1
                    expected_change = (arm=='answer' if task=='lighteval' else arm in ('correct_answer','null'))
                    require(rec['group']==group and old==r[task+'_mask'] and len(new)==4
                            and set(new)<=set('01') and '1' in new,uid)
                    require((old!=new)==expected_change and int(rec['changed'])==expected_change
                            and rec['prompt_changed']==rec['unexpected']=='0',uid)
                    if arm=='null':
                        require(new==r['lighteval_mask'],uid)
                    if expected_change and arm!='null':
                        if group=='single_replacement':
                            require(new.count('1')==1 and new not in
                                    (r['lighteval_mask'],r['evalscope_mask']),uid)
                            other=rows['evalscope','correct_answer',uid]['observed']
                            require(rows['lighteval','answer',uid]['observed']!=other,uid)
                        elif task=='evalscope':
                            require(new.count('1')==2 and new[int(r['published_index'])]=='1',uid)
                        else:
                            require(new.count('1')==1 and new[(int(r['published_index'])+1)%4]=='1',uid)
                    flips=sum(a!=b for a,b in zip(old,new))
                    require(flips==int(rec['decisions']),uid)
                    all_changes+=int(old!=new)
                    decisions+=flips
                require(n==count and groups[group]==dict(n=n,changed=all_changes,
                        prompt_changed=0,unexpected=0,decisions=decisions),(task,arm,group))
    null=summary['evalscope']['null']
    bonsai=null['public']['bonsai']
    require(bonsai['all']==dict(n=342,before=298,after=293,gain=0,loss=5,extraction_mismatch_vs_log=1)
            and sorted(bonsai['replacement_ids'])==archive['bonsai']['changed']
            and bonsai['single_replacement']['original_mismatch']==0,'Bonsai')
    for key,n,before,after,gain,loss in [('paired',5679,4829,4776,19,72),
            ('aligned',5669,4820,4767,19,72),('single_replacement',100,67,19,19,67),
            ('multiple',30,28,23,0,5)]:
        require(null['fixed']['helm'][key]==dict(n=n,before=before,after=after,gain=gain,loss=loss),key)
    omit=archive['single_only_effect_leaving_one_subject_out']
    require(len(omit)==57 and min(omit,key=lambda k:omit[k]['pp'])=='virology'
            and omit['virology']['net_single']==23 and omit['virology']['n']==5572
            and all(r['pp']==100*r['net_single']/r['n'] for r in omit.values()),'omissions')
    return dict(rows=len(rows),single=100,multiple=30,controls=5570)
