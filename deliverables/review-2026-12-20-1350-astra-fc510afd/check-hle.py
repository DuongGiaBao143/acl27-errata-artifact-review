"""Verify the baseline behind the reported 44 reversals. Run from checkout with a pinned ZenMux ZIP argument. Counts only."""
import os,sys,hashlib,re,csv,json,itertools,zipfile
from pathlib import Path
os.environ["HF_HUB_OFFLINE"]="1"
sys.path.insert(0,str(Path('release/reproduce/hle').resolve()))
import replay
with open(sys.argv[1],'rb') as f:
    h=hashlib.file_digest(f,'sha256').hexdigest()
assert h=='fc6ffe70e4786b9532a9d679cf8143956b02ed85127fc98383bf0d86c09407f0'
text,gold,keys=replay.aligned_text()
rows=list(csv.DictReader(open('release/study/hle.csv',encoding='utf8')))
data=[]
with zipfile.ZipFile(sys.argv[1]) as z:
    def load(name):
        item,=[p for p in z.namelist() if p.endswith('/'+name)]
        return json.loads(z.read(item),object_pairs_hook=replay.unique)
    meta=load('judge_statistics_20250922_122904.json')['model_statistics']
    for row in rows:
        pred=load(meta[row['system']]['judged_file'])['judged_predictions']
        assert pred.keys()==text.keys()
        verdict={i:s['judge_response']['correct']=='yes' for i,s in pred.items()}
        assert all(s['judge_response']['correct_answer']==text[i] for i,s in pred.items())
        assert sum(verdict.values())==int(row['all_yes'])
        original={}; revised={}
        for i,(a,b) in keys.items():
            m=re.match(r'\W*([A-Z])\b',str(pred[i]['judge_response'].get('model_answer') or '').strip())
            letter=m.group(1) if m else None
            original[i]=letter==a
            revised[i]=letter==b
        x,y=sum(original.values()),sum(revised.values())
        assert (x,y)==(int(row['key_original_yes']),int(row['key_revised_yes']))
        old=sum(verdict[i] for i in keys)
        disagreements=sum(original[i]!=verdict[i] for i in keys)
        base=sum(verdict.values())
        data.append((base,base-x+y,base-old+x,base-old+y,disagreements,old,x))
assert len(data)==42 and len(keys)==89
def flips(a,b):
    return {(i,j) for i,j in itertools.combinations(range(42),2) if (data[i][a]-data[j][a])*(data[i][b]-data[j][b])<0}
def top(a):return sorted(range(42), key=lambda i:-data[i][a])[:10]
f,g=flips(0,1),flips(2,3)
assert len(f)==44
print(json.dumps(dict(zenmux_sha256=h,pairs=42*89,archived_on_89=sum(t[5] for t in data),letter_on_89=sum(t[6] for t in data),verdict_disagreements=sum(t[4] for t in data),configs_disagree=sum(t[4]>0 for t in data),configs_total_different=sum(t[5]!=t[6] for t in data),max_abs_diff=max(abs(t[5]-t[6]) for t in data),published_formula_reversals=len(f),fixed_letter_reversals=len(g),shared_reversals=len(f&g),original_top_ten_same=top(0)==top(2),fixed_letter_top_ten_order_kept=top(2)==top(3),max_margin=max(abs(data[i][2]-data[j][2]) for i,j in g)),indent=2))