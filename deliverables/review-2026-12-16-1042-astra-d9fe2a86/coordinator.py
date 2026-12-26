from pathlib import Path as P
import json,csv,sys,collections,statistics
C=collections.Counter
out={}
def read(name):
 return list(csv.DictReader(open('release/study/'+name+'.csv',encoding='utf-8-sig')))
a=read('redux_alignment')
d=read('grading_changes')
q=read('qwen14_grades')
rt=read('native_acceptance_masks')
z=read('census_copies')
g=read('gsm8k_grades')
out['native']=[sum(int(x['included'])*4 for x in rt),sum(x['actual_mask']!=x['expected_mask'] for x in rt)]
out['policy']=C(x['policy_group'] for x in a)
out['err']=C(x['error_type'] for x in a)
out['multi']=C(x['evalscope_mask'].count('1') for x in a)
out['breakdown']={k:sum(int(r[k]) for r in d) for k in list(d[0])[1:5]}
key=[int(r['key_gains'])-int(r['key_losses']) for r in d]
def describe(x):
 return dict(gain=sum(t>0 for t in x),tie=x.count(0),loss=sum(t<0 for t in x),min=min(x),max=max(x),net=sum(x),mean_pp=100*statistics.mean(x)/5679)
out['key_only']=describe(key)
out['total']=describe([v+int(r['multi_gains']) for v,r in zip(key,d)])
out['pairs']=len(d)*5679
out['uniform_expansion_pp']=100*sum(x['evalscope_mask'].count('1')-1 for x in a if x['rewritten_options']=='0')/4/5679
stable=[x for x in q if x['scope_original']!='']
out['qwen_on_shared']={k:sum(int(r[k]) for r in stable) for k in ['light_original','light_revised','scope_original','scope_revised']}
out['qwen_on_shared']['n']=len(stable)
out['qwen_regrade']=[sum(int(x['scope_revised'])-int(x['scope_original'])==v for x in stable) for v in [1,-1]]
out['qwen_filter_pp']=100*(sum(int(x['light_original']) for x in q if x['lm_original'])/5330-sum(int(x['light_original']) for x in q)/5700)
out['census']={k:C(x[k] for x in z) for k in ('edge','edge_group','rule_ok','applicable')}
out['gsm']=C(x['status'] for x in g)
out['evalscope_prefix']=C(x['policy_group'] for x in a if int(x['redux_idx'])<6)
out['pro']=[round(100*n/k,5) for n,k in [(8985,12032),(8992,12032),(10957,12020),(10958,12020)]]
print(json.dumps(out,indent=2))
