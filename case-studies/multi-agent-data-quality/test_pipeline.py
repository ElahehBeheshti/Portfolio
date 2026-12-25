import unittest,copy
from pipeline import *
class AgentTests(unittest.TestCase):
    def setUp(self):self.train,self.cal,self.rows,self.labels,self.report=run()
    def test_disjoint_splits(self):
        self.assertFalse({r['id'] for r in self.train}&{r['id'] for r in self.rows});self.assertFalse({r['id'] for r in self.cal}&{r['id'] for r in self.rows})
    def test_schema_and_integrity(self):
        r=dict(self.rows[0],category='',project='P999',quantity=-1)
        self.assertEqual(len(SchemaAgent().inspect(r)),2);self.assertEqual(len(IntegrityAgent(self.rows).inspect(r)),1)
    def test_reconciliation(self):
        r=dict(self.rows[0],quantity=2,unit_cost=10,amount=25,source_amount=20);self.assertEqual(len(ReconciliationAgent().inspect(r)),2)
    def test_model_detects_anomaly(self):
        a=AnomalyAgent(self.train,self.cal);r=dict(self.rows[0],category='Labor',unit_cost=400);self.assertEqual(a.inspect(r)[0]['severity'],'review')
    def test_review_not_quarantine(self):
        a=AnomalyAgent(self.train,self.cal);r=dict(self.rows[0],category='Labor',unit_cost=400);self.assertEqual(Coordinator([a]).assess(r)['disposition'],'review')
    def test_no_mutation_and_critical_priority(self):
        r=dict(self.rows[0],category='Labor',unit_cost=400,quantity=-1);before=copy.deepcopy(r);a=AnomalyAgent(self.train,self.cal);self.assertEqual(Coordinator([SchemaAgent(),a]).assess(r)['disposition'],'quarantine');self.assertEqual(r,before)
    def test_evaluation_counts(self):
        for m in self.report['metrics'].values():self.assertEqual(sum(m[k] for k in ('tp','fp','tn','fn')),180);self.assertEqual(m['tp']+m['fn'],24)
    def test_clean_outlier_not_auto_rejected(self):
        self.assertEqual({r['id']:r['disposition'] for r in self.report['findings']}['R0170'],'review')
if __name__=='__main__':unittest.main()
