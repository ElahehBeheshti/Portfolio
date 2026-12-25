import unittest
from pipeline import *
class ForecastTests(unittest.TestCase):
    def test_grain_and_counts(self):
        rows,stocks,r=run();self.assertEqual(len(rows),1200);self.assertEqual(len({(x['sku'],x['location'],x['month']) for x in rows}),1200);self.assertEqual(len(stocks),25)
    def test_seasonal_alignment(self):
        self.assertEqual(forecast(list(range(24)),'seasonal_naive',3),[12,13,14])
    def test_trend(self):
        self.assertEqual(forecast(list(range(24)),'seasonal_trend',3),[24,25,26])
    def test_select_no_holdout_leakage(self):
        h=[100+i for i in range(48)];self.assertEqual(choose(h),choose(h[:42]+[99999]*6))
    def test_wape(self):
        self.assertAlmostEqual(wape([100,100],[90,120]),.15);self.assertIsNone(wape([0],[0]))
    def test_replenishment(self):
        s=dict(lead_months=1,on_hand=0,on_order=0,backorders=0,unit_cost=2)
        self.assertEqual(plan([100,120,130],[0,0],s)['recommended_order'],220)
        s['on_hand']=300;self.assertEqual(plan([100,120,130],[0,0],s)['recommended_order'],0)
    def test_aggregate_metrics(self):
        _,_,r=run();actual=sum(sum(x['history'][42:]) for x in r['results']);error=sum(sum(abs(a-b) for a,b in zip(x['history'][42:],x['test_prediction'])) for x in r['results']);self.assertEqual(r['metrics']['selected'],round(100*error/actual,2))
if __name__=='__main__':unittest.main()
