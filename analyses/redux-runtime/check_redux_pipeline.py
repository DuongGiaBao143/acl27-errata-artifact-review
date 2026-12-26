"""Read-only check of the proposed MMLU-Redux audit. Run from a full project root.
Requires numpy, pandas and pyarrow. Uses existing scores and local prediction files.
No network or model execution. By default no output files are written.
"""
from pathlib import Path
import argparse
import hashlib
import os
import sys
# Anaconda on Windows may store Arrow DLLs outside the package directory.
dll_path = Path(sys.prefix) / 'Library/bin'
if os.name == 'nt' and dll_path.is_dir():
    dll_dir = os.add_dll_directory(str(dll_path))
import re
import unicodedata
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, default=root / 'artifact')
parser.add_argument('--out', type=Path, help='Write per-model aggregate counts to this CSV')
args = parser.parse_args()
data = args.archive / 'data'
trace = pd.read_csv(root / 'analyses/redux-runtime/graded-targets.csv.gz')
scores = pd.read_csv(root / 'release/study/runtime_model_scores.csv')
rx = pd.read_parquet(data / 'errata/redux2_all.parquet')
rx = rx.sort_values(['subject','redux_idx']).reset_index(drop=True)
assert len(trace) == len(rx) == rx.uid.nunique() == 5700
assert len(scores) == scores.model.nunique() == 69
assert not rx.duplicated(['subject','redux_idx']).any()
hashes = rx.question.map(lambda s: hashlib.sha256(s.encode()).hexdigest())
assert (hashes == trace.question_sha256).all()
published = rx.answer.to_numpy(int)
assert np.array_equal(published,trace.published_index)
can = pd.read_parquet(data / 'items/canonical.parquet').set_index('uid').loc[rx.uid]
assert np.array_equal(published, can.answer.to_numpy(int))

def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', str(s))).strip()

def prompt(row):
    return tuple(norm(s) for s in [row.question,*row.choices])

mismatch = np.array([prompt(a)!=prompt(b) for a,b in zip(rx.itertuples(),can.itertuples())])
ok = rx.error_type.eq('ok').to_numpy()
rw = trace.rewritten_options.to_numpy()
assert rw.dtype == np.bool_
targets = np.array([[letter in s.split('|') for letter in 'ABCD'] for s in trace.evalscope_targets])
rel = rx.fix_action.eq('relabel').to_numpy()
multi = targets.sum(1)>1
single = (targets.sum(1)==1) & targets[np.arange(len(rx)),published]
unchanged = single & ~ok & ~rw
assert (targets[rel].sum(1)==1).all()
assert targets[rel,rx.loc[rel,'fixed_answer'].to_numpy(int)].all()
groups = {'ok':ok,'single_replacement':rel,'multiple':multi,'rewrite':rw,'published_flagged':unchanged}
assert np.all(np.stack(list(groups.values())).sum(0)==1)
assert np.all(single[ok])
assert np.sum(published==0)==1298 and targets[:,0].sum()==1311
print('Groups and normalized mismatches', {k:(int(v.sum()),int((v&mismatch).sum())) for k,v in groups.items()})
ix = rx.uid.eq('elementary_mathematics/342')
assert ix.sum()==1 and trace.loc[ix,'evalscope_targets'].item()=='B'
assert {k:(int(v.sum()),int((v&mismatch).sum())) for k,v in groups.items()} == {
    'ok':(5330,9),'single_replacement':(100,0),'multiple':(30,0),
    'rewrite':(21,0),'published_flagged':(219,1)}
assert not (rel & rw).any() and not (multi & rw).any()

predictions = []
for model in scores.model:
    path = data / 'olb' / (model.replace('/','__') + '.parquet')
    vals = pd.read_parquet(path,columns=['uid','llA','llB','llC','llD'])
    vals = vals.drop_duplicates('uid').set_index('uid').loc[rx.uid].to_numpy()
    assert np.isfinite(vals).all()
    predictions.append(vals.argmax(axis=1))
pred = np.stack(predictions)
old = (pred == published)
es = targets[np.arange(len(rx)),pred]
assert np.array_equal(old[:,ok],es[:,ok])
assert np.array_equal(old[:,unchanged],es[:,unchanged])
for name, matrix, mask in [('old',old,np.ones(len(rx),bool)),('lm',old,ok),('old_common',old,~rw),
                           ('es_common',es,~rw),('old_100',old,rel),('es_100',es,rel)]:
    np.testing.assert_allclose(matrix[:,mask].mean(1),scores[name],atol=1e-12,rtol=0)
print('Matched six stored score columns for all models.')
i,j = np.triu_indices(len(scores),1)
def compare(name, first, second, a, b):
    x,y = first[:,a].sum(1),second[:,b].sum(1)
    diff = 100*(y/b.sum()-x/a.sum())
    swaps = ((x[i]-x[j])*(y[i]-y[j])<0).sum()
    print(name,'N',a.sum(),b.sum(),'signed mean, max abs (pp), strict swaps',round(diff.mean(),6),
          round(abs(diff).max(),6),swaps,'higher/same/lower',int((diff>0).sum()),int((diff==0).sum()),int((diff<0).sum()))
    return diff

for title,base in [('All',np.ones(len(rx),bool)),('Matched prompts',~mismatch)]:
    print(title)
    compare('Filter: original to ok-only',old,old,base,base&ok)
    common = base & ~rw
    gap = compare('Targets: published to EvalScope',old,es,common,common)
    compare('Control: shared ok',old,es,base&ok,base&ok)
    changed = (old[:,common] != es[:,common])
    print('Changed decisions, total decisions',changed.sum(), changed.size)
    parts = []
    for name,mask in [('replacements',rel),('multiple',multi)]:
        s = common & mask
        gains,losses = (~old[:,s]&es[:,s]).sum(1),(old[:,s]&~es[:,s]).sum(1)
        part = 100*(gains-losses)/common.sum()
        parts.append(part)
        print(name,'items, gains, losses, mean pp',s.sum(),gains.sum(),losses.sum(),round(part.mean(),6))
    np.testing.assert_allclose(gap,parts[0]+parts[1],atol=1e-12,rtol=0)
print('Every model reconciles.')

if args.out:
    result = pd.DataFrame({'model':scores.model})
    for key,mask in [('key',rel),('multi',multi)]:
        result[key+'_gains'] = (~old[:,mask]&es[:,mask]).sum(1)
        result[key+'_losses'] = (old[:,mask]&~es[:,mask]).sum(1)
    # Totals excluded from each baseline in the normalized-input sensitivity.
    result['excluded_ok_hits'] = old[:,mismatch&ok].sum(1)
    result['excluded_flagged_hits'] = old[:,mismatch&~ok].sum(1)
    result.to_csv(args.out,index=False,lineterminator='\n')
