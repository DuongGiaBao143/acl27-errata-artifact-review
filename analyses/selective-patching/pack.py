"""Make self-contained, per-reader packets. No keys in first pass, no network."""
from build import *
from collections import defaultdict
import math
sys.path.insert(0,str(ROOT/'analyses/human-validation'))
from compare import design

ADMIN=PRIVATE/'admin'
FOLDERS={'T1':'01-SEND-FIRST','T2':'02-HOLD-UNTIL-LOCKED','K':'03-OPTIONAL-KEYS'}
ISSUES={'bad_question_clarity':('unclear question','câu hỏi không rõ'),
        'wrong_groundtruth':('incorrect answer key','đáp án gốc bị nghi sai'),
        'multiple_correct_answers':('multiple valid answers','nhiều đáp án đúng'),
        'no_correct_answer':('no valid answer','không có đáp án đúng'),
        'bad_options_clarity':('ambiguous options','lựa chọn mơ hồ'),
        'expert':('expert exclusion, no specific rationale supplied','loại theo chuyên gia, thiếu giải thích cụ thể'),
        'platinum_rejected':('excluded in source review, precise rationale unavailable','bị loại ở nguồn, thiếu giải thích cụ thể')}


def proposal(s,target):
    a,b=ISSUES[s['issue']]
    drop=s['new']=='DROP'
    new='drop the item' if drop else 'change the key to '+s['new']
    vn='bỏ câu' if drop else 'đổi đáp án thành '+s['new']
    return dict(proposal=f"Source flag — {a}. Source key {s['old']}, proposed change — {new}.\nTranslation key {target}. Candidate action — {new}.",
                vn=f"Nguồn ghi nhận {b}. Đáp án nguồn {s['old']}, đề xuất {vn}.\nĐáp án hiện có ở bản dịch {target}. Thao tác cần xét — {vn}.")


def subject_group(sub):
    if 'chemistry' in sub:return 'Chemistry'
    if sub in ['anatomy','college_medicine','human_sexuality','professional_psychology'] or 'biology' in sub:return 'Life-sciences'
    if sub in ['machine_learning','computer_security']:return 'Computing'
    if any(x in sub for x in ['statistics','physics','mathematics']):return 'Math-physics'
    return 'Humanities-social'


def make():
    src,t,sample=run()
    prior=design('ERRATA-20261213-01')
    old5={r['uid'] for g,_,_,r in prior.values() if g.startswith('W5')}
    old2={(r['config'],r['correction_id']):r for g,_,_,r in prior.values() if g.startswith('W2')}
    pairs={(p['config'],p['uid']):p for p in rows(ADMIN/'paired.csv')}
    counts=Counter()
    for k,r in old2.items():
        p=pairs[k]
        if r['verdict']=='skipped':
            assert p['pattern']=='id_only' and int(p['id_candidate'])==int(float(r['reference_row']))
            counts['direct_only_sample']+=1
        else:
            assert p['id']==p['v1'] and p['id'] and p['pattern'] in ('agree','choices')
            counts['same_edit_sample']+=1
    assert counts=={'direct_only_sample':27,'same_edit_sample':83}
    assert all(p['id']==p['v1'] for p in pairs.values() if p['v1'])
    write(OUT/'paired_check.csv',[dict(both_same_edit=2151,direct_only=235,v1_only=0,neither=1,**counts)])
    groups=defaultdict(list)
    for p in sample:
        cfg,u=p['config'],p['uid']
        assert not p['v1'] or p['v1']==p['id']
        j=p['id_candidate']
        assert not p['id'] or p['id'][0]==j
        groups[LANG[cfg]].append(dict(cfg=cfg,uid=u,unit=cfg+'|'+u,old_wave=(cfg,u) in old2,
                                     row=j,target_key=t[cfg][j][3],pattern=p['pattern'],N=p['N'],n=p['n']))
    for u,s in src.items():
        if s['action']=='relabel' and u not in old5:
            groups[subject_group(s['subject'])].append(dict(cfg='en',uid=u,unit='en|'+u,old_wave=False,
                 row='',target_key='',pattern='keys',N=40,n=40))
    assert sum(len(g) for g in groups.values())==250
    template=(HERE/'form.html').read_text(encoding='utf8')
    roster,keys=[],[]
    for group,items in sorted(groups.items()):
        # Keep both Hindi versions of a source with different teams if repeated.
        first=items[0]['cfg']
        splits=math.ceil(len(items)/30)
        ranked=sorted(items,key=lambda r:token('split',r['unit']))
        chunks=[ranked[i::splits] for i in range(splits)]
        if group=='Hindi':
            chunks=[[r for r in ranked if r['cfg']==c] for c in ('hi','HI-IN')]
        for i,chunk in enumerate(chunks,1):
            for reader in 'AB':
                slot=f'{group}-{i:02d}-{reader}'
                for phase in (['K'] if first=='en' else ['T1','T2']):
                    code=f'{phase}-{slot}'
                    file=PRIVATE/FOLDERS[phase]/(code+'.html')
                    file.parent.mkdir(parents=True,exist_ok=True)
                    packet=dict(phase=phase,code=code,language=group,lang=first.split('-')[0],items=[])
                    for r in sorted(chunk,key=lambda r:token('order',code,r['unit'])):
                        s=src[r['uid']]
                        blind='Q'+token('blind',code,r['unit'])[:9].upper()
                        it=dict(id=blind,en=[s['q'],s['opts']])
                        if phase=='K':
                            it['subject']=s['subject'].replace('_',' ')
                        else:
                            _,q,opts,old=t[r['cfg']][r['row']]
                            it['target']=[q,opts]
                            if phase=='T2':it.update(proposal(s,old))
                        packet['items'].append(it)
                        keys.append(dict(**r,phase=phase,slot=slot,reader=reader,code=code,blind=blind,
                                         source_key=s['old'],proposed=s['new'],subject=s['subject']))
                    packet['version']=digest(json.dumps(packet,sort_keys=True)+digest(template))[:16]
                    payload=json.dumps(packet,ensure_ascii=False).replace('<',r'\u003c').replace('&',r'\u0026')
                    file.write_text(template.replace('__PACKET__',payload),encoding='utf8',newline='\n')
                    roster.append(dict(code=code,slot=slot,phase=phase,group=group,items=len(chunk),
                                       overlap=sum(r['old_wave'] for r in chunk),version=packet['version'],
                                       sha256=digest(file.read_bytes()),file=file.relative_to(PRIVATE).as_posix()))
    assert len(set(r['blind'] for r in keys))==len(keys)==920
    write(ADMIN/'key.csv',keys)
    write(ADMIN/'manifest.csv',roster)
    for name in ('inbox','locked','reports'):
        (ADMIN/name).mkdir(exist_ok=True)
    for name,fields in [('assignments',['reviewer_code','consent_date','prior_exposure_checked','assigned_date']),
                        ('provenance-old',['original_exists','keys_seen','peer_seen','AI_seen','when','evidence','limitations'])]:
        f=ADMIN/(name+'.csv')
        if not f.exists():
            units=sorted({r['slot'] for r in roster}) if name=='assignments' else ['old-W2','old-W5']
            write(f,[dict(slot=u,**dict.fromkeys(fields,'' if name=='assignments' else 'unknown')) for u in units])
    info={'seed':SEED,'protocol':digest((HERE/'protocol.md').read_bytes()),'manifest':digest((ADMIN/'manifest.csv').read_bytes()),
          'key':digest((ADMIN/'key.csv').read_bytes()),'ledger':digest((ADMIN/'paired.csv').read_bytes()),
          'inputs':{str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in [HELD/'heldout_ledger.csv',HELD/'heldout_reference.csv',ROOT/'release/study/baseline_summary.csv',HELD/'heldout_run.json']}}
    (ADMIN/'freeze.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print('Packets',len(roster),'by group',[(r['slot'],r['items'],r['overlap']) for r in roster if r['phase']!='T2' and r['slot'].endswith('A')])


if __name__=='__main__':
    if any((ADMIN/'locked').glob('*')) or any((ADMIN/'inbox').glob('*')):
        raise SystemExit('Returns exist. Do not replace frozen packets.')
    make()
