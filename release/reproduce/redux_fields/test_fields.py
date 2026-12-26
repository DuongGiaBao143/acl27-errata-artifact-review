"""Deterministic checks. Synthetic signatures do not count as native results."""
import unittest
import itertools
from fields import ABC, ARMS, bits, intervene, physical_edit, signature
from compare import compare, check_public



def single(a,b):
    return dict(policy_group='single_replacement',published_index=str(a),
                lighteval_mask=bits([a]),evalscope_mask=bits([b]),uid='toy')


class Tests(unittest.TestCase):
    def test_all_singles(self):
        for a,b in itertools.permutations(range(4),2):
            r=single(a,b)
            change,new=intervene(r,'answer')
            edit,pred=intervene(r,'correct_answer')
            self.assertEqual({a,b,change['answer'],int(edit['correct_answer'])},set(range(4)))
            self.assertEqual(new[1],bits([b]))
            self.assertEqual(pred[0],bits([a]))
            self.assertEqual(intervene(r,'null'),({'correct_answer':None},(bits([a]),bits([a]))))
            for t in (str,float,int):
                value=physical_edit({'correct_answer':t(b)},edit)['correct_answer']
                self.assertIs(type(value),t)
                self.assertEqual(int(value),int(edit['correct_answer']))

    def test_multi(self):
        for a in range(4):
            for n in (2,3,4):
                for ids in itertools.combinations(range(4),n):
                    if a not in ids:
                        continue
                    r=dict(single(a,0),policy_group='multiple',evalscope_mask=bits(ids))
                    diff,(l,s)=intervene(r,'correct_answer')
                    self.assertEqual(l,bits([a]))
                    self.assertNotEqual(s,bits(ids))
                    self.assertEqual(s[a],'1')
                    self.assertEqual(s,bits(list(map(int,diff['correct_answer'].split(',')))))

    def test_sham_and_controls(self):
        for arm in ARMS:
            r=dict(single(1,2),policy_group='ok',evalscope_mask='0100')
            self.assertEqual(intervene(r,arm),({},('0100','0100')))
        for arm in ARMS[:2]:
            self.assertEqual(intervene(single(1,2),arm),({},('0100','0010')))

    def test_negative_controls(self):
        r=single(0,1)
        base=dict(mask='0100',answer=0,correction=signature('1'),question='q',options='a',
                  rendered='a',error='wrong_groundtruth',prompt='p')
        wrong=dict(base,correction=signature('2'),prompt='other')
        result=compare('evalscope',r,base,wrong,'correct_answer')
        self.assertEqual((result['unexpected'],result['prompt_changed']),(1,1))
        with self.assertRaises(AssertionError):
            compare('evalscope',r,base,base,'correct_answer')

    def test_public(self):
        src=dict(public={'example':dict(observed=1,logged=1,extracted='B',saved='B')})
        new=dict(public={'example':dict(observed=0,logged=1,extracted='B',saved='B')})
        result={}
        check_public(single(0,1),src,new,'null',result)
        self.assertEqual(result['example']['single_replacement']['loss'],1)
        new['public']['example']['extracted']='A'
        with self.assertRaises(AssertionError):
            check_public(single(0,1),src,new,'null',{})

if __name__=='__main__':
    unittest.main()
