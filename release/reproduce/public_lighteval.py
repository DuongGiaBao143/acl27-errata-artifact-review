"""Check two public Lighteval Redux scores from counts or pinned likelihood caches."""
import argparse
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from public_redux import LETTERS, STUDY, check, inputs, load, read_table, sha

HERE = Path(__file__).resolve().parent
RUNS = {'limopro': 'LIMOPro SFT', 'random-sft': 'Random SFT'}
PUBLISHED = {'limopro': 0.4404, 'random-sft': 0.2356}


def sources(cache, fetch):
    def get(pair):
        name, (url, expected) = pair
        dest = cache / name
        check(dest.resolve().is_relative_to(cache.resolve()), name)
        if fetch and not dest.exists():
            check(url.startswith('https://huggingface.co/'), url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            for attempt in range(3):
                try:
                    with urlopen(url, timeout=90) as f:
                        data = f.read()
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            check(sha(data) == expected, name)
            dest.write_bytes(data)
        check(sha(dest.read_bytes()) == expected, name)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(get, load(HERE / 'public_lighteval_sources.json')['files'].items()))


def parse(prompt, subject):
    """Recover the question and ordered choices from a cached prompt."""
    head = ('The following are multiple choice questions (with answers) about '
            f"{subject.replace('_', ' ')}.\n\n")
    check(prompt.count(head) == 1, subject)
    body = prompt.split(head)[1].rsplit('\nAnswer:', 1)[0]
    options = []
    for letter in reversed(LETTERS):
        body, option = body.rsplit(f'\n{letter}. ', 1)
        options.insert(0, option)
    return body, options


def leading_space(row, question, options):
    """Match the prompt to the ledger. Prompt assembly strips whitespace before the question."""
    for space in ('', ' ', '\n', '  ', '\n\n', '\t', ' \n', '\n '):
        if sha((space + question).encode()) == row['question_sha256']:
            inputs(row, space + question, options)
            return space
    raise ValueError(f"Public replay mismatch: {row['uid']}")


def first_max(values):
    return max(range(len(values)), key=values.__getitem__)


def replay(folder, rows):
    import pyarrow.parquet as pq
    counts = Counter()
    records = {}
    for row in rows:
        subject, i = row['subject'], int(row['redux_idx'])
        if subject not in records:
            table = pq.read_table(folder / f'{subject}.parquet').to_pylist()
            records[subject] = {int(r['sample_id']): r['sample'] for r in table}
            check(len(table) == 100 and set(records[subject]) == set(range(100)), subject)
        sample = records[subject][i]
        counts['stripped_space'] += leading_space(row, *parse(sample['input'], subject)) != ''
        values = sample['logprobs']
        check(len(values) == 4, row['uid'])
        pick = first_max(values)
        old, new = (int(row[k][pick]) for k in ('lighteval_mask', 'evalscope_mask'))
        check(old == int(pick == int(row['published_index'])), row['uid'])
        counts['n'] += 1
        counts['original'] += old
        counts['ties'] += values.count(max(values)) > 1
        counts['choice_' + LETTERS[pick]] += 1
        if row['lm_eval_included'] == '1':
            counts['filtered_n'] += 1
            counts['filtered_original'] += old
        group = row['policy_group']
        if group == 'rewrite':
            continue
        counts['fixed_n'] += 1
        counts['fixed_original'] += old
        counts['gains'] += new > old
        counts['losses'] += new < old
        if group in ('single_replacement', 'multiple'):
            name = group.split('_')[0]
            counts[name + '_n'] += 1
            counts[name + '_original'] += old
            counts[name + '_revised'] += new
        else:
            check(old == new, row['uid'])
        counts['mismatch_n'] += int(row['normalized_input_mismatch'])
        counts['mismatch_original'] += old * int(row['normalized_input_mismatch'])
    return dict(sorted(counts.items()))


def rebuild(cache):
    rows = read_table(STUDY / 'redux_alignment.csv')
    card = (cache / 'limopro/README.md').read_text(encoding='utf-8')
    line, = [x for x in card.splitlines() if x.startswith('| MMLU (Acc)')]
    published = [float(x) for x in re.findall(r'0\.\d+', line)]
    check(published[1:] == [PUBLISHED['random-sft'], PUBLISHED['limopro']], 'model card')
    return {run: dict(replay(cache / run, rows), published=PUBLISHED[run], label=RUNS[run])
            for run in RUNS}


def verify_lighteval(study_dir=STUDY):
    """Check the supplied counts and return the effects stated in the paper."""
    record = load(Path(study_dir) / 'public_lighteval.json')
    rows = read_table(Path(study_dir) / 'redux_alignment.csv')
    groups = Counter(r['policy_group'] for r in rows)
    check(set(record) == set(RUNS), 'runs')
    out = {}
    for run, d in record.items():
        check(d['n'] == len(rows) == 5700 and d['filtered_n'] == groups['ok'] == 5330, run)
        check(d['fixed_n'] == 5700 - groups['rewrite'] == 5679, run)
        check((d['single_n'], d['multiple_n']) == (groups['single_replacement'], groups['multiple'])
              == (100, 30), run)
        check(sum(d['choice_' + x] for x in LETTERS) == 5700, run)
        check(d['published'] == PUBLISHED[run] == round(d['original'] / 5700, 4), run)
        net = d['gains'] - d['losses']
        single = d['single_revised'] - d['single_original']
        check(net == single + d['multiple_revised'] - d['multiple_original'], run)
        out[run] = dict(d, target_pp=round(100 * net / 5679, 4),
                        key_only_pp=round(100 * single / 5679, 4),
                        filter_pp=round(100 * (d['filtered_original'] / 5330 - d['original'] / 5700), 4))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, help='rebuild the counts from this cache')
    parser.add_argument('--fetch', action='store_true', help='download missing files to --cache')
    args = parser.parse_args()
    if args.fetch and not args.cache:
        parser.error('--fetch requires --cache')
    report = verify_lighteval()
    if args.cache:
        sources(args.cache, args.fetch)
        check(rebuild(args.cache) == load(STUDY / 'public_lighteval.json'), 'caches vs study ledger')
        print('All cached prompts, choices and published scores checked.')
    else:
        print('Offline count checks only. Use --cache for the source replay.')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
