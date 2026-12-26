"""Restore only pinned CMIMC sources, checking SHA256. No model inference."""
import pathlib, json, urllib.request, hashlib
from source_paths import ROOT,CACHE
for manifest in ['cmimc-sources.json','cmimc-code-sources.json']:
 for item in json.loads((ROOT/manifest).read_text()):
  path=CACHE/item['path']
  assert path.resolve().is_relative_to(CACHE.resolve())
  path.parent.mkdir(parents=True,exist_ok=True)
  if not path.exists():
   with urllib.request.urlopen(item['url'],timeout=180) as response:
    data=response.read()
   assert hashlib.sha256(data).hexdigest()==item['sha256'],item['path']
   path.write_bytes(data)
  assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'],item['path']
  print('verified',item['path'])
