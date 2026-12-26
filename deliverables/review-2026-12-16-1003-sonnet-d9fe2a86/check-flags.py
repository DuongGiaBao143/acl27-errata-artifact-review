import csv,sys,collections,statistics,json,hashlib
from pathlib import Path as P
ar,b=map(P,sys.argv[1:])
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
s=P('release/study')
e=ar/'results/lineage_edges.csv'
c=ar/'results/xfam_candidates.csv'
ds=[x for x in read(e) if x['undocumented']=='False' and x['key_fidelity'] not in ('','nan')]
n=sum(int(x['n_shared']) for x in ds)
rows=read(s/'redux_alignment.csv')
out={'legacy_input_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [c,e]},'edges':[len(ds),n,100*sum(int(x['n_shared'])*float(x['key_fidelity']) for x in ds)/n],'incorrect_key_groups':collections.Counter(r['policy_group'] for r in rows if r['error_type']=='wrong_groundtruth'),'candidates':collections.Counter(x['decision'] for x in read(c)),'terms':collections.Counter(x['class'] for x in read(s/'census_terms.csv'))}
for group in ['family','broad']:
 groups={r['model']:r[group] for r in read(s/'model_families.csv')}
 out[group]={'n':len(set(groups.values()))}
 for setting,orig in [('lm','old'),('es_common','old_common')]:
  d=collections.defaultdict(list)
  for r in read(s/'runtime_model_scores.csv'):
   d[groups[r['model']]].append(100*(float(r[setting])-float(r[orig])))
  out[group][setting]=statistics.mean(statistics.mean(x) for x in d.values())
for r in read(s/'triage_summary.csv'):
 if r['cohort']=='natural_7' and r['copy']=='ALL' and r['request_policy']=='full':out[r['method']]={k:r[k] for k in ('requests','correct','wrong_question','wrong_option','unresolved','skip')}
out['extra']=[r['uid'] for r in rows if r['error_type']=='wrong_groundtruth' and r['policy_group']!='single_replacement']
out['status']=collections.Counter(x['edge'] for x in read(s/'census_copies.csv') if not x['edge'].startswith('harness task') and x['edge'] not in ['original','correction'] and x['rule_ok']=='False')


import pyarrow.parquet as pq
x=ar/'data/errata/redux2_all.parquet'
z=pq.ParquetFile(x).read(columns=['uid','correct_answer','answer','error_type','fix_action']).to_pylist()
d=[r for r in z if r['uid'] in out['extra']]
assert len(d)==6 and all(r['error_type']=='wrong_groundtruth' for r in d)



out['missing_six']=sum(r['correct_answer'] is None for r in d)
out['identical_six']=sum(r['correct_answer']==chr(r['answer']+65) for r in d)
for name in ('harrier-oss-v1-06b-nn','mexma-nn'):
 p=ar/f'results/{name}/full/dev.json'
 q=json.loads(p.read_text())
 assert q['tau']==max(q['curve'],key=lambda row:row['F1'])['tau']
 out[name]=[q['tau'],q['best_f1'],hashlib.sha256(p.read_bytes()).hexdigest()]
print(json.dumps(out,indent=2))
