"""Write a two-panel TeX scatter plot from the public model-level score ledger."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[2]
with (root / 'release/study/runtime_model_scores.csv').open(encoding='utf8') as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 69
out = [r'\begingroup\setlength{\unitlength}{0.0022\textwidth}\footnotesize',
       r'\begin{picture}(450,167)']
width = 180
for left, title, population, a, b, colour in [
    (36, '(a) Item selection', r'5,700 \(\rightarrow\) 5,330', 'old', 'lm', '0B7285'),
    (266, '(b) Answer acceptance', '5,679 fixed', 'old_common', 'es_common', '9C4429')]:
    mid = left + width // 2
    out.append(fr'\put({mid},160){{\makebox(0,0){{\textbf{{{title}}}}}}}')
    out.append(fr'\put({mid},148){{\makebox(0,0){{{population}}}}}')
    out.append(fr'\put({left-30},83){{\makebox(0,0){{\rotatebox{{90}}{{\(\Delta\) accuracy (pp)}}}}}}')
    for t in [-.5, 0, .5, 1, 1.5, 2]:
        y = 31 + (t + .5) * 39
        grey = '.4' if t == 0 else '.84'
        out.append(fr'\put({left},{y:g}){{\color[gray]{{{grey}}}\line(1,0){{{width}}}}}')
        out.append(fr'\put({left-4},{y:g}){{\makebox(0,0)[r]{{\({t:g}\)}}}}')
    for t in range(20, 81, 10):
        x = left + (t - 20) * width / 65
        out.append(fr'\put({x:.2f},21){{\makebox(0,0){{{t}}}}}')
    out.append(fr'\put({mid},7){{\makebox(0,0){{Published-key accuracy (\%)}}}}')
    out.append(r'\thicklines')
    for row in rows:
        x = left + (100 * float(row[a]) - 20) * width / 65
        y = 31 + (100 * (float(row[b]) - float(row[a])) + .5) * 39
        assert left <= x <= left + width and 31 <= y <= 138
        out.append(fr'\put({x:.2f},{y:.2f}){{\color[HTML]{{{colour}}}\circle{{2.4}}}}')
    out.append(r'\thinlines')
out.append(r'\end{picture}\endgroup')
(root / 'manuscript/sections/fig_policy_effects.tex').write_text('\n'.join(out)+'\n',encoding='utf8')
