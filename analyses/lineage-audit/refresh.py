"""Regenerate the lineage rows and cross-references from audited aggregate counts."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from statistics import mean

FL = 'false_link_rate_on_deleted'
KEY = 'ans_map_acc'
cols = ('P', 'R', 'F1', FL, KEY)
fmt = lambda x: '--' if x is None else f'{100*x:.1f}'

def select(section, method, **filters):
    source = data['baselines'].get(method, data)
    rows = [r for r in source[section] if r.get('method', method) == method
            and all(r[k] == v for k,v in filters.items())]
    assert rows, (section, method, filters)
    return rows

def avg(rows, k):
    if k=='P':
        return sum(r['n_tp'] for r in rows)/max(1,sum(r['n_pred'] for r in rows))
    return mean(r[k] for r in rows if r[k] is not None)

def metrics(rows, count, fields=cols):
    assert len(rows)==count
    n = sum(r['n_pred'] for r in rows)
    return [fmt(None if k in ('P',KEY) and n<30 else avg(rows,k)) for k in fields]

def point(method, cfg):
    rows = select('curve',method, config=cfg)
    assert [round(r['tau']*100) for r in rows]==list(range(45,91,5))
    tau = .75 if method in ('embed-nn',*data['baselines']) else .65
    frozen, = [r for r in rows if r['tau']==tau]
    cap = max((r for r in rows if r[FL]<=.05),key=lambda r:(r['R'],r['P']),default=None)
    return frozen, max(r['F1'] for r in rows), cap

def sweep(method,cfg):
    frozen,best,cap=point(method,cfg)
    return [fmt(frozen['F1']),fmt(best),f"{cap['tau']:.2f}" if cap else '--',fmt(cap['R'] if cap else None)]

def build():
    nn=['mexma-nn','harrier-oss-v1-06b-nn']
    for name in nn:
        assert not data['baselines'][name]['mismatches']
    assert len(data['overlap'])==6 and all(r['same'] for r in data['overlap'])
    full,emb='full','embed-nn'
    cfgs=['sw','de','zh']
    main=[(k,metrics(select('main',k),12)) for k in ['exact','minhash',emb,*nn,full]]
    abl=[('sw',metrics(select('main',full,config='sw',seed=0),1))]
    for k in ['-optalign','-anchor','-block','-1to1']:
        abl.append((k,metrics(select('ablation',k),1)))
    prox=[('prox-'+k,metrics(select('prox',k),1)) for k in [emb,*nn,full]]
    grid=[(c+'-'+k,sweep(k,c)) for c in cfgs for k in ['-1to1','-anchor',emb,*nn,full]]
    dele=[(reg+'-'+k,metrics(select('deletion',k,regime=reg),9,cols[:4]))
          for reg in ['random20','random50','random90','subject20'] for k in [emb,*nn,full]]
    table(27,'tab_lineage',main+abl+prox,cols)
    table(28,'tab_lineage_extra',grid+dele,('frozen','best','tau5','R5'))
    a,p,t,u=map(dict,(abl,prox,main,dele))
    macros={}
    for key,name in zip(a,['Ref','NoOpt','NoAnchor','NoBlock','NoOne']):
        for j,suffix in [(2,'F'),(3,'FL')]:
            macros['Abl'+name+suffix]=a[key][j]
    for key,name in [(full,'Full'),(emb,'NN')]:
        macros['Lin'+name+'F']=t[key][2]
        macros['Lin'+name+'FL']=t[key][3]
    macros['LinFullMiss']=f"{100*(1-avg(select('main',full),'R')):.0f}"
    cfg_f=[avg(select('main',full,config=c),'F1') for c in ['sw','ar','zh','JA-JP']]
    macros.update(LinFullFmin=fmt(min(cfg_f)),LinFullFmax=fmt(max(cfg_f)))
    macros.update(zip(['ProXFullP','ProXFullR','ProXFullF','ProXFullFL'],p['prox-full']))
    macros['ProXNNF']=p['prox-'+emb][2]
    for key,name in [(full,'Full'),('-anchor','NoAnchor'),('-1to1','NoOne'),(emb,'NN')]:
        macros['Sw'+name+'R']=fmt(mean(point(key,c)[2]['R'] for c in cfgs))
    fl=[point(full,c)[0][FL] for c in cfgs]
    macros.update(FLFrozenMin=fmt(min(fl)),FLFrozenMax=fmt(max(fl)))
    for reg,name in [('random50','Fifty'),('random90','Ninety'),('subject20','Subj')]:
        for j,suffix in [(0,'P'),(3,'FL')]:
            macros['Del'+name+suffix]=u[reg+'-full'][j]
    macros['SwMmluxF']=fmt(avg(select('deletion',full,config='de',regime='random20'),'F1'))
    update('numbers',macros)
    de=point(nn[1],'de')[2]
    assert point(nn[0],'de')[2] is None
    more=dict(LineageTrials=str(len(select('main',full))),CascadeKeyMap=t[full][4],EmbedKeyMap=t[emb][4],
              HarrierDeRecall=fmt(de['R']),HarrierDeFalse=fmt(de[FL]),HarrierDeTau=str(de['tau']),
              HarrierTau=str(select('main',nn[1])[0]['tau']))
    for key,name in zip(nn,['Mexma','Harrier']):
        more.update({name+s:t[key][j] for j,s in [(1,'Recall'),(2,'F'),(3,'False')]})
        more[name+'ProxF']=p['prox-'+key][2]
    update('lineage_numbers',more)

def update(stem, values):
    path=sections/(stem+'.tex')
    text=path.read_text(encoding='utf8')
    for name,value in values.items():
        pattern=r'(\\newcommand\{\\'+name+r'\}\{)([^{}]+)\}'
        match,=re.finditer(pattern,text)
        audit.append(['macro',stem,name,match[2],value])
        text=text[:match.start(2)]+value+text[match.end(2):]
    edits[path]=text

def table(number,stem,rows,fields):
    path=sections/(stem+'.tex')
    lines=path.read_text(encoding='utf8').splitlines(keepends=True)
    todo=iter(rows)
    for i,line in enumerate(lines):
        inc=re.search(r'\{sections/((?:mexma|harrier)_[a-z0-9]+)\.tex\}',line)
        target=sections/(inc[1]+'.tex') if inc else path
        row=target.read_text(encoding='utf8') if inc else line
        if not re.search(r' & (?:--|\d+\.\d+) & ',row): continue
        tag,expected=next(todo)
        old=row.split(' & ')[1:]
        old[-1]=old[-1].split('\\')[0].strip()
        assert len(old)==len(expected)
        names=cols[:4] if number==28 and tag.startswith(('random','subject')) else fields
        for k,before,after in zip(names,old,expected):
            audit.append([number,tag,k,before,after])
        replacement=row.split(' & ')[0]+' & '+' & '.join(expected)+r' \\'+('\n' if row.endswith('\n') else '')
        if inc: edits[target]=replacement
        else: lines[i]=replacement
    assert not list(todo)
    edits[path]=''.join(lines)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('counts',type=Path)
    parser.add_argument('--sections',type=Path,default=Path('manuscript/sections'))
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    sections=args.sections
    raw=args.counts.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='afe7df62659674aa8f66aecbf6f8f6789253356a0a34a80e38820ca42e101c3b'
    data=json.loads(raw)
    audit,edits=[],{}
    build()
    if args.csv:
        with args.csv.open('w',newline='',encoding='utf8') as f:
            csv.writer(f).writerows([['table','row','field','before','verified'],*audit])
    changes=[r for r in audit if r[3]!=r[4]]
    for r in changes: print(*r)
    print(len(audit),'cells and macros checked,',len(changes),'changes')
    if args.apply:
        for path,text in edits.items():
            if path.read_text(encoding='utf8')!=text:
                path.write_text(text,encoding='utf8',newline='\n')
    elif changes:
        raise SystemExit(1)
