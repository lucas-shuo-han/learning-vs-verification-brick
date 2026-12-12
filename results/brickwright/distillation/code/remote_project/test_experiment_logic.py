import json,unittest
from experiment_logic import RepeatGuard,choose_works,canonical_action,normalize_target,rank_metrics

def call(code,id='random'):
    return {'id':id,'function':{'name':'explore','arguments':json.dumps({'code':code})}}

class LogicTests(unittest.TestCase):
    def test_three_consecutive_actions_ignore_ids(self):
        g=RepeatGuard(3)
        self.assertFalse(g.observe([call('a','1')],''))
        self.assertFalse(g.observe([call('a','2')],''))
        self.assertTrue(g.observe([call('a','3')],''))
    def test_change_resets_and_disabled_never_stops(self):
        g=RepeatGuard(3)
        for code in ['a','a','b','a','a']:self.assertFalse(g.observe([call(code)],''))
        disabled=RepeatGuard(0)
        for _ in range(10):self.assertFalse(disabled.observe([call('a')],''))
    def test_instances_isolated_and_json_order_normalized(self):
        a=[{'id':'1','function':{'name':'x','arguments':'{"b":2,"a":1}'}}]
        b=[{'id':'2','function':{'name':'x','arguments':{'a':1,'b':2}}}]
        self.assertEqual(canonical_action(a,''),canonical_action(b,''))
        self.assertFalse(RepeatGuard(3).observe(a,''))
    def test_code_whitespace_is_not_discarded(self):
        self.assertNotEqual(canonical_action([call('a\n')],''),canonical_action([call('a')],''))
    def test_empty_response_is_not_an_action_loop(self):
        g=RepeatGuard(3)
        for _ in range(3):self.assertFalse(g.observe([],''))
    def test_selection_only_training_up_to30_and_reproducible(self):
        rows=[{'sample_id':str(i),'object_id':str(i),'split':'train','turns':10,'category_id':str(i%2)} for i in range(30)]
        rows+=[{'sample_id':'bad','object_id':'bad','split':'test','turns':10,'category_id':'x'}]
        self.assertEqual(choose_works(rows,25,42),choose_works(rows,25,42))
        self.assertEqual(len(choose_works(rows,25,42)),25)
        self.assertNotIn('bad',[x['sample_id'] for x in choose_works(rows,25,42)])
    def test_teacher_target_strips_reasoning_not_arguments(self):
        raw={'role':'assistant','content':None,'reasoning_content':'secret','tool_calls':[call('a\n')]}
        target=normalize_target(raw,{'explore'})
        self.assertNotIn('reasoning_content',target)
        self.assertEqual(target['tool_calls'][0]['function']['arguments'],{'code':'a\n'})
        with self.assertRaises(ValueError):normalize_target(raw,{'validate'})
    def test_recommendation_prefers_completion_then_less_looping(self):
        self.assertGreater(rank_metrics({'finalized':1,'loops':1,'errors':0}),rank_metrics({'finalized':0,'loops':0,'errors':0}))

if __name__=='__main__':unittest.main()
