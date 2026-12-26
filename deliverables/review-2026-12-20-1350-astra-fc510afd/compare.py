"""Recompute and compare mock review metrics, preserving all raw responses."""
from pathlib import Path
import json, hashlib, re, runpy
root=Path(__file__).resolve().parent
def read(name):return (root/name).read_text(encoding='utf8')
def digest(path):return hashlib.sha256((root/path).read_bytes()).hexdigest()
def dump(name, data): (root/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
meta=json.loads(read('manifest.json'))
assert meta['lines']==len(read('paper.txt').splitlines())==5290
assert [int(i) for i in re.findall('===== PDF page (\\d+) of 38 =====',read('paper.txt'))]==list(range(1,39))
for file,expected in meta['files'].items():assert digest(file)==expected, file
for k in ('submitted','clean'):assert digest(k+'.pdf')==meta[k]['sha256']
info=json.loads(read('coverage.json'))
meta['reviews']={}
for x in info['reviewers']:
    label='a'+str(x['reviewer'])
    file=label+'.md'
    doc=read(file).strip()
    assert doc.startswith('OVERALL_MERIT:') and len(re.findall('^## ',doc,re.M))==6
    major,minor=doc.count('[MAJOR]'),doc.count('[MINOR]')
    qs=doc.split('## Questions for the authors')[1].split('## What would')[0]
    rec=doc.split('## What would raise your score')[1].split('## Checkable')[0]
    assert 0<len(re.findall(r'^\d+[.)]',qs,re.M))<=5 and 0<len(re.findall(r'^[-*] ',rec,re.M))<=3
    assert major+minor>0 and doc.split('## Checkable issues')[1].strip()
    meta['reviews'][file]=dict(source_ref=x['ref'],model=meta['model'],effort=meta['effort'],sha256=digest(file),major=major,minor=minor)
runpy.run_path(str(root/'score.py'))
def values(name):
    a=json.loads(read(name))['panels']['GPT-6.3 Astra xhigh']
    assert a['n']==3
    return {**a['means'],**{k:a[k] for k in ['weighted','spread','champions','rejects']}}
now=values('scores.json')
old=values('previous.json')
dump('comparison.json',{k:dict(current=v,previous=old[k],delta=round(v-old[k],8)) for k,v in now.items()})
dump('manifest.json',meta)
print(meta['reviews'])
