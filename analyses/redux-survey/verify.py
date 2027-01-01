"""Offline checks of the frozen screen, coding, and Table 38 arithmetic."""
from collections import Counter
from pathlib import Path
from statistics import mean
import csv
import re
from replay import TABLE

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def verify():
    if not __debug__:
        raise RuntimeError('Run Python without -O')
    frame = read('screen.csv')
    survey = read('observations.csv')
    scores = read('table38.csv')
    assert [int(r['rank']) for r in frame] == list(range(1,122))
    assert len({r['id'] for r in frame}) == len(frame)
    assert [r['rank'] for r in frame if r['status']=='included'] == [r['rank'] for r in survey]
    assert len(survey) == 24 and int(survey[-1]['rank']) == 53
    assert all((int(r['rank']) > 53) == (r['status'] == 'reserve') for r in frame)
    assert all(r['reason'] for r in frame)
    assert all(r['record_sha256'] for r in frame[:53])
    for r in survey:
        assert r['id'] == frame[int(r['rank'])-1]['id']
        assert all(r[k] for k in ('locator', 'system', 'score', 'page', 'metric','caveat'))
        assert r['grade'] == dict(replay='A', text='B', code='B', conflict='C', partial='C')[r['support']]
        if r['grade'] != 'C':
            assert 'NR' not in (r['inclusion'], r['accepted_answer'])
        assert re.fullmatch('[a-f0-9]{64}', r['pdf_sha256'])
        assert bool(r['n']) == (r['count_basis']!='NR')
        for url in r['source_checks'].split():
            assert re.search(r'/blob/[a-f0-9]{40}/',url)
    print('Screen', Counter(r['status'] for r in frame))
    print('Screened by search list', Counter(r['source'] for r in frame[:53]))
    main = [r for r in survey if r['scope'] != 'English control']
    assert len(main) == 23 and all(r['rank'] != '48' for r in main)
    assert Counter(r['grade'] for r in main) == {'A': 1, 'B': 6, 'C': 16}
    print('Count evidence', Counter(r['count_basis'] for r in main))
    print('Support', Counter(r['support'] for r in main))
    print('Explicit 2.0 in text', sum(r['release_in_text']=='2.0' for r in main))
    for name, omit in [('Original screen', set()), ('Main', {48}), ('No borderline', {8,43,48}), ('No borderline or error-rate anchor', {8,16,43,48})]:
        selected = [r for r in survey if int(r['rank']) not in omit]
        print(name, len(selected), Counter(r['grade'] for r in selected))
    assert [r['model'] for r in scores] == list(TABLE)
    for r in scores:
        n, a, b, g, l, h = (int(r[k]) for k in ('n','original_errors','corrected_errors','gains','losses','ok_hits'))
        assert (n,int(r['ok_n'])) == (5406,5321)
        assert tuple(f'{100*x/n:.1f}' for x in (a,b)) == TABLE[r['model']]
        assert TABLE[r['model']] == (r['printed_original_error_pct'],r['printed_corrected_error_pct'])
        assert a-b == g-l == int(r['net']) and g+l <= 85
        assert n-a == h+l and n-b == h+g
        assert f'{100*(a-b)/n:.6f}' == r['accuracy_delta_pp']
        assert f'{100*(h/5321-(n-a)/n):.6f}' == r['filter_vs_original_pp']
    assert sum(int(r['matched_cells']) for r in scores) == 24
    print('Gains, losses, net and invalid', [sum(int(r[k]) for r in scores) for k in ('gains','losses','net','invalid')])
    for k in ('accuracy_delta_pp','filter_vs_original_pp'):
        x = [float(r[k]) for r in scores]
        print(k, 'mean/min/max', *(round(f(x), 4) for f in (mean,min,max)))


if __name__ == '__main__':
    verify()
