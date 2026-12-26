"""Offline intake. No third-party modules. Keep the entire working directory private."""
import csv, hashlib, json, math, statistics, sys
from collections import defaultdict, Counter
from pathlib import Path
from datetime import datetime, timezone

HOME=Path(__file__).resolve().parents[2]/'deliverables/P0-private/admin'
ABC=set('ABCD')


def require(ok,msg):
    if not ok:raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def write(path,rs):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rs[0]))
        w.writeheader()
        w.writerows(rs)


def unique(items):
    result=dict(items)
    require(len(result)==len(items),'Duplicate JSON field')
    return result


def validate(blob,manifest,lookup):
    d=json.loads(blob.decode('utf-8-sig'),object_pairs_hook=unique)
    code=d['code']
    require(code in manifest,'Unknown packet')
    m=manifest[code]
    require(d['kind']=='FINAL' and d['consent'] is True and d['version']==m['version'],'Wrong version, missing consent or draft')
    require(datetime.fromisoformat(d['time'].replace('Z','+00:00')).tzinfo is not None,'Missing timestamp')
    require(set(d['answers'])==set(lookup[code]),'Missing or extra item')
    for bid,a in d['answers'].items():
        require(isinstance(a['reason'],str) and 0<len(a['reason'].strip())<=2000,'Rationale '+bid)
        if m['phase']=='T1':
            require(a['same'] in ('SAME','CHANGED','DIFFERENT','UNSURE'),'Invalid equivalence '+bid)
            if a['same']=='SAME':
                letters=[a[x] for x in ABC]
                require(set(letters)<=ABC|{'MULTIPLE','NONE','UNSURE'} and len(set(letters)&ABC)==sum(x in ABC for x in letters),'Invalid option map '+bid)
        elif m['phase']=='T2':
            allowed={'APPLY':{'OK'},'UNSURE':{'UNSURE'},'REJECT':{'TARGET','MEANING','KEY','DROP','FIELDS','OTHER'}}
            require(a['issue'] in allowed[a['apply']],'Invalid second pass '+bid)
        else:
            require(a['answer'] in ABC|{'MULTIPLE','NONE','UNSURE'},'Invalid key '+bid)
    return d


def pair_status(k,a,b,c,d):
    same=a['same']==b['same'] and all(a.get(x)==b.get(x) for x in ABC)
    second=(c['apply'],c['issue'])==(d['apply'],d['issue'])
    if a['same']==b['same'] and a['same'] in ('CHANGED','DIFFERENT'):
        status='adverse'
    elif second and c['apply']=='REJECT':
        status='adverse'
    elif not same or a['same']!='SAME':
        status='open'
    else:
        required={k['source_key']:k['target_key']}
        if k['proposed']!='DROP':required[k['proposed']]=k['proposed']
        if any(a[x] in ABC and a[x]!=y for x,y in required.items()):
            status='adverse'
        elif all(a[x] in ABC for x in ABC) and second and c['apply']=='APPLY':
            status='support'
        else:status='open'
    return status,same,second


def lower(N,n,x):
    """Smallest population count whose hypergeometric upper tail exceeds 0.05."""
    if not x:return 0.0
    lo,hi=x,N-n+x
    denominator=math.comb(N,n)
    while lo<hi:
        k=(lo+hi)//2
        tail=sum(math.comb(k,i)*math.comb(N-k,n-i) for i in range(x,min(n,k)+1))
        if 20*tail>denominator:hi=k
        else:lo=k+1
    return lo/N


def score(items,out):
    groups=defaultdict(list)
    for k in items:groups[k['pattern']].append(k)
    require(len(items)==210 and set(groups)=={'agree','choices','id_only','neither'},'Wrong W2 frame')
    for group in groups.values():require(len(group)==int(group[0]['n']),'Bad sample size')
    methods={'ID':{'agree','choices','id_only'},'V1':{'agree','choices'},'Selective':{'agree'}}
    a=groups['agree']
    n_auto=sum(k['result']=='support' for k in a)
    stats={'sample_n':len(items),'T1_agree':sum(i['T1_agree'] for i in items),
           'T2_agree':sum(i['T2_agree'] for i in items),'auto_support_n':n_auto,
           'auto_lower95':lower(int(a[0]['N']),len(a),n_auto)}
    (out/'agreement.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    results=[]
    for m,plus in methods.items():
        for minus in [None]+(['ID'] if m=='V1' else ['ID','V1'] if m=='Selective' else []):
            active=methods.get(minus,set())
            edits=sum(int(g[0]['N']) for h,g in groups.items() if h in plus)
            for name,values in [('support',{'support'}),('adverse',{'adverse'}),('open',{'open'}),('support_if_open',{'support','open'})]:
                total=var=0.
                for h,g in groups.items():
                    N,n=int(g[0]['N']),len(g)
                    dx=[((h in plus)-(h in active))*(i['result'] in values) for i in g]
                    total+=N*statistics.mean(dx)
                    if n<N:
                        require(n>=2,'No sampling variance for singleton')
                        var+=N*N*(1-n/N)*statistics.variance(dx)/n
                results.append(dict(method=m if not minus else m+' minus '+minus,outcome=name,
                     per_1000_requests=1000*total/2387,design_se_per_1000=1000*math.sqrt(var)/2387,
                     pct_of_edits='' if minus else 100*total/edits,design_se_pp='' if minus else 100*math.sqrt(var)/edits))
    write(out/'estimates.csv',results)
    subs=[]
    for field in ['pattern','cfg','action']:
        for level in sorted({k[field] for k in items}):
            g=[k for k in items if k[field]==level]
            subs.append(dict(by=field,group=level,n=len(g),**{s:sum(i['result']==s for i in g) for s in ['support','adverse','open']}))
    write(out/'sample_counts_only.csv',subs)


def collect(home=HOME):
    locked=home/'locked'
    inbox=home/'inbox'
    out=home/'reports'
    frozen=json.loads((home/'freeze.json').read_text())
    for file,key in [('key.csv','key'),('manifest.csv','manifest')]:
        require(sha((home/file).read_bytes())==frozen[key],file+' changed')
    manifest={r['code']:r for r in csvrows(home/'manifest.csv')}
    lookup=defaultdict(dict)
    for k in csvrows(home/'key.csv'):lookup[k['code']][k['blind']]=k
    received={}
    for p in sorted(locked.glob('*.json')):
        b=p.read_bytes()
        require(p.stem.endswith('-'+sha(b)),'Locked digest changed')
        d=validate(b,manifest,lookup)
        require(d['code'] not in received,'Duplicate locked form')
        received[d['code']]=d
    # T2 can be accepted only if both T1 forms were locked in an earlier intake.
    def ready(code):
        return not code.startswith('T2-') or all('T1-'+code[3:-1]+r in before for r in 'AB')
    before=set(received)
    errors=0
    pending={}
    for p in sorted(inbox.glob('*.json')):
        try:
            b=p.read_bytes()
            d=validate(b,manifest,lookup)
            code=d['code']
            if code in before:
                require((locked/(code+'-'+sha(b)+'.json')).exists(),'Different return already locked')
                continue
            require(ready(code),'First collect both T1 forms and verify round order before T2')
            pending.setdefault(code,{})[sha(b)]=(b,d)
        except (KeyError,ValueError,TypeError,AttributeError) as e:
            print('CHECK',p.name,str(e)[:120]);errors+=1
    for code,versions in pending.items():
        if len(versions)!=1:
            print('CHECK conflicting returns',code);errors+=1;continue
        h,(b,d)=next(iter(versions.items()))
        with (locked/(code+'-'+h+'.json')).open('xb') as f:f.write(b)
        with (home/'intake.log').open('a',encoding='utf8') as f:
            print(datetime.now(timezone.utc).isoformat(),code,h,file=f)
        received[code]=d
    before=set(received)
    write(out/'status.csv',[dict(code=c,status='locked' if c in received else 'awaiting' if ready(c) else 'hold') for c in manifest])
    print('Locked',len(received),'of',len(manifest),'T2 pairs ready:',[c[3:-2] for c in manifest if c.startswith('T2-') and c.endswith('-A') and ready(c) and c not in received])
    if errors:raise SystemExit('Inspect flagged files. Original submissions unchanged.')
    sets=defaultdict(dict)
    for code,d in received.items():
        for bid,a in d['answers'].items():
            k=lookup[code][bid]
            sets[k['unit']][k['phase']+k['reader']]=(k,a)
    w2,w5,review=[],[],[]
    for u,g in sorted(sets.items()):
        if len(g)==4:
            k=g['T1A'][0]
            status,same,second=pair_status(k,*(g[x][1] for x in ('T1A','T1B','T2A','T2B')))
            w2.append(dict(unit=u,cfg=k['cfg'],action='drop' if k['proposed']=='DROP' else 'relabel',
                           pattern=k['pattern'],N=k['N'],n=k['n'],result=status,T1_agree=same,T2_agree=second))
            if status=='open' or not same or not second:review.append(u)
        elif set(g)=={'KA','KB'}:
            k=g['KA'][0]
            a,b=g['KA'][1]['answer'],g['KB'][1]['answer']
            status='open' if a!=b or a=='UNSURE' else 'support' if a==k['proposed'] else 'oppose'
            w5.append(dict(unit=u,result=status,agree=a==b))
            if status=='open':review.append(u)
    print('Complete W2 pairs',len(w2),'/ 210. Complete W5 pairs',len(w5),'/ 40.')
    if len(w2)==210:
        write(out/'initial_w2.csv',w2)
        score(w2,out)
    if len(w5)==40:write(out/'initial_w5.csv',w5)
    if review:
        for name,fields in [('w2',['T1A','T1B','T2A','T2B']),('w5',['KA','KB'])]:
            rs=[dict(unit=u,**{x:sets[u][x][0]['blind'] for x in fields}) for u in review if fields[0] in sets[u]]
            if rs:write(out/('needs_review_'+name+'.csv'),rs)
        # Keep the initial results immutable. Decisions belong in a separate file.
    return len(received)


if __name__=='__main__':
    collect()
