"""Check public Redux grades from text-free counts or pinned third-party files."""
import argparse
import ast
import csv
import hashlib
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / 'study'
LETTERS = 'ABCD'


def check(ok, where):
    if not ok:
        raise ValueError(f"Public replay mismatch: {where}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def read_table(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def pins():
    return load(HERE / 'public_sources.json')


def sources(cache, fetch):
    def get(pair):
        name, (url, expected) = pair
        dest = cache / name
        check(dest.resolve().is_relative_to(cache.resolve()), name)
        if fetch and not dest.exists():
            check(url.startswith(('https://raw.githubusercontent.com/',
                                  'https://storage.googleapis.com/crfm-helm-public/')), url)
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
        list(pool.map(get, pins()['files'].items()))


def inputs(row, question, options, prefix=''):
    encoded = json.dumps(options, ensure_ascii=False, separators=(',', ':')).encode()
    check(sha(question.encode()) == row[prefix + 'question_sha256'] and
          sha(encoded) == row[prefix + 'ordered_options_sha256'], row['uid'])


def extract(text):
    """EvalScope 1.9.0 English single-letter extraction, including fallback."""
    m = re.search(r'(?i)^ANSWER\s*:\s*([A-Za-z\d ,]+)\s*(?:$|\n|\.)', text, re.M)
    if m is None:
        m = re.search(r'(?i)ANSWER\s*:\s*([A-Za-z\d ,]+)(?:[^\w]|\n|$|\.)', text)
    if m is None:
        return next((v for v in reversed(text) if v.isupper()), '')
    v = m[1].strip().rstrip('.')
    return v if v in set(LETTERS) else ''


def evalscope(folder, subjects):
    cfg = (folder / 'task_config.yaml').read_text(encoding='utf8').splitlines()
    check({'evalscope_version: 1.9.0', 'limit: 6', '    shuffle: false',
           '    shuffle_choices: false', '    dataset_id: AI-ModelScope/mmlu-redux-2.0',
           '    few_shot_num: 0', 'model: ' + folder.name} <= set(cfg), folder)
    report = load(folder / 'mmlu_redux.json')
    stats = {r['name']: r for r in report['metrics'][0]['categories'][0]['subsets']}
    check(stats.keys() == subjects.keys(), folder)
    counts = Counter()
    changed = []
    for subject, group in subjects.items():
        file = folder / (subject + '.jsonl')
        rows = sorted(map(json.loads, file.read_bytes().splitlines()), key=lambda r: r['index'])
        check([r['index'] for r in rows] == list(range(6)), file)
        hits = 0
        for r, item in zip(rows, group[:6]):
            uid = item['uid']
            prompt = r['messages'][0]['content'].split('\n\n', 1)[1]
            question, options = prompt.rsplit('\n\nA) ', 1)
            choices = re.split(r'\n[BCD]\) ', options)
            encoded = json.dumps(choices, ensure_ascii=False, separators=(',', ':')).encode()
            check(sha(question.encode()) == item['question_sha256'] and
                  sha(encoded) == item['evalscope_options_sha256'], uid)
            target = {k for k, bit in zip(LETTERS, item['evalscope_mask']) if bit == '1'}
            check(target == set(r['target']), uid)
            detail = r['sample_score']
            check(detail['sample_metadata']['error_type'] == item['error_type'], uid)
            text = r['messages'][-1]['content'][-1]['text']
            pred = extract(text)
            sc = detail['score']
            check(text == sc['prediction'] and pred == sc['extracted_prediction'], uid)
            grade = int(pred in target)
            check(grade == sc['value']['acc'], uid)
            hits += grade
            original = int(pred == LETTERS[int(item['published_index'])])
            replace = item['policy_group'] == 'single_replacement'
            if replace and grade != original:
                changed.append(uid)
            counts['n'] += 1
            counts['correct'] += grade
            counts['invalid'] += pred not in set(LETTERS)
            counts['restored'] += original if replace else grade
            counts['replacements'] += replace
            if item['policy_group'] != 'rewrite':
                counts['fixed_n'] += 1
                counts['fixed_original'] += original
                counts['fixed_revised'] += grade
        check(stats[subject]['num'] == 6 and round(hits/6, 4) == stats[subject]['score'], subject)
    check(report['num'] == counts['n'] and round(counts['correct']/counts['n'], 4)
          == report['score'], folder)
    return dict(counts, changed=sorted(changed), reported=report['score'])


def helm(cache, subjects):
    archive = read_table(cache / 'redux/all.csv')
    scores = read_table(cache / 'redux/mmlu-redux-2-em_concat_all_subjects_EM_per_error.csv')
    model = 'openai_gpt-4o-2024-05-13'
    counts = Counter()
    author_ok = []
    for s, items in subjects.items():
        by_subject = []
        path = cache / 'helm' / s
        state = load(path / 'scenario_state.json')
        check(state['adapter_spec'] == load(path / 'run_spec.json')['adapter_spec'] and
              state['adapter_spec']['model'].replace('/', '_') == model, s)
        stats = {t['instance_id']: t['stats'] for t in load(path / 'per_instance_stats.json')}
        records = state['request_states']
        check(len(stats) == len(records), s)
        grades = []
        for r in records:
            instance = r['instance']
            score, = [x['mean'] for x in stats[instance['id']]
                      if x['name'] == dict(name='exact_match', split='test')]
            grades.append(int(score))
        em, = [r['mean'] for r in load(path / 'stats.json')
               if r['name'] == dict(name='exact_match', split='test')]
        check(abs(sum(grades)/len(records) - em) < 1e-12, s)
        for item in items:
            i = int(item['canonical_idx'])
            r = records[i]
            inputs(item, r['instance']['input']['text'],
                   [r['output_mapping'][k] for k in LETTERS], 'canonical_')
            h = archive[counts['n']]
            inputs(item, h['question'], ast.literal_eval(h['choices']))
            pred = h[model]
            check(pred in set(LETTERS) and pred == r['result']['completions'][0]['text']
                  and int(h['groundtruth_answer']) == int(item['published_index']), s)
            hit = int(pred == LETTERS[int(item['published_index'])])
            counts['n'] += 1
            counts['correct'] += hit
            counts['helm_subset'] += grades[i]
            counts['flag_disagreements'] += (h['error_type']=='ok') != (item['error_type']=='ok')
            counts['ok_n'] += item['error_type'] == 'ok'
            counts['ok_correct'] += hit * (item['error_type'] == 'ok')
            counts['author_ok_n'] += h['error_type'] == 'ok'
            if h['error_type'] == 'ok':
                counts['author_ok_correct'] += hit
                by_subject.append(hit)
            if hit != grades[i]:
                refs = r['instance']['references']
                check(item['uid'] == 'high_school_macroeconomics/183' and
                      refs[0]['output'] == refs[3]['output'] and pred == 'A' and
                      all('correct' in refs[j]['tags'] for j in [0,3]), s)
            if item['policy_group'] != 'rewrite':
                revised = int(item['evalscope_mask'][LETTERS.index(pred)])
                counts['fixed_n'] += 1
                counts['fixed_original'] += hit
                counts['gains'] += revised > hit
                counts['losses'] += revised < hit
            if item['normalized_input_mismatch'] == '1':
                check(item['policy_group'] in ('ok','published_flagged'),s)
                counts['mismatch_n'] += 1
                counts['mismatch_correct'] += hit
                counts['mismatch_ok_n'] += item['error_type'] == 'ok'
                counts['mismatch_ok_correct'] += hit * (item['error_type'] == 'ok')
        author_ok.append(sum(by_subject) / len(by_subject))
    observed = [float(r[model+'_correct']) for r in scores
                if r['Subject'] != 'All' and r['Condition'] == 'OK']
    check(len(observed) == 57 and all(abs(a-b) < 1e-12 for a,b in zip(observed, author_ok)), 'OK subjects')
    ok, = [float(r[model+'_correct']) for r in scores if r['Subject']=='All' and r['Condition']=='OK']
    check(abs(sum(author_ok)/57 - ok) < 1e-12, 'OK subject average')
    counts['author_ok_macro'] = ok
    overall, = [float(r[model+'_correct']) for r in scores
                if r['Subject']=='All' and r['Condition']=='Overall']
    check(counts['n'] == len(archive) and abs(counts['correct']/len(archive)-overall)<1e-12, model)
    return dict(counts)


def rebuild(cache):
    subjects = {}
    for row in read_table(STUDY / 'redux_alignment.csv'):
        subjects.setdefault(row['subject'], []).append(row)
    check(len(subjects) == 57 and all([int(r['redux_idx']) for r in items] == list(range(100))
                                     for items in subjects.values()), 'alignment')
    return dict(evalscope={m:evalscope(cache/'evalscope'/m,subjects)
                           for m in ['bonsai','qwen-iq2xxs']},
                helm=helm(cache, subjects))


def verify_public(study_dir=STUDY):
    """Verify the paper-level numerical claims without distributing source responses."""
    record = load(Path(study_dir) / 'public_counts.json')
    rows = read_table(Path(study_dir) / 'redux_alignment.csv')
    group = [r for r in rows if int(r['redux_idx']) < 6]
    ids = sorted(r['uid'] for r in group if r['policy_group'] == 'single_replacement')
    check(len(rows) == 5700 and len(group) == 342 and len(ids) == 5, 'sample')
    check(sum(r['policy_group'] == 'rewrite' for r in group) == 3, 'rewrites')
    for model, total, fixed, invalid in [('bonsai',298,297,5), ('qwen-iq2xxs',294,292,18)]:
        d = record['evalscope'][model]
        check(d['changed'] == ids and d['n'] == 342 and d['replacements'] == 5, model)
        check(d['reported'] == round(total/342, 4) and d['correct'] == total and
              d['restored'] == total-5 and d['invalid'] == invalid, model)
        check(d['fixed_n'] == 339 and d['fixed_revised'] == fixed and
              d['fixed_original'] == fixed-5, model)
    check(sum(r['lm_eval_included']=='1' for r in rows) == 5330, 'filter')
    d = record['helm']
    check(d['correct'] == 4788 and d['n'] == 5700 and d['helm_subset'] == 4789, 'HELM')
    check(d['flag_disagreements']==2 and d['ok_n']==d['author_ok_n']==5330
          and d['correct']-d['ok_correct']==197, 'flags')
    check(d['fixed_original']==4776 and d['fixed_n']==5679 and
          d['gains']==72 and d['losses']==19, 'common set')
    check(d['author_ok_correct'] == 4592 and round(d['author_ok_macro'], 8) == .86153398, 'author OK')
    check((d['mismatch_n'], d['mismatch_correct'], d['mismatch_ok_n'],
           d['mismatch_ok_correct']) == (10, 9, 9, 8), 'mismatches')
    for exclude in (0, 1):
        n = exclude*d['mismatch_n']
        ok = (d['ok_correct']-exclude*d['mismatch_ok_correct'])/(d['ok_n']-exclude*d['mismatch_ok_n'])
        full = (d['correct']-exclude*d['mismatch_correct'])/(d['n']-n)
        check(round(100*(ok-full), 2) == 2.14 and
              round(100*(d['gains']-d['losses'])/(d['fixed_n']-n), 2) == .93, 'effects')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, help='rebuild the public checks from this cache')
    parser.add_argument('--fetch', action='store_true', help='download missing files to --cache')
    args = parser.parse_args()
    if args.fetch and not args.cache:
        parser.error('--fetch requires --cache')
    record = verify_public()
    if args.cache:
        sources(args.cache, args.fetch)
        check(rebuild(args.cache) == record, 'archived responses vs study ledger')
        print('All archived grades and reported scores checked.')
    else:
        print('Offline count checks only. Use --cache for the source replay.')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
