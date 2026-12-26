"""Field-level intervention on pinned Redux snapshots. Never edit the source."""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
INPUT = HERE.parents[1]/'study'
ARMS = ('source','roundtrip','answer','correct_answer','null')
TASKS = ('lighteval','evalscope')
GROUPS = ('single_replacement','multiple')
ABC = 'ABCD'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def signature(obj):
    return digest(json.dumps(obj, ensure_ascii=False, separators=(',',':')).encode())


def read(path):
    return json.loads(path.read_bytes())


def alignment():
    with (INPUT/'redux_alignment.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    result = {(r['subject'],int(r['redux_idx'])):r for r in rows}
    assert len(rows)==len(result)==len({r['uid'] for r in rows})==5700
    assert Counter(r['policy_group'] for r in rows)==dict(ok=5330,published_flagged=219,
                                                        single_replacement=100,multiple=30,rewrite=21)
    return result


def bits(indices):
    return ''.join(str(int(i in indices)) for i in range(4))


def intervene(row, arm):
    """Return the one raw edit and the predicted pair of masks."""
    assert arm in ARMS
    light, scope = row['lighteval_mask'], row['evalscope_mask']
    if row['policy_group'] not in GROUPS or arm in ('source','roundtrip'):
        return {}, (light,scope)
    old = int(row['published_index'])
    assert light==bits([old])
    if arm=='null':
        return {'correct_answer':None}, (light,light)
    if row['policy_group']=='single_replacement':
        assert scope.count('1')==1 and scope[old]=='0'
        replacement, other = [i for i in range(4) if i!=old and scope[i]=='0']
        new_set = [replacement]
    else:
        assert scope[old]=='1' and scope.count('1')>=2
        other = (old+1)%4
        new_set = next(sorted([old,i]) for i in range(4) if i!=old and bits([old,i])!=scope)
    if arm=='answer':
        return {'answer':other}, (bits([other]),scope)
    return {'correct_answer':','.join(map(str,new_set))}, (light,bits(new_set))


def source_files(folder):
    entries = next(d['files'] for d in read(HERE.parent/'redux_sources.json')['datasets'] if d['name']=='redux')
    assert len(entries)==58
    for entry in entries:
        file = folder/entry['path']
        assert digest(file.read_bytes())==entry['sha256'], file
        yield Path(entry['path'])


def physical_edit(record, edit):
    # Arrow stores integral indices in three different physical types.
    # The registered loader reads all 57 correction columns as strings.
    if 'correct_answer' in edit and edit['correct_answer'] is not None:
        value = record['correct_answer']
        if type(value) in (float,int):
            return {'correct_answer':type(value)(edit['correct_answer'])}
    return edit


def cast_rows(table):
    import pyarrow as pa
    index = table.schema.get_field_index('correct_answer')
    return table.set_column(index,'correct_answer',table.column(index).cast(pa.string())).to_pylist()


def prepare(src, scratch):
    import pyarrow as pa
    index = alignment()
    counts = Counter()
    for rel in source_files(src):
        for arm in ARMS:
            dest = scratch/arm/rel
            dest.parent.mkdir(exist_ok=True,parents=True)
            if arm=='source' or rel.name=='README.md':
                shutil.copyfile(src/rel,dest)
                assert dest.read_bytes()==(src/rel).read_bytes()
                continue
            table = pa.ipc.open_stream(src/rel).read_all()
            records = table.to_pylist()
            assert len(records)==100
            for i, record in enumerate(records):
                ref = index[rel.parent.name,i]
                assert int(record['answer'])==int(ref['published_index'])
                assert record['error_type']==ref['error_type']
                assert digest(record['question'].encode())==ref['question_sha256']
                assert signature(record['choices'])==ref['ordered_options_sha256']
                diff,_ = intervene(ref, arm)
                diff = physical_edit(record,diff)
                if diff:
                    key, = diff
                    assert record[key]!=diff[key], ref['uid']
                    record.update(diff)
                    counts[arm]+=1
            new = pa.Table.from_pylist(records,schema=table.schema)
            with dest.open('wb') as f, pa.ipc.new_stream(f,table.schema) as stream:
                stream.write_table(new)
            assert pa.ipc.open_stream(dest).read_all().to_pylist()==records
    assert counts==dict(answer=130,correct_answer=130,null=130)
    print('58 hashes verified, changed rows',dict(counts))


def observed(record, prompt, grades, choices):
    assert isinstance(prompt,str) and prompt
    return dict(question=digest(record['question'].encode()),options=signature(record['choices']),
                answer=int(record['answer']),correction=signature(record['correct_answer']),
                error=record['error_type'],prompt=digest(prompt.encode()),rendered=signature(choices),
                mask=''.join(map(str,grades)))


def light(folder, public):
    from lighteval.tasks.tasks.mmlu_redux import TASKS_TABLE
    from lighteval.tasks.lighteval_task import LightevalTask
    from lighteval.models.model_output import ModelResponse
    from lighteval.metrics.utils.metric_utils import Metric
    for cfg in TASKS_TABLE:
        task = LightevalTask(cfg)
        task.dataset_path = str(folder.resolve())
        task.dataset = task.download_dataset_worker(task)
        records = list(task.dataset['test'])
        docs = task.eval_docs()
        assert len(records)==len(docs)==100
        for i,(record,doc) in enumerate(zip(records,docs)):
            grades = []
            for c in ABC:
                response = ModelResponse(text=[c],logprobs=[0.0 if c==x else -10.0 for x in ABC])
                values = {}
                for metric in task.metrics:
                    values.update(metric.compute_sample(doc=doc,model_response=response))
                assert len(values)==2 and len(set(values.values()))==1 and set(values.values())<={0,1}
                grades.append(int(next(iter(values.values()))))
            assert list(doc.choices)==list(ABC)
            yield (cfg.hf_subset,i),observed(record,doc.query,grades,record['choices'])


def scope(folder, public):
    from evalscope import TaskConfig
    from evalscope.api.registry import get_benchmark, get_metric
    from evalscope.api.dataset import hub
    from evalscope.api.evaluator import TaskState
    from evalscope.api.model import ModelOutput
    real_lookup = hub._try_modelscope_cached_snapshot
    def lookup(repo, revision=None):
        if repo=='AI-ModelScope/mmlu-redux-2.0' and revision is None:
            return str(folder.resolve())
        return real_lookup(repo,revision)
    hub._try_modelscope_cached_snapshot = lookup
    adapter = get_benchmark('mmlu_redux',TaskConfig(datasets=['mmlu_redux']))
    get_metric('acc')
    snapshots = []
    convert = adapter.record_to_sample
    def capture(record):
        snapshot = {**record,'choices':list(record['choices'])}
        sample = convert(record)
        snapshots.append((snapshot,sample))
        return sample
    adapter.record_to_sample = capture
    subsets = adapter.load_dataset()
    pos = 0
    for subject,dataset in subsets.items():
        samples = list(dataset)
        assert len(samples)==100
        for i,sample in enumerate(samples):
            record,converted = snapshots[pos]
            pos+=1
            assert sample is converted
            assert len(sample.input)==1 and sample.input[0].role=='user'
            def score(text):
                state = TaskState(model='field-test',sample=sample,completed=True)
                state.output = ModelOutput.from_content('field-test',text)
                letter = adapter.filter_prediction(text,state)
                result = adapter.match_score(text,letter,sample.target,state)
                assert result.status.is_usable and set(result.value) in ({'acc'},{'accuracy'})
                value, = result.value.values()
                assert value in (0,1)
                return letter,int(value)
            grades = []
            for c in ABC:
                letter,grade = score('ANSWER: '+c)
                assert letter==c
                grades.append(grade)
            row = observed(record,sample.input[0].content,grades,sample.choices)
            if i<6:
                row['public'] = {}
                for model in ('bonsai',):
                    saved = public.pop((model,subject,i))
                    response = saved['messages'][-1]['content'][-1]['text']
                    extracted,value = score(response)
                    logged = saved['sample_score']['score']
                    assert logged['prediction']==response
                    row['public'][model]=dict(observed=value,logged=int(logged['value']['acc']),
                        extracted=extracted,saved=logged['extracted_prediction'])
            yield (subject,i),row
    assert pos==len(snapshots)==5700 and not public


def public_rows(cache):
    rows = {}
    for name,(_,expected) in read(HERE.parent/'public_sources.json')['files'].items():
        if not name.startswith('evalscope/bonsai/'):
            continue
        file = cache/name
        data = file.read_bytes()
        assert digest(data)==expected, name
        if file.suffix=='.jsonl':
            for line in data.splitlines():
                item = json.loads(line)
                key = file.parent.name,file.stem,item['index']
                assert key not in rows
                rows[key] = item
    assert len(rows)==342
    return rows


def collect(task,arm,scratch,out,cache):
    import pyarrow as pa
    pins = read(INPUT/'native_grading_summary.json')['functions'][task]
    print(task,pins['revision'],arm,flush=True)
    refs = alignment()
    folder = scratch/arm
    public = public_rows(cache) if task=='evalscope' else {}
    results = {}
    raw = {}
    for key,row in (light if task=='lighteval' else scope)(folder,public):
        ref = refs.pop(key)
        uid = ref['uid']
        if key[0] not in raw:
            file, = (folder/key[0]).glob('*.arrow')
            raw[key[0]] = cast_rows(pa.ipc.open_stream(file).read_all())
        actual = raw[key[0]][key[1]]
        assert (row['question'],row['options'],row['error']) == (
            ref['question_sha256'],ref['ordered_options_sha256'],ref['error_type']),uid
        assert row['answer']==int(actual['answer']) and row['correction']==signature(actual['correct_answer']),uid
        assert row['rendered']==ref['evalscope_options_sha256' if task=='evalscope' else 'ordered_options_sha256'],uid
        if arm=='source':
            assert row['correction']==ref['correction_sha256'],uid
            assert row['mask']==ref[task+'_mask'],(uid,row)
        results[uid] = row
    assert not refs and len(results)==5700
    for module,expected in pins['executed_source_sha256'].items():
        assert digest(Path(sys.modules[module].__file__).read_bytes())==expected,module
    (out/f'{task}-{arm}.json').write_text(json.dumps(results)+'\n')
    print(task,arm,len(results),'rows verified',len(results)*4,'native choices')


if __name__=='__main__':
    assert __debug__, 'Run without -O'
    if sys.argv[1]=='prepare':
        prepare(*map(Path,sys.argv[2:]))
    else:
        collect(*sys.argv[1:3],*map(Path,sys.argv[3:]))
