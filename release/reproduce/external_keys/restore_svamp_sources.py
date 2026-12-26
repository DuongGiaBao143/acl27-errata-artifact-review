"""Fetch only the three pinned SVAMP files plus the official utility source."""
import pathlib,json,urllib.request,hashlib
from source_paths import ROOT,CACHE
selected=[x for x in json.loads((ROOT/'sources.json').read_text()) if
 'svamp/test-' in x['path'].replace('\\','/') or x['path'].endswith('_svamp.pkl')]
assert len(selected)==3
selected.append(dict(path='platinum-code/src/utils.py',
 url='https://raw.githubusercontent.com/MadryLab/platinum-benchmarks/8fd2f82e63c49ea1cca4266f4dded82b7ddbcb55/src/utils.py',
 sha256='408df64a330685cfdf5ff9b15009e9f86abb5da89b2ac7e25ac25b7644e92791'))
for item in selected:
 dest=CACHE/item['path'].replace('\\','/')
 assert dest.resolve().is_relative_to(CACHE.resolve())
 dest.parent.mkdir(parents=True,exist_ok=True)
 if not dest.exists():
  with urllib.request.urlopen(item['url'],timeout=180) as r:data=r.read()
  assert hashlib.sha256(data).hexdigest()==item['sha256']
  dest.write_bytes(data)
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==item['sha256'],item['path']
 print('verified',item['path'])
