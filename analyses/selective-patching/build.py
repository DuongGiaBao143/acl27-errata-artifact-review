"""Reconstruct paired edits from pinned files. No network, model or private response data."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, hashlib, json, re, sys, unicodedata
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / 'deliverables/P0-private'
OUT = HERE/'results'
HELD = ROOT/'analyses/patch-precision/results'
SEED = 'ERRATA-P0-20261214-v1'
LANG = {'bn':'Bengali','hi':'Hindi','HI-IN':'Hindi','id':'Indonesian','it':'Italian','pt':'Portuguese','yo':'Yoruba'}
ABC = 'ABCD'
if not __debug__:
    raise SystemExit('Assertions required')


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def token(*parts):
    return digest('|'.join((SEED, *parts)))


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def raw(path):
    p = ROOT/'artifact'/path
    assert digest(p.read_bytes()) == json.loads((HELD/'heldout_run.json').read_text())['inputs_sha256'][path], path
    return p


def norm(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())


def read_target(cfg, canonical):
    if cfg == 'HI-IN':
        df = pd.read_csv(raw('data/raw/openai__MMMLU/test/mmlu_HI-IN.csv'), keep_default_na=False)
        subject = df.Subject.str.replace(r'_test\.csv_.*\.csv$', '', regex=True)
        cols, q, key, ids = list(ABC), df.Question, df.Answer, list(canonical)
    else:
        df = pd.read_parquet(raw(f'data/raw/CohereForAI__Global-MMLU/{cfg}/test-00000-of-00001.parquet'))
        subject, q, key = df.subject, df.question, df.answer
        cols = ['option_'+c for c in 'abcd']
        ids = [x.replace('/test/', '/') for x in df.sample_id]
    counts = Counter(ids)
    index = {u:j for j,u in enumerate(ids) if counts[u] == 1}
    assert len(df) == len(canonical) == 14042
    assert set(key) == set(ABC)
    return df, index, list(zip(subject, q, df[cols].astype(str).values.tolist(), key, strict=True))


def decide(v, direct, src, dest):
    """An edit is (zero-based target row, old letter, new letter or DROP)."""
    if not v and not direct:
        return 'SKIP', 'neither'
    if not v or not direct:
        return 'REVIEW', 'v1_only' if v else 'id_only'
    if v != direct:
        return 'REVIEW', 'different_target' if v[0] != direct[0] else 'different_key'
    subject, q, opts, old = dest
    if subject != src['subject'] or not norm(q) or old != v[1] or old != src['old'] or v[2] != src['new']:
        return 'REVIEW', 'fields'
    if len(opts) != 4 or not all(map(norm, opts)) or len(set(map(norm, opts))) != 4:
        return 'REVIEW', 'choices'
    return 'AUTO', 'agree'


def replay(df, edits):
    """Apply into memory only, then verify every surviving field and all removed rows."""
    key = 'Answer' if 'Answer' in df else 'answer'
    after = df.copy(deep=True)
    changed, dropped, seen = {}, set(), set()
    for j, old, new in edits:
        assert j not in seen and df.at[j,key] == old and old != new
        seen.add(j)
        if new == 'DROP':
            dropped.add(j)
        else:
            assert new in list(ABC)
            changed[j] = new
            after.at[j,key] = new
    after = after.drop(index=list(dropped))
    assert list(after.index) == [j for j in df.index if j not in dropped]
    before = df.loc[after.index]
    assert before.drop(columns=key).equals(after.drop(columns=key))
    assert after.loc[before[key].ne(after[key]), key].to_dict() == changed


def verdict(edit, ref):
    if not edit:
        return 'skipped'
    if ref is None:
        return 'unresolved'
    if edit[0] != ref[0]:
        return 'wrong_question'
    return 'correct' if edit[2] == ref[1] else 'wrong_option'


def frame():
    source = pd.read_parquet(raw('data/items/canonical.parquet'))
    can = {r.uid:r for r in source.itertuples()}
    votes = {r['uid'] for r in rows(raw('results/adjudication.csv')) if r['haiku']==r['codex']=='corrected'}
    records = [json.loads(s) for s in raw('results/errata_records.jsonl').read_text(encoding='utf8').splitlines()]
    src = {}
    for r in records:
        u = r['source_id']
        if r['fix']=='relabel' and u not in votes:
            continue
        s = can[u]
        assert int(s.answer) == r['published_key']
        src[u] = dict(q=s.question, opts=list(s.choices), subject=s.subject, old=ABC[s.answer],
                      new=ABC[r['key']] if r['fix']=='relabel' else 'DROP', issue=r['error_type'], action=r['fix'])
    assert len(votes)==68 and Counter(x['action'] for x in src.values()) == {'drop':273,'relabel':68}
    ledger = [r for r in rows(HELD/'heldout_ledger.csv') if r['config'] in LANG and r['threshold']=='0.65' and r['policy']=='primary']
    by_id = {(r['config'],r['correction_id']):r for r in ledger}
    assert len(ledger)==len(by_id)==2385
    refs = {(r['config'],r['correction_id']):r for r in rows(HELD/'heldout_reference.csv')}
    pairs, targets = [], {}
    for cfg in LANG:
        df, index, t = read_target(cfg, can)
        targets[cfg] = t
        group = []
        for u,s in src.items():
            j = index[u]
            old = t[j][3]
            direct = (j,old,s['new']) if old == s['old'] else None
            l = by_id.pop((cfg,u), None)
            v = None
            if l and l['observed_change']:
                assert l['action']==s['action'] and l['lint_status']=='UNFORWARDED'
                i = int(float(l['observed_row']))
                ch = l['observed_change']
                if ch == 'drop':
                    v = (i,t[i][3],'DROP')
                else:
                    a,b = ch.split('->')
                    assert t[i][3]==a and b in list(ABC)
                    v = (i,a,b)
            route, pattern = decide(v,direct,s,t[j])
            # Independent scoring is deliberately downstream of routing.
            r = refs[cfg,u]
            ref = None if not r['reference_row'] else (int(float(r['reference_row'])),s['new'])
            p = dict(config=cfg,uid=u,action=s['action'],id_candidate=j,
                     route=route,pattern=pattern,legacy='listed' if l else 'omitted',
                     v1=v,id=direct,selective=v if route=='AUTO' else None)
            for method in ('id','v1','selective'):
                p[method+'_score'] = verdict(p[method],ref)
            group.append(p)
        for m in ('v1','id','selective'):
            replay(df,[p[m] for p in group if p[m]])
        pairs.extend(group)
    assert not by_id and len(pairs)==len({(p['config'],p['uid']) for p in pairs})==2387
    return src,targets,pairs


def summarise(pairs):
    data=[]
    expected = {(r['config'],r['method'],r['action']):r for r in rows(ROOT/'release/study/baseline_summary.csv')
                if r['policy']=='primary' and (r['method'],r['setting']) in [('id','fixed'),('v1','frozen')]}
    for cfg in ['all', *LANG]:
        for act in ['all','drop','relabel']:
            g = [p for p in pairs if cfg in ('all',p['config']) and act in ('all',p['action'])]
            for m in ['id','v1','selective']:
                c = Counter(p[m+'_score'] for p in g)
                edits = len(g)-c['skipped']
                rev = sum(p['route']=='REVIEW' for p in g) if m=='selective' else 0
                stats = dict(requests=len(g),edits=edits,correct=c['correct'],wrong_question=c['wrong_question'],
                             wrong_option=c['wrong_option'],unresolved=c['unresolved'],skipped=c['skipped'])
                if cfg!='all' and m!='selective':
                    e=expected[cfg,m,act]
                    for k,n in stats.items():
                        assert n==int(e[k]),(cfg,m,act,k,n,e[k])
                data.append(dict(config=cfg,action=act,method=m,**stats,review=rev,skip_only=c['skipped']-rev,
                                 coverage_pct=round(100*edits/len(g),3)))
    write(OUT/'machine.csv',data)
    print(*data[:3],sep='\n')


def draw(pairs):
    groups=defaultdict(list)
    for p in pairs:
        groups[p['pattern']].append(p)
    sizes={k:min(5,len(g)) for k,g in groups.items() if k!='agree'}
    while sum(sizes.values())<60:
        k=min((k for k,n in sizes.items() if n<len(groups[k])),key=lambda k:(-len(groups[k])/(sizes[k]+1),k))
        sizes[k]+=1
    sizes['agree']=150
    sample=[]
    for k,n in sorted(sizes.items()):
        g=groups[k]
        for p in sorted(g,key=lambda p:token('draw',p['config'],p['uid']))[:n]:
            sample.append(dict(p,N=len(g),n=n))
    assert len(sample)==210
    write(OUT/'sampling.csv',[dict(pattern=k,N=len(groups[k]),n=n) for k,n in sizes.items()])
    return sample


def run():
    src,targets,pairs=frame()
    summarise(pairs)
    sample=draw(pairs)
    write(PRIVATE/'admin/paired.csv',pairs)
    print(Counter(p['pattern'] for p in pairs),Counter(p['config'] for p in sample))
    return src,targets,sample


if __name__=='__main__':
    run()
