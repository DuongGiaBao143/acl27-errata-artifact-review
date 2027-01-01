"""Replay Table 38 from the linked public files. Never run upstream code."""
import argparse
import csv
import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REV = '51e24eca9c241f6c31b1e4c63c14c3753e48949f'
BASE = f'https://raw.githubusercontent.com/liyu2195/taught-alike-graded-alike/{REV}/work/story/'
# Error percentages printed to one decimal, in Table 38 order.
TABLE = {
    'haiku': ('10.2', '9.3'), 'sonnet': ('6.8', '5.9'),
    'opus': ('4.3', '3.4'), 'fable': ('3.1', '2.5'),
    'g_carbon': ('4.9', '4.1'), 'g_argon': ('5.0', '4.0'),
    'g_hydrogen': ('4.7', '3.8'), 'g_flash38': ('5.1', '4.3'),
    'o_astra': ('4.8', '3.8'), 'o_sol': ('5.0', '4.1'),
    'o_terra': ('6.1', '5.4'), 'o_luna': ('13.7', '12.9'),
}


def parse(text):
    letters = re.findall(r'\b[ABCD]\b', text or '')
    return 'ABCD'.index(letters[-1]) if letters else -1


def check_alignment(path, items):
    """Match subject, question and ordered choices without relying on a common index."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        ledger = list(csv.DictReader(f))
    assert len(ledger) == 5700
    def sha(s):
        return hashlib.sha256(s.encode()).hexdigest()
    def mask(i):
        return '0' * i + '1' + '0' * (3-i)
    observed = Counter((r['subject'], sha(r['question']),
                        sha(json.dumps(r['choices'], ensure_ascii=False, separators=(',', ':'))),
                        r['error_type'], mask(r['key']), mask(r['corrected'])) for r in items)
    local = Counter((x['subject'], x['question_sha256'], x['ordered_options_sha256'],
                     x['error_type'], x['lighteval_mask'], x['evalscope_mask']) for x in ledger)
    assert not (observed - local)
    assert all(int(x['lm_eval_included']) == int(x['error_type']=='ok') for x in ledger)
    assert all(x['lm_eval_mask'] == x['lighteval_mask'] for x in ledger if x['error_type']=='ok')
    assert all(x['lighteval_included'] == x['evalscope_included'] == '1' for x in ledger)
    multiplicities = Counter(k[:3] for k in observed.elements())
    assert Counter(multiplicities.values()) == {1:5380, 2:13}
    assert all(sum(1 for k in observed if k[:3] == m) == 1 for m,v in multiplicities.items() if v > 1)
    null = sha('null')
    def keep_draft(row):
        return row['error_type'] not in ('expert','no_correct_answer')
    def keep_latent(row):
        return row['error_type'] != 'no_correct_answer' and not (
            row['error_type'] == 'wrong_groundtruth' and row['correction_sha256'] == null)
    counts = Counter((keep_draft(r), keep_latent(r)) for r in ledger)
    assert counts == {(True,True):5627, (False,True):32, (True,False):5, (False,False):36}
    print('Policy membership on the local release (Draft-KV, LatentCommBench):', dict(counts))
    print('Verified 5406 rows as a multiset including 13 repeated inputs.')


def replay(cache, download, alignment=None):
    hashes = {}
    expected = json.loads((ROOT / 'inputs.json').read_text()) if (ROOT / 'inputs.json').exists() else {}

    def records(path):
        local = cache / ('raw16_' + Path(path).name)
        if not local.exists() and download:
            cache.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(BASE + path, timeout=60) as response:
                payload = response.read()
            if hashlib.sha256(payload).hexdigest() != expected[path]:
                raise ValueError('Unexpected download: ' + path)
            local.write_bytes(payload)
        data = local.read_bytes()
        hashes[path] = hashlib.sha256(data).hexdigest()
        if expected and expected.get(path) != hashes[path]:
            raise ValueError('Unexpected input: ' + path)
        return [json.loads(line) for line in data.splitlines()]

    items = records('mmlu_items_S.jsonl')
    if alignment:
        check_alignment(alignment, items)
    keys = {'m' + str(x['n']): (x['key'], x['corrected']) for x in items}
    n = len(keys)
    assert n == len(items) == 5406
    assert all(0 <= a <= 3 and 0 <= b <= 3 for a, b in keys.values())
    assert sum(a != b for a, b in keys.values()) == 85
    assert all((x['key'] != x['corrected']) == (x['error_type'] == 'wrong_groundtruth') for x in items)

    def answers(stem):
        rows = records('frontier/' + stem + '.jsonl')
        parsed = {r['custom_id']: parse(r.get('text')) for r in rows}
        assert len(rows) == len(parsed) and parsed.keys() <= keys.keys()
        return parsed

    results = []
    for model, (old_pct, new_pct) in TABLE.items():
        pred = answers(model)
        assert pred.keys() == keys.keys()
        if model in ('haiku', 'sonnet', 'opus', 'fable'):
            pred.update({k: v for k, v in answers(model + '_r').items() if v != -1})
        # Keep the same parsed predictions under both keys. Invalid outputs are wrong.
        old = {k for k, (a, b) in keys.items() if pred[k] == a}
        new = {k for k, (a, b) in keys.items() if pred[k] == b}
        errors = n - len(old), n - len(new)
        retained = {k for k, (a,b) in keys.items() if a == b}
        assert len(retained) == 5321
        hits = len(old & retained)
        assert old & retained == new & retained
        match = [f'{100 * value / n:.1f}' == printed
                 for value, printed in zip(errors, (old_pct, new_pct))]
        results.append(dict(model=model, n=n, invalid=list(pred.values()).count(-1),
                            printed_original_error_pct=old_pct, printed_corrected_error_pct=new_pct,
                            original_errors=errors[0], corrected_errors=errors[1],
                            matched_cells=sum(match), gains=len(new-old), losses=len(old-new),
                            net=len(new)-len(old), accuracy_delta_pp=f'{100*(len(new)-len(old))/n:.6f}',
                            ok_n=len(retained), ok_hits=hits,
                            filter_vs_original_pp=f'{100*(hits/len(retained)-len(old)/n):.6f}'))
    return hashes, results


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path, help='Private data directory outside the release')
    ap.add_argument('--alignment', type=Path, help='Optional path to release/study/redux_alignment.csv')
    ap.add_argument('--download', action='store_true', help='Download missing files from the pinned revision')
    args = ap.parse_args()
    if not __debug__:
        raise RuntimeError('Run Python without -O')
    hashes, rows = replay(args.cache, args.download, args.alignment)
    assert hashes == json.loads((ROOT / 'inputs.json').read_text())
    with (ROOT / 'table38.csv').open(encoding='utf-8-sig', newline='') as f:
        assert list(csv.DictReader(f)) == [{k: str(v) for k, v in r.items()} for r in rows]
    print('Matched error-rate cells:', sum(r['matched_cells'] for r in rows), '/ 24')
