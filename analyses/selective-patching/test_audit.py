"""Unit and private packet checks. Synthetic responses never go to the real inbox."""
import io, json, shutil, tempfile, unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from build import *
import intake as x


class TestSelection(unittest.TestCase):
    def test_decisions(self):
        edit=(0,'B','D')
        s={'subject':'logic','old':'B','new':'D'}
        target=('logic','Q',list('abcd'),'B')
        self.assertEqual(decide(edit,edit,s,target),('AUTO','agree'))
        self.assertEqual(decide(edit,(1,'B','D'),s,target)[1],'different_target')
        self.assertEqual(decide(edit,(0,'B','A'),s,target)[1],'different_key')
        self.assertEqual(decide(None,None,s,target)[0],'SKIP')
        self.assertEqual(decide(None,edit,s,target)[0],'REVIEW')
        self.assertEqual(decide(edit,edit,s,('logic','Q',['a',' A ','c','d'],'B'))[1],'choices')
        self.assertEqual(decide((0,'B','DROP'),(0,'B','DROP'),dict(s,new='DROP'),target)[0],'AUTO')

    def test_diff(self):
        df=pd.DataFrame({'answer':['A','B'],'text':['one','two']})
        replay(df,[(0,'A','DROP'),(1,'B','D')])
        self.assertEqual(list(df.answer),['A','B'])
        with self.assertRaises(AssertionError):replay(df,[(0,'A','DROP'),(0,'A','B')])
        with self.assertRaises(AssertionError):replay(df,[(0,'B','C')])

    def test_ratings(self):
        k=dict(source_key='A',target_key='A',proposed='D')
        a=dict(same='SAME',**dict(zip(ABC,ABC)))
        c=dict(apply='APPLY',issue='OK')
        self.assertEqual(x.pair_status(k,a,a,c,c),('support',True,True))
        self.assertEqual(x.pair_status(k,a,dict(a,A='NONE'),c,c)[0],'open')
        self.assertEqual(x.pair_status(k,dict(same='CHANGED'),dict(same='CHANGED'),c,c)[0],'adverse')
        self.assertEqual(x.pair_status(k,a,a,c,dict(apply='REJECT',issue='KEY'))[0],'open')
        self.assertEqual(x.lower(2137,150,150),2097/2137)
        self.assertEqual(x.lower(14,14,9),9/14)
        self.assertEqual(x.lower(14,5,0),0)

    @unittest.skipUnless((x.HOME/'manifest.csv').exists(),'Generate private packets first')
    def test_packets(self):
        manifest=x.csvrows(x.HOME/'manifest.csv')
        keys=x.csvrows(x.HOME/'key.csv')
        self.assertEqual(len(manifest),42)
        self.assertEqual(len({k['blind'] for k in keys}),920)
        for r in manifest:
            p=x.HOME.parent/r['file']
            self.assertEqual(digest(p.read_bytes()),r['sha256'])
            data=json.loads(p.read_text(encoding='utf8').split('id="packet">')[1].split('</script>')[0])
            self.assertEqual(set(i['id'] for i in data['items']),{k['blind'] for k in keys if k['code']==r['code']})
            for i in data['items']:
                self.assertEqual(set(i),{'T1':{'id','en','target'},'T2':{'id','en','target','proposal','vn'},'K':{'id','en','subject'}}[r['phase']])
                self.assertEqual(len(i['en'][1]),4)
                if 'target' in i:self.assertEqual(len(i['target'][1]),4)

    @unittest.skipUnless((x.HOME/'manifest.csv').exists(),'Generate private packets first')
    def test_intake(self):
        with tempfile.TemporaryDirectory() as folder,redirect_stdout(io.StringIO()):
            h=Path(folder)
            for name in ('inbox','locked','reports'):(h/name).mkdir()
            for name in ('manifest.csv','key.csv','freeze.json'):shutil.copyfile(x.HOME/name,h/name)
            keys=x.csvrows(h/'key.csv')
            def add(phase):
                for r in x.csvrows(h/'manifest.csv'):
                    if r['phase']!=phase:continue
                    a={'K':dict(answer='UNSURE'),'T1':dict(same='SAME',**dict(zip(ABC,ABC))),
                       'T2':dict(apply='APPLY',issue='OK')}[phase]
                    d=dict(code=r['code'],version=r['version'],consent=True,time='2026-12-14T00:00:00Z',kind='FINAL',
                        answers={k['blind']:dict(a,reason='synthetic') for k in keys if k['code']==r['code']})
                    (h/'inbox'/(d['code']+'.json')).write_text(json.dumps(d))
            add('T2')
            with self.assertRaises(SystemExit):x.collect(h)
            self.assertFalse(any((h/'locked').iterdir()))
            for p in (h/'inbox').glob('*.json'):p.rename(h/p.name)
            add('T1')
            self.assertEqual(x.collect(h),16)
            self.assertFalse((h/'reports/estimates.csv').exists())
            add('T2')
            add('K')
            self.assertEqual(x.collect(h),42)
            self.assertEqual(x.collect(h),42)
            self.assertEqual(len(x.csvrows(h/'reports/initial_w2.csv')),210)
            self.assertEqual(len(x.csvrows(h/'reports/needs_review_w5.csv')),40)
            self.assertEqual(len(x.csvrows(h/'reports/estimates.csv')),24)
            first=next((h/'inbox').glob('*.json'))
            first.write_text(first.read_text().replace('synthetic','resubmitted'))
            with self.assertRaises(SystemExit):x.collect(h)
            self.assertEqual(len(list((h/'locked').glob('*.json'))),42)


if __name__=='__main__':
    unittest.main()
