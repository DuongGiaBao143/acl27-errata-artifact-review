"""Source check for Table 17 using local frozen inputs. Run from the paper worktree."""
import sys, tempfile, subprocess, hashlib, json, shutil
from pathlib import Path
d=Path(__file__).resolve().parent
src=d.parent/'redux-lighteval-5700-20261220'
names={'limopro':'limopro_cache','random-sft':'sft_cache'}
pins=json.loads(Path('release/reproduce/public_lighteval_sources.json').read_text())['files']
assert len(pins)==115
with tempfile.TemporaryDirectory(dir=d,prefix='check-') as tmp:
    dest=Path(tmp).resolve()
    assert dest.parent==d
    for k,(_,h) in pins.items():
        m,f=k.split('/')
        item=src/names[m]/f.replace('.parquet','.LOGPROBS.parquet')
        assert hashlib.sha256(item.read_bytes()).hexdigest()==h, k
        path=(dest/k).resolve()
        assert path.is_relative_to(dest)
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(item,path)
    r=subprocess.run([sys.executable,'-B','release/reproduce/public_lighteval.py','--cache',str(dest)],check=True,capture_output=True,text=True)
    result=json.loads(r.stdout.split('\n',1)[1])
    assert result==json.loads((d/'verify-study.json').read_text())['public_lighteval']
    print(r.stdout)
