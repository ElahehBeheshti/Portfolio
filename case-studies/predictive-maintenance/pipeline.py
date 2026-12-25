"""Synthetic equipment risk modeling: chronological cohorts, logistic regression, decision thresholds."""
import random,math,statistics,csv,json
from pathlib import Path
ROOT=Path(__file__).parent
FEATURES=['runtime_hours','idle_pct','vibration_mm_s','temperature_c','overdue_days','age_years']
def sigmoid(x):
    return 1/(1+math.exp(-max(-40,min(40,x))))
def fixture():
    rng=random.Random(504);rows=[]
    for i in range(720):
        split='train' if i<432 else 'validation' if i<576 else 'test'
        date={'train':'2025-01-31','validation':'2025-03-31','test':'2025-05-31'}[split]
        kind=rng.choice(['Excavator','Loader','Haul truck','Roller']);site=rng.choice(['North','South','West','Central'])
        age=round(rng.uniform(1,12),1);runtime=rng.randint(45,250);idle=round(rng.uniform(.08,.48),3)
        vibration=round(max(.5,rng.gauss(3.2+.10*age,1.25)),2);temp=round(rng.gauss(82+.7*age,7),1)
        overdue=max(0,round(rng.gauss(9,20)))
        # Simulated latent outcome: a future unplanned failure within 14 days, not actual equipment data.
        latent=-2.05+.56*(vibration-3.5)+.08*(temp-88)+.031*overdue+.11*(age-6)+.005*(runtime-145)+.9*(idle-.25)+rng.gauss(0,.5)
        failure=int(rng.random()<sigmoid(latent))
        rows.append(dict(asset_id=f'E{i+1:04}',cohort=split,as_of=date,equipment=kind,site=site,runtime_hours=runtime,idle_pct=idle,vibration_mm_s=vibration,temperature_c=temp,overdue_days=overdue,age_years=age,failed_next_14d=failure))
    return rows
def fit(rows):
    means=[statistics.mean(r[f] for r in rows) for f in FEATURES]
    scales=[statistics.pstdev(r[f] for r in rows) or 1 for f in FEATURES]
    xs=[[1]+[(r[f]-m)/s for f,m,s in zip(FEATURES,means,scales)] for r in rows]
    ys=[r['failed_next_14d'] for r in rows];w=[0.]*(len(FEATURES)+1)
    for _ in range(900):
        g=[0.]*len(w)
        for x,y in zip(xs,ys):
            error=sigmoid(sum(a*b for a,b in zip(x,w)))-y
            for j,val in enumerate(x):g[j]+=error*val
        w=[a-.09*(b/len(xs)+(.015*a if j else 0)) for j,(a,b) in enumerate(zip(w,g))]
    return dict(means=means,scales=scales,weights=w)
def predict(model,row):
    return sigmoid(model['weights'][0]+sum(w*(row[f]-m)/s for f,m,s,w in zip(FEATURES,model['means'],model['scales'],model['weights'][1:])))
def metrics(ys,pred):
    tp=sum(y and p for y,p in zip(ys,pred));fp=sum(not y and p for y,p in zip(ys,pred));fn=sum(y and not p for y,p in zip(ys,pred));tn=len(ys)-tp-fp-fn
    precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=round(100*precision,2),recall=round(100*recall,2),f1=round(200*precision*recall/(precision+recall),2) if precision+recall else 0,weighted_error=4*fn+fp)
def auc(ys,scores):
    pos=[s for y,s in zip(ys,scores) if y];neg=[s for y,s in zip(ys,scores) if not y]
    return sum((a>b)+.5*(a==b) for a in pos for b in neg)/(len(pos)*len(neg)) if pos and neg else None
def choose_threshold(ys,scores):
    # Operational trade-off: missed failure counts 4× unnecessary inspection, not financial savings.
    return min([i/100 for i in range(5,81,5)],key=lambda t:(metrics(ys,[s>=t for s in scores])['weighted_error'],-t))
def run():
    rows=fixture();train=[r for r in rows if r['cohort']=='train'];val=[r for r in rows if r['cohort']=='validation'];test=[r for r in rows if r['cohort']=='test'];model=fit(train)
    threshold=choose_threshold([r['failed_next_14d'] for r in val],[predict(model,r) for r in val])
    scored=[{**r,'risk':round(predict(model,r),6),'alert':int(predict(model,r)>=threshold),'rule_alert':int(r['overdue_days']>=15)} for r in test]
    labels=[r['failed_next_14d'] for r in test];scores=[r['risk'] for r in scored];report={'counts':{'train':len(train),'validation':len(val),'test':len(test)},'threshold':threshold,'auc':round(auc(labels,scores),3),'metrics':{'overdue_rule':metrics(labels,[r['rule_alert'] for r in scored]),'logistic_model':metrics(labels,[r['alert'] for r in scored])},'coefficients':dict(zip(FEATURES,[round(w,4) for w in model['weights'][1:]])),'model':model,'assets':scored}
    return rows,report
def stable(value):
    """Use 12 significant digits for deterministic cross-platform numeric exports."""
    if isinstance(value,float):return float(format(value,'.12g'))
    if isinstance(value,dict):return {k:stable(v) for k,v in value.items()}
    if isinstance(value,list):return [stable(v) for v in value]
    return value
def export():
    rows,report=run();report=stable(report);(ROOT/'data').mkdir(exist_ok=True);(ROOT/'output').mkdir(exist_ok=True)
    for path,records in [('data/equipment_snapshots.csv',rows),('output/test_risk_scores.csv',report['assets'])]:
        with (ROOT/path).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
    (ROOT/'output/dashboard.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(json.dumps({k:report[k] for k in ('counts','threshold','auc','metrics')},indent=2))
if __name__=='__main__':export()
