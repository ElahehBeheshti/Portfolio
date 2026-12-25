"""Independent multi-agent quality assessment: rules, learned anomaly signals, reconciliation, adjudication."""
import csv, json, math, random, statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).parent
CATEGORIES={'Material':(120,18),'Equipment':(250,35),'Labor':(65,9)}
def clean(rng,i,prefix):
    c=rng.choice(list(CATEGORIES));mean,sd=CATEGORIES[c];qty=rng.randint(3,20);price=round(max(1,rng.gauss(mean,sd)),2)
    return {'id':f'{prefix}{i:04d}','source_key':f'{prefix}{i:04d}','project':rng.choice(['P100','P200','P300']),'category':c,'quantity':qty,'unit_cost':price,'amount':round(qty*price,2),'source_amount':round(qty*price,2)}
def fixture():
    rng=random.Random(211)
    train=[clean(rng,i,'T') for i in range(360)]
    calibration=[clean(rng,i,'C') for i in range(150)]
    test=[clean(rng,i,'R') for i in range(180)]
    labels={r['id']:'clean' for r in test}
    types=['missing_category','duplicate_key','unknown_project','negative_quantity','amount_mismatch','source_mismatch','price_anomaly','price_anomaly']
    for j,kind in enumerate(types*3):
        r=test[j*7];labels[r['id']]=kind
        if kind=='missing_category':r['category']=''
        elif kind=='duplicate_key':r['source_key']=test[j*7-1]['source_key']
        elif kind=='unknown_project':r['project']='P999'
        elif kind=='negative_quantity':r['quantity']=-r['quantity']
        elif kind=='amount_mismatch':r['amount']=round(r['amount']+250,2);r['source_amount']=r['amount']
        elif kind=='source_mismatch':r['source_amount']=round(r['source_amount']+200,2)
        elif kind=='price_anomaly':
            r['unit_cost']=round(r['unit_cost']*2.9,2);r['amount']=round(r['quantity']*r['unit_cost'],2);r['source_amount']=r['amount']
    # Include valid high-cost records as a stress test. Statistical outliers are not proven errors.
    for j in [170,173,176]:
        r=test[j];mean,sd=CATEGORIES[r['category']];r['unit_cost']=round(mean+4*sd,2);r['amount']=round(r['quantity']*r['unit_cost'],2);r['source_amount']=r['amount']
    return train,calibration,test,labels
def signal(agent,code,severity,explanation,score=None):
    return dict(agent=agent,code=code,severity=severity,explanation=explanation,score=score)
class SchemaAgent:
    name='Schema'
    def inspect(self,r):
        result=[]
        if not r['category']:result.append(signal(self.name,'missing_category','critical','Required cost category is missing.'))
        if r['quantity']<=0:result.append(signal(self.name,'invalid_quantity','critical','Quantity must be positive.'))
        return result
class IntegrityAgent:
    name='Integrity'
    def __init__(self,rows):
        self.first={};
        for row in sorted(rows,key=lambda row:row['id']):self.first.setdefault(row['source_key'],row['id'])
    def inspect(self,r):
        result=[]
        if r['project'] not in {'P100','P200','P300'}:result.append(signal(self.name,'unknown_project','critical','Project key not in reference dimension.'))
        if self.first.get(r['source_key'])!=r['id']:result.append(signal(self.name,'duplicate_key','critical','Repeated source business key; first observed record '+self.first[r['source_key']]+'.'))
        return result
class ReconciliationAgent:
    name='Reconciliation'
    def inspect(self,r):
        result=[]
        if abs(r['amount']-r['quantity']*r['unit_cost'])>.011:result.append(signal(self.name,'amount_mismatch','critical','Extended amount does not equal quantity × unit cost.'))
        if abs(r['amount']-r['source_amount'])>.011:result.append(signal(self.name,'source_mismatch','critical','Ledger amount differs from independent source amount.'))
        return result
class AnomalyAgent:
    """Unsupervised, category-conditioned robust anomaly model learned only from training data."""
    name='Anomaly'
    def __init__(self,train,calibration):
        self.model={}
        for c in CATEGORIES:
            prices=[r['unit_cost'] for r in train if r['category']==c];center=statistics.median(prices);scale=max(.01,1.4826*statistics.median(abs(x-center) for x in prices));self.model[c]=(center,scale)
        # Threshold chosen from clean calibration, not labelled evaluation rows.
        scores=sorted(self.score(r) for r in calibration);self.threshold=max(3.0,scores[math.ceil(.99*len(scores))-1])
    def score(self,r):
        if r['category'] not in self.model:return None
        center,scale=self.model[r['category']];return abs(r['unit_cost']-center)/scale
    def inspect(self,r):
        s=self.score(r)
        return [signal(self.name,'unusual_unit_cost','review',f'Unit cost is {s:.2f} robust scales from the learned category median.',round(s,2))] if s is not None and s>self.threshold else []
class Coordinator:
    """Combines independent messages; never modifies source data."""
    def __init__(self,agents):self.agents=agents
    def assess(self,r):
        msgs=[msg for agent in self.agents for msg in agent.inspect(r)]
        disposition='quarantine' if any(m['severity']=='critical' for m in msgs) else 'review' if msgs else 'pass'
        return dict(id=r['id'],disposition=disposition,messages=msgs,rule_flag=any(m['severity']=='critical' for m in msgs),any_flag=bool(msgs))
def evaluate(rows,labels,key):
    tp=fp=tn=fn=0
    for r in rows:
        truth=labels[r['id']]!='clean';flag=r[key]
        if truth and flag:tp+=1
        elif truth:fn+=1
        elif flag:fp+=1
        else:tn+=1
    precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=round(100*precision,2),recall=round(100*recall,2),f1=round(200*precision*recall/(precision+recall),2) if precision+recall else 0)
def run():
    train,calibration,rows,labels=fixture(); anomaly=AnomalyAgent(train,calibration)
    agents=[SchemaAgent(),IntegrityAgent(rows),ReconciliationAgent(),anomaly]; coordinator=Coordinator(agents);results=[coordinator.assess(r) for r in rows]
    # Evaluation labels are never passed to the agents.
    report={'training_count':len(train),'calibration_count':len(calibration),'test_count':len(rows),'injected_count':sum(v!='clean' for v in labels.values()),'threshold':round(anomaly.threshold,3),'metrics':{'rules_only':evaluate(results,labels,'rule_flag'),'multi_agent':evaluate(results,labels,'any_flag')},'findings':[{**r,**res,'ground_truth':labels[r['id']]} for r,res in zip(rows,results)],'model':{k:{'median':round(v[0],2),'robust_scale':round(v[1],2)} for k,v in anomaly.model.items()}}
    return train,calibration,rows,labels,report
def export():
    train,calibration,rows,labels,report=run()
    (ROOT/'data').mkdir(exist_ok=True);(ROOT/'output').mkdir(exist_ok=True)
    for name,records in [('data/train.csv',train),('data/calibration.csv',calibration),('data/evaluation.csv',rows),('data/ground_truth.csv',[{'id':i,'label':v} for i,v in labels.items()]),('output/decisions.csv',[dict(id=r['id'],disposition=r['disposition'],ground_truth=r['ground_truth'],evidence='; '.join(m['agent']+': '+m['code'] for m in r['messages'])) for r in report['findings']])]:
        keys=list(dict.fromkeys(k for r in records for k in r))
        with (ROOT/name).open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');writer.writeheader();writer.writerows(records)
    (ROOT/'output/dashboard.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(json.dumps(report['metrics'],indent=2))
if __name__=='__main__':export()
