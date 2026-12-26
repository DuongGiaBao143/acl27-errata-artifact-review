"""Controlled fixed-response replay; upstream Platinum parser/scorer, both keys.
No APIs, no model generation. Not a demonstration of independent harnesses.
"""
import ast, collections, hashlib, io, json, pathlib, pickle, re
import pyarrow.parquet as pq
from source_paths import ROOT,CACHE,OUTPUT
class DataOnlyUnpickler(pickle.Unpickler):
 def find_class(self,module,name):raise ValueError('Global forbidden: '+module+'.'+name)
def digest(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
src=CACHE/'platinum-code/src/utils.py'
tree=ast.parse(src.read_text())
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['get_parse_fn','check_prediction']]
env={'re':re}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(src),'exec'),env)
rows=pq.read_table(CACHE/'sources/platinum-bench-paper-version/svamp/test-00000-of-00001.parquet').to_pylist()
current=pq.read_table(CACHE/'sources/platinum-bench/svamp/test-00000-of-00001.parquet').to_pylist()
assert len(rows)==len(current)==300
cur={r['ID']:r for r in current}
for r in rows:
 for field in ['ID','Body','Question','Answer','original_target','platinum_prompt','platinum_prompt_no_cot']:
  assert r[field]==cur[r['ID']][field],(r['ID'],field)
 if r['cleaning_status']=='revised':assert r['platinum_target']==cur[r['ID']]['platinum_target']
 assert float(r['Answer'])==float(r['original_target'][0])
cachepath=CACHE/'sources/platinum-bench-paper-cache/reliability_benchmark_cache_svamp.pkl'
cache=DataOnlyUnpickler(io.BytesIO(cachepath.read_bytes())).load()
index={}
for i,r in enumerate(rows):
 for field in ['platinum_prompt','platinum_prompt_no_cot']:
  p=r[field]
  for q in [p,p.replace('Then, provide','Provide')]:
   assert q not in index or index[q]==i
   index[q]=i
decisions=[];unknown=[]
for key,response in cache.items():
 prompt=key[0]
 if prompt not in index:unknown.append(key);continue
 r=rows[index[prompt]]
 try:parsed=env['get_parse_fn'](r['platinum_parsing_strategy'])(response);error=None
 except Exception as e:parsed=None;error=type(e).__name__+': '+str(e)
 old=False if error else env['check_prediction'](parsed,r['original_target'],prompt,'svamp')
 new=False if error else env['check_prediction'](parsed,r['platinum_target'],prompt,'svamp')
 decisions.append(dict(id=r['ID'],model=key[3],temperature=key[1],cache_index=key[2],
  prompt_sha256=digest(prompt),reply_sha256=digest(response),parsed=parsed,error=error,
  status_paper=r['cleaning_status'],status_current=cur[r['ID']]['cleaning_status'],
  original_target=r['original_target'],platinum_target=r['platinum_target'],old=old,new=new))
assert not unknown and len(decisions)==7500
assert len({(d['id'],d['model']) for d in decisions})==7500
assert len({r['ID'] for r in rows})==300
assert all(len([d for d in decisions if d['model']==m])==300 for m in {d['model'] for d in decisions})
def stats(ds):
 return dict(n=len(ds),old_correct=sum(d['old'] for d in ds),new_correct=sum(d['new'] for d in ds),
  plus=sum(not d['old'] and d['new'] for d in ds),minus=sum(d['old'] and not d['new'] for d in ds),
  parse_errors=sum(d['error'] is not None for d in ds))
summary=dict(classification='controlled counterpart: same upstream Platinum parser/scorer with original_target vs platinum_target',
 code_commit='8fd2f82e63c49ea1cca4266f4dded82b7ddbcb55',code_sha256=digest(src.read_bytes()),
 rows=300,model_count=25,cache_entries=len(cache),unmatched_cache_entries=0,
 statuses_paper=dict(collections.Counter(r['cleaning_status'] for r in rows)),
 statuses_current=dict(collections.Counter(r['cleaning_status'] for r in current)),
 all_rows=stats(decisions),retained_paper=stats([d for d in decisions if d['status_paper']!='rejected']),
 changed_target_ids_since_paper=[r['ID'] for r in rows if r['platinum_target']!=cur[r['ID']]['platinum_target']],
 revised=[{k:v for k,v in r.items() if k in ['ID','Body','Question','Answer','original_target','platinum_target','cleaning_status']} for r in rows if r['cleaning_status']=='revised'],
 revised_decisions=stats([d for d in decisions if d['status_paper']=='revised']),
 models=[{'model':m,**stats([d for d in decisions if d['model']==m and d['status_paper']!='rejected'])} for m in sorted({d['model'] for d in decisions})])
(OUTPUT/'svamp-decisions.json').write_text(json.dumps(decisions,indent=2),encoding='utf-8')
(OUTPUT/'svamp-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ['models','revised']},indent=2))
