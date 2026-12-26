"""Write a two-panel TeX scatter plot from the public model-level score ledger."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[2]
with (root / 'release/study/runtime_model_scores.csv').open(encoding='utf8') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 69
out = [r'\begingroup\setlength{\unitlength}{0.0022\textwidth}\footnotesize',
       r'\begin{picture}(450,167)']
for left, title, a, b, colour in [
    (24, 'Item selection', 'old', 'lm', '0B7285'),
    (254, 'Answer acceptance', 'old_common', 'es_common', '9C4429')]:
    out.append(fr'\put({left+94},158){{\makebox(0,0){{\textbf{{{title}}}}}}}')
    for t in [-.5,0,.5,1,1.5,2]:
        y = 32 + (t+.5)*42
        grey = '.4' if t==0 else '.84'
        out.append(fr'\put({left},{y:g}){{\color[gray]{{{grey}}}\line(1,0){{188}}}}')
        out.append(fr'\put({left-4},{y:g}){{\makebox(0,0)[r]{{\({t:g}\)}}}}')
    for t in [20,30,40,50,60,70,80]:
        x = left+(t-20)*188/65
        out.append(fr'\put({x:.2f},22){{\makebox(0,0){{{t}}}}}')
    out.append(fr'\put({left+94},8){{\makebox(0,0){{Published-key accuracy (\%)}}}}')
    for row in rows:
        x = left+(100*float(row[a])-20)*188/65
        y = 32+(100*(float(row[b])-float(row[a]))+.5)*42
        assert left <= x <= left+188 and 32 <= y <= 148
        out.append(fr'\put({x:.2f},{y:.2f}){{\color[HTML]{{{colour}}}\circle*{{3.4}}}}')
out.append(r'\end{picture}\endgroup')
(root / 'manuscript/sections/fig_policy_effects.tex').write_text('\n'.join(out)+'\n',encoding='utf8')
