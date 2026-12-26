import unittest
from pipeline import *
class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=fixture();cls.report=analyze(cls.rows)
    def test_unique_customer(self):self.assertEqual(len({r['customer_id'] for r in self.rows}),3200)
    def test_blocked_randomization(self):
        for region in REGIONS:
            self.assertEqual(sum(r['region']==region and r['variant']=='control' for r in self.rows),400);self.assertEqual(sum(r['region']==region and r['variant']=='reminder' for r in self.rows),400)
    def test_binary_outcomes(self):self.assertTrue(all(r[k] in (0,1) for r in self.rows for k in ('returned_on_time','support_contact')))
    def test_effect_math(self):
        r=[dict(variant=v,y=y) for v,ys in [('control',[1,0,0,0]),('reminder',[1,1,0,0])] for y in ys];m=effect(r,'y');self.assertEqual(m['difference'],.25);self.assertLess(m['lower'],m['difference']);self.assertGreater(m['upper'],m['difference'])
    def test_no_effect(self):
        r=[dict(variant=v,y=y) for v in ('control','reminder') for y in (0,1)];self.assertEqual(effect(r,'y')['p_value'],1)
    def test_go_no_go(self):
        self.assertEqual(decision({'p_value':.001,'lower':.03},{'upper_one_sided':.01}),'eligible_for_staged_rollout');self.assertEqual(decision({'p_value':.001,'lower':.03},{'upper_one_sided':.03}),'hold_and_investigate')
    def test_sample_size(self):self.assertLess(sample_size(),1600);self.assertGreater(sample_size(),1000)
    def test_block_adjustment(self):
        m=self.report['primary'];self.assertAlmostEqual(m['difference'],.07875)
        self.assertNotAlmostEqual(m['lower'],effect(self.rows,'returned_on_time')['lower'])
        self.assertGreater(self.report['guardrail']['upper_one_sided'],GUARDRAIL_MARGIN)
    def test_allocation(self):self.assertEqual(self.report['srm_p'],1);self.assertEqual(sum(self.report['allocation'].values()),3200)
if __name__=='__main__':unittest.main()
