import unittest
from pipeline import *
class MaintenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows,cls.report=run()
    def test_unique_asset_and_split(self):
        self.assertEqual(len({r['asset_id'] for r in self.rows}),720);self.assertEqual(self.report['counts'],{'train':432,'validation':144,'test':144})
    def test_temporal_gap(self):
        dates={s:{r['as_of'] for r in self.rows if r['cohort']==s}.pop() for s in self.report['counts']};self.assertLess(dates['train'],dates['validation']);self.assertLess(dates['validation'],dates['test'])
    def test_no_label_feature(self):
        self.assertNotIn('failed_next_14d',FEATURES);r=self.rows[-1];model=self.report['model'];self.assertEqual(predict(model,r),predict(model,{**r,'failed_next_14d':1-r['failed_next_14d']}))
    def test_healthy_probability_range(self):
        self.assertTrue(all(0<=r['risk']<=1 for r in self.report['assets']))
    def test_confusion(self):
        m=metrics([1,1,0,0],[1,0,1,0]);self.assertEqual([m[k] for k in ('tp','fp','fn','tn','weighted_error')],[1,1,1,1,5])
    def test_auc(self):
        self.assertEqual(auc([1,0],[.9,.1]),1);self.assertEqual(auc([1,0],[.5,.5]),.5)
    def test_threshold_uses_cost(self):
        self.assertIn(choose_threshold([1,0],[.8,.1]),[i/100 for i in range(15,81,5)])
    def test_metrics_counts(self):
        for m in self.report['metrics'].values():self.assertEqual(sum(m[k] for k in ['tp','fp','fn','tn']),144)
if __name__=='__main__':unittest.main()
