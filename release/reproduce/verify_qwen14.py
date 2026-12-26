"""Offline Qwen2.5-14B-Instruct contrasts from binary grades on Redux."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / 'study'
COLUMNS = ('uid', 'light_original', 'lm_original', 'scope_revised', 'light_revised', 'scope_original')
LEDGER_SHA256 = 'e903459a5fbb36fca2028121e3137d3cab7a25018341938118c3929c27391eb9'


def require(condition, where):
    if not condition:
        raise ValueError(f'Qwen14 grade check failed at {where}')


def keyed(path):
    with path.open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    result = {r['uid']: r for r in rows}
    require(len(result) == len(rows) == 5700, path.name)
    return result


def paired(rows, prefix):
    old, new = prefix+'_original', prefix+'_revised'
    before = sum(r[old] for r in rows)
    after = sum(r[new] for r in rows)
    gains = sum(r[old] < r[new] for r in rows)
    losses = sum(r[old] > r[new] for r in rows)
    require(after-before == gains-losses, prefix)
    return dict(n=len(rows), original=before, revised=after, gains=gains,
                losses=losses, delta_pp=100*(after-before)/len(rows))


def verify_qwen14(study=STUDY):
    study = Path(study)
    path = study/'qwen14_grades.csv'
    grades = keyed(path)
    refs = keyed(study/'redux_alignment.csv')
    require(grades.keys() == refs.keys(), 'UID coverage')
    stable, kept, common = [], [], []
    for uid, r in grades.items():
        item = refs[uid]
        retain = item['lm_eval_included'] == '1'
        aligned = item['rewritten_options'] == item['normalized_input_mismatch'] == '0'
        require(tuple(r) == COLUMNS, 'header')
        for col in COLUMNS[1:]:
            present = retain if col == 'lm_original' else aligned if col in COLUMNS[4:] else True
            require(r[col] in (('0', '1') if present else ('',)), (uid, col))
            if present:
                r[col] = int(r[col])
        if retain:
            require(item['lm_eval_mask'] == item['lighteval_mask'], uid)
            kept.append(r)
        if aligned:
            stable.append(r)
            if retain:
                common.append(r)
            # Each pair of binary grades must be attainable with one fixed letter.
            possible = set(zip(map(int, item['lighteval_mask']), map(int, item['evalscope_mask'])))
            for key in ('light', 'scope'):
                require((r[key+'_original'], r[key+'_revised']) in possible, (uid, key))
    require((len(stable), len(kept), len(common)) == (5669, 5330, 5321), 'denominators')
    overall = [sum(r['light_original'] for r in grades.values()),
               sum(r['lm_original'] for r in kept),
               sum(r['scope_revised'] for r in grades.values())]
    shared = [sum(r[k] for r in common) for k in COLUMNS[1:4]]
    filtered = sum(r['light_original'] for r in kept)
    require(overall == [4564, 4324, 4457] and shared == [4375, 4316, 4209], 'native totals')
    require(filtered == 4384, 'filter')
    table = {name: paired(stable, name) for name in ('light','scope')}
    for name, expected in [('light',(4539,4599,75,15)), ('scope',(4373,4431,76,18))]:
        row = table[name]
        require(tuple(row[k] for k in ('original','revised','gains','losses')) == expected, name)
        for group, n in [('single_replacement',100), ('multiple',30)]:
            subset = [r for r in stable if refs[r['uid']]['policy_group'] == group]
            require(len(subset) == n, group)
            row[group] = paired(subset, name)
    delta = {k: table['scope'][k] - table['light'][k] for k in ('original','revised')}
    net = table['scope']['revised'] - table['light']['original']
    require(delta == {'original':-166, 'revised':-168} and net == -108, 'two paths')
    require(hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            == LEDGER_SHA256, 'ledger identity')
    return dict(task_order=['lighteval','lm_eval','evalscope'], native_correct=overall,
                native_n=[5700,5330,5700], common_n=len(common), common_correct=shared,
                filtered_light_correct=filtered, filter_pp=100*(filtered/5330-overall[0]/5700),
                retained_input_pp=100*(overall[1]-filtered)/5330,
                paired=table, input_delta_correct=delta, net_correct=net)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, default=STUDY)
    print(json.dumps(verify_qwen14(parser.parse_args().study_dir),indent=2))
