import sys,csv,re,json,itertools
from pathlib import Path
o=Path(__file__).parent
def table(name):return list(csv.DictReader((Path('release/study')/(name+'.csv')).open(encoding='utf-8-sig')))
d={r['model']:r for r in table('grading_changes')}
n={r['model']:r for r in table('native_model_counts')}
assert n.keys()==d.keys() and len(n)==69
def signs(v):return dict(gain=sum(x>0 for x in v),tie=v.count(0),loss=sum(x<0 for x in v))
res={}
res['multi_only']=signs([int(x['multi_gains'])-int(x['multi_losses']) for x in d.values()])
scores={}
for m,r in n.items():
 a,b,f=map(int,[r['old_common_hits'],r['native_common_hits'],r['fallback_gains']])
 e=int(d[m]['excluded_ok_hits'])+int(d[m]['excluded_flagged_hits'])
 scores[m]={'common':(a,b),'matched':(a-e,b-e),'no_prose':(a,b-f)}
def reversed_pairs(k):
 return {(x,y) for x,y in itertools.combinations(sorted(scores),2) if (scores[x][k][0]-scores[y][k][0])*(scores[x][k][1]-scores[y][k][1])<0}
rr={k:reversed_pairs(k) for k in ('common','matched','no_prose')}
res['strict_pairs']={k:len(v) for k,v in rr.items()}
res['in_all_three_first_max']=sorted(set.intersection(*rr.values()))
assert list(res['strict_pairs'].values())==[8,5,6]
res['active_by_family']={}
for x in table('action_breakdown'):
 if x['scope']=='family':
  f=x['family'];res['active_by_family'][f]=res['active_by_family'].get(f,0)+int(x['records'])
assert sum(res['active_by_family'].values())==9614
res['cascade_rows']=[i for i,line in enumerate(Path('manuscript/sections/tab_allcopies.tex').read_text(encoding='utf8').splitlines(),1) if 39<=i<=57 and '& cascade &' in line]
assert len(res['cascade_rows'])==9
res['patches']={x['method']:{k:int(x[k]) for k in ['requests','correct','wrong_question','wrong_option','unresolved','skip']} for x in table('triage_summary') if x['method'] in ['id_position','v1_0.65'] and x['cohort']=='natural_7' and x['request_policy']=='full' and x['copy']=='ALL'}
print(json.dumps(res,indent=2))
(o/'cross-checks.json').write_text(json.dumps(res,indent=2),encoding='utf8')
