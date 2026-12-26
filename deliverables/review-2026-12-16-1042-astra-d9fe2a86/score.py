import re,statistics as st,json,sys
from pathlib import Path
base=Path(__file__).resolve().parent
fields='OVERALL_MERIT REVIEWER_EXPERTISE NOVELTY TECHNICAL_SOUNDNESS EVALUATION PRESENTATION RELEVANCE_TO_ACL P_ACCEPT'.split()
def inspect(n):
    text=(base/f'review-r{n}.md').read_text(encoding='utf-8-sig').strip()
    scores={k:float(re.search('(?m)^'+k+r':\s*([0-9.]+)',text)[1]) for k in fields}
    assert all((0<=v<=1 if k=='P_ACCEPT' else v.is_integer() and 1<=v<=(4 if k=='REVIEWER_EXPERTISE' else 5)) for k,v in scores.items())
    parts=re.split(r'(?m)^## +',text)[1:]
    assert len(parts)==6
    summary,strengths,weaknesses,questions,raise_score,issues=[p.split('\n',1)[1].strip() for p in parts]
    issues_list=[l for l in issues.splitlines() if re.match(r'^\|\s*(?:C|I|#)?\d+',l)]
    return dict(reviewer=n,scores=scores,weaknesses=re.findall(r'\[(MAJOR|MINOR)\]',weaknesses),questions=len(re.findall(r'(?m)^\d+[.)]',questions)),proposals=len(re.findall(r'(?m)^[-*] ',raise_score)),issues=issues_list,summary=summary)
r=[inspect(n) for n in [1,2,3]]
current={k:st.mean(x['scores'][k] for x in r) for k in fields}
o=[x['scores']['OVERALL_MERIT'] for x in r]
e=[x['scores']['REVIEWER_EXPERTISE'] for x in r]
current.update(weighted=sum(x*y for x,y in zip(o,e))/sum(e),spread=max(o)-min(o),champions=sum(x>=4 for x in o),rejects=o.count(1))
sonnet=json.loads((base.parent/'mock-review-2026-12-16-sonnet-d9fe2a86/results.json').read_text(encoding='utf-8-sig'))['current']
# Only the December 16 rounds are bundled. Retain the December 15 comparison as stored.
previous=json.loads((base/'results.json').read_text(encoding='utf-8-sig'))['previous_astra']
out=dict(model='gpt-6.3-astra',effort='xhigh',current=current,previous_astra=previous,same_pdf_sonnet=sonnet,reviewers=r)
(base/'results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(out,ensure_ascii=False))
