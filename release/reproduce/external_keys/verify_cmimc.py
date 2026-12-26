"""Offline, fixed-response replay using unmodified upstream MathArena grading code.

The native loader method is executed with a local parquet transport replacing
Hub I/O. No mapping/normalization/grading code is replaced. This is a controlled
two-data-revision replay of ONE implementation, not a two-harness comparison.
"""
import ast, base64, collections, hashlib, importlib.metadata, json, os
import pathlib, socket, sys, types
import pyarrow.parquet as pq
import yaml
from source_paths import ROOT,CACHE,OUTPUT

CODE=CACHE/'matharena-code'
if (ROOT/'cmimc-code-sources.json').exists():
 for source in json.loads((ROOT/'cmimc-code-sources.json').read_text()):
  assert hashlib.sha256((CACHE/source['path']).read_bytes()).hexdigest()==source['sha256'],source['path']
sys.path.insert(0,str(CODE/'src'))
from matharena.grader import extract_and_grade
from matharena.utils import normalize_conversation
from loguru import logger
logger.remove()

def digest(x):
 return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def blocked(*a,**kw):raise RuntimeError('Network is disabled for this replay')
socket.socket.connect=blocked
socket.create_connection=blocked

manifest=json.loads((ROOT/'cmimc-sources.json').read_text())
for s in manifest:
 assert digest((CACHE/s['path']).read_bytes())==s['sha256'],s['path']
config=yaml.safe_load((CODE/'configs/competitions/cmimc/cmimc_2025.yaml').read_text())
assert config['dataset_path']=='MathArena/cmimc_2025'
assert not config.get('lean',False) and config.get('grading','parser')=='parser'

runner_tree=ast.parse((CODE/'src/matharena/runner.py').read_text(encoding='utf-8'))
native_loader=next(n for cls in runner_tree.body if isinstance(cls,ast.ClassDef)
 for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_load_problems')
def load_native(label):
 table=pq.read_table(CACHE/'cmimc'/label/'data/train-00000-of-00001.parquet')
 class LocalDataset:
  def to_list(self):return table.to_pylist()
 def local_transport(path,split):
  assert path==config['dataset_path'] and split=='train'
  return LocalDataset()
 env={'os':os,'base64':base64,'load_dataset':local_transport}
 exec(compile(ast.Module(body=[native_loader],type_ignores=[]),str(CODE/'src/matharena/runner.py'),'exec'),env)
 return env['_load_problems'](types.SimpleNamespace(competition_config=config),None)
a={str(r['problem_idx']):r for r in load_native('old')}
b={str(r['problem_idx']):r for r in load_native('new')}
assert a.keys()==b.keys() and len(a)==40
input_matched=[k for k in a if a[k]['problem']==b[k]['problem']]
key_changed=[k for k in input_matched if a[k]['answer']!=b[k]['answer']]
assert len(input_matched)==39 and key_changed==['7']
assert a['7']['answer']=='930' and b['7']['answer']=='932'

def read_outputs(label):
 return pq.read_table(CACHE/'cmimc'/label/'data/train-00000-of-00001.parquet').to_pylist()
old=read_outputs('old_outputs');new=read_outputs('new_outputs')
key=lambda r:(r['problem_idx'],r['model_config'],r['idx_answer'])
oa={key(r):r for r in old};nb={key(r):r for r in new}
assert len(oa)==len(old)==len(nb)==len(new)==5600 and oa.keys()==nb.keys()
all_models={r['model_config'] for r in old}
assert len(all_models)==35
assert set(oa)=={(str(p),m,i) for p in range(1,41) for m in all_models for i in range(4)}
for k,r in oa.items():
 for col in ['problem','answer','all_messages','user_message','output_tokens']:
  assert r[col]==nb[k][col],(k,col)

focal=[r for r in old if r['problem_idx']=='7']
assert len(focal)==140 and len({r['model_config'] for r in focal})==35
assert all(collections.Counter((r['idx_answer'] for r in focal if r['model_config']==m))=={0:1,1:1,2:1,3:1} for m in {r['model_config'] for r in focal})
assert all(r['problem']==a['7']['problem'] for r in focal)

results=[]
for r in focal:
 messages=normalize_conversation(json.loads(r['all_messages']))
 assert messages[-1]['content']==r['answer'],key(r)
 record={'problem_idx':'7','model_config':r['model_config'],'idx_answer':r['idx_answer'],
         'reply_sha256':digest(r['answer']),'all_messages_sha256':digest(r['all_messages']),
         'stored_old_parsed':r['parsed_answer'],'stored_old_correct':r['correct'],
         'stored_new_parsed':nb[key(r)]['parsed_answer'],'stored_new_correct':nb[key(r)]['correct']}
 for label,target in [('old','930'),('new','932')]:
  try:
   parsed,correct,warning=extract_and_grade(messages,r['output_tokens'],target,config)
   record[label]={'parsed':str(parsed),'correct':bool(correct),'warning':warning,'exception':None}
  except Exception as e:
   record[label]={'parsed':None,'correct':False,'warning':None,'exception':type(e).__name__+': '+str(e)}
 assert record['old']['parsed']==record['new']['parsed']
 results.append(record)

counter=collections.Counter((r['old']['correct'],r['new']['correct']) for r in results)
models=[]
for m in sorted({r['model_config'] for r in results}):
 rr=[r for r in results if r['model_config']==m]
 models.append({'model_config':m,'n':len(rr),'old_correct':sum(r['old']['correct'] for r in rr),
  'new_correct':sum(r['new']['correct'] for r in rr),'plus':sum(not r['old']['correct'] and r['new']['correct'] for r in rr),
  'minus':sum(r['old']['correct'] and not r['new']['correct'] for r in rr)})
controls=[]
for answer in ['930','932']:
 msgs=[{'role':'assistant','content':r'\boxed{'+answer+'}'}]
 controls.append({'reply':msgs[0]['content'],'old':list(map(str,extract_and_grade(msgs,5,'930',config))),
 'new':list(map(str,extract_and_grade(msgs,5,'932',config)))})
msgs=[{'role':'assistant','content':r'\boxed{'+a['1']['answer']+'}'}]
controls.append({'problem_idx':'1','old':list(map(str,extract_and_grade(msgs,5,a['1']['answer'],config))),
 'new':list(map(str,extract_and_grade(msgs,5,b['1']['answer'],config)))})

# Independent integer arithmetic checks the published correction without an LLM.
v=total=0
for n in range(1,811):
 v=10*v+n%10;x=v
 while x%3==0:x//=3;total+=1
assert total==932

summary={'classification':'controlled counterpart: one official implementation, two official data revisions',
 'upstream_code_commit':'d98156fa67822629b7554faabeeea5682f4ad0ca','config':config,
 'dataset_rows':40,'identical_input_rows':39,'rewritten_ids':['23'],'answer_changed_ids':['7'],
 'p7_problem_sha256':digest(a['7']['problem']),'old_answer':'930','new_answer':'932',
 'exact_integer_check':total,'archive_rows_each':5600,'archive_unique_keys_each':5600,
 'archive_raw_reply_unchanged_count':5600,'p7_rows':140,'p7_models':35,'runs_per_model':4,
 'archive_coverage':'40 problem IDs x 35 model configs x 4 runs; complete Cartesian product',
 'native_old_correct':sum(r['old']['correct'] for r in results),
 'native_new_correct':sum(r['new']['correct'] for r in results),
 'zero_to_one':counter[(False,True)],'one_to_zero':counter[(True,False)],
 'zero_to_zero':counter[(False,False)],'one_to_one':counter[(True,True)],
 'exceptions':sum(r['old']['exception'] is not None or r['new']['exception'] is not None for r in results),
 'native_unparsed':sum(r['old']['parsed'] in ['None','[]'] for r in results),
 'warnings_old':dict(collections.Counter(r['old']['warning'] for r in results)),
 'warnings_new':dict(collections.Counter(r['new']['warning'] for r in results)),
 'old_stored_vs_native_disagreements':[r for r in results if r['stored_old_correct']!=r['old']['correct']],
 'new_stored_vs_native_disagreements':[r for r in results if r['stored_new_correct']!=r['new']['correct']],
 'controls':controls,'models':models,'network_disabled':True,
 'versions':{p:importlib.metadata.version(p) for p in ['pyarrow','loguru','sympy','regex','antlr4-python3-runtime','PyYAML','axiom-axle']}}
(OUTPUT/'cmimc/replay-decisions.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
(OUTPUT/'cmimc/replay-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ['models','old_stored_vs_native_disagreements','new_stored_vs_native_disagreements']},indent=2))