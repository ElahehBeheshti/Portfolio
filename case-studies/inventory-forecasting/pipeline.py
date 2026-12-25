"""Synthetic SKU/location demand forecasting and replenishment decision support."""
import csv, json, random, statistics, math
from pathlib import Path
ROOT=Path(__file__).parent
PRODUCTS={'BRD':('Sourdough bread',3.5,0.65),'CRS':('Croissants',2.2,0.85),'CKI':('Cookies',1.8,1.0),'MUF':('Muffins',2.5,0.95),'CAK':('Mini cakes',5.0,1.2)}
STORES={'S01':'Downtown','S02':'North','S03':'West','S04':'Airport','S05':'University'}
def month(t): return f'{2022+t//12}-{1+t%12:02}'
def generate():
    rng=random.Random(391); rows=[]; stocks=[]
    for pi,(sku,(name,price,season)) in enumerate(PRODUCTS.items()):
        for si,(loc,store) in enumerate(STORES.items()):
            base=180+pi*43+si*29; slope=0 if (pi+si)%4==0 else (pi+1)*1.2+(si-2)*0.7
            for t in range(48):
                multiplier=1+(0 if (pi+si)%5==0 else season)*(.19*math.cos((t%12-11)*2*math.pi/12)+.07*math.sin((t%12)*4*math.pi/12))
                demand=max(0,round((base+slope*t)*multiplier+rng.gauss(0,base*.045)))
                rows.append(dict(sku=sku,product=name,location=loc,store=store,month=month(t),demand=demand))
            stocks.append(dict(sku=sku,location=loc,on_hand=round((base+slope*47)*rng.uniform(.5,3.2)),on_order=rng.randint(0,140),backorders=rng.randint(0,18),lead_months=1 if si%2==0 else 2,unit_cost=price))
    return rows,stocks
def forecast(history,method,horizon):
    if method=='moving_average':
        return [round(statistics.mean(history[-3:]),2)]*horizon
    delta=statistics.mean(history[-12+i]-history[-24+i] for i in range(12)) if method=='seasonal_trend' else 0
    return [round(max(0,history[-12+i%12]+delta*(1+i//12)),2) for i in range(horizon)]
METHODS=['moving_average','seasonal_naive','seasonal_trend']
def wape(a,p):
    return sum(abs(x-y) for x,y in zip(a,p))/sum(a) if sum(a)>0 else None
def choose(history):
    # Train through month 36; model selection uses months 37–42 only.
    return min(METHODS,key=lambda m:wape(history[36:42],forecast(history[:36],m,6)))
def plan(future,errors,stock):
    lead=stock['lead_months']; position=stock['on_hand']+stock['on_order']-stock['backorders']
    # One-month review cycle. Buffer uses one-step rolling errors estimated before planning.
    sigma=statistics.stdev(errors) if len(errors)>1 else 0
    safety=math.ceil(1.645*sigma*math.sqrt(lead)); reorder=math.ceil(sum(future[:lead])+safety)
    target=math.ceil(sum(future[:lead+1])+safety)
    qty=max(0,target-position) if position<=reorder else 0
    return dict(inventory_position=position,safety_stock=safety,reorder_point=reorder,target_stock=target,recommended_order=qty,estimated_order_cost=round(qty*stock['unit_cost'],2))
def run():
    rows,stocks=generate(); results=[]; metrics={m:[0,0] for m in METHODS+['selected']}
    for stock in stocks:
        series=[r for r in rows if r['sku']==stock['sku'] and r['location']==stock['location']]
        history=[r['demand'] for r in series]; selected=choose(history); actual=history[42:48]
        preds={m:forecast(history[:42],m,6) for m in METHODS}
        for m,p in {**preds,'selected':preds[selected]}.items():
            metrics[m][0]+=sum(abs(x-y) for x,y in zip(actual,p));metrics[m][1]+=sum(actual)
        future=forecast(history,selected,3)
        # Rolling one-month forecast residuals from the historical record, no future values.
        errors=[history[i]-forecast(history[:i],selected,1)[0] for i in range(24,48)]
        results.append({**stock,'product':series[0]['product'],'store':series[0]['store'],'model':selected,
            'history':history,'test_prediction':preds[selected],'forecast':future,
            'holdout_wape':round(100*wape(actual,preds[selected]),2),**plan(future,errors,stock)})
    report={'notice':'Synthetic unconstrained demand; no actual company records.','months':[month(i) for i in range(51)],'train_end':month(35),'validation_end':month(41),'test_end':month(47),'results':results,'metrics':{m:round(100*n/d,2) for m,(n,d) in metrics.items()}}
    return rows,stocks,report
def export():
    rows,stocks,report=run(); (ROOT/'data').mkdir(exist_ok=True);(ROOT/'output').mkdir(exist_ok=True)
    for path,records in [('data/demand.csv',rows),('data/inventory.csv',stocks),('output/replenishment.csv',[{k:v for k,v in r.items() if not isinstance(v,list)} for r in report['results']])]:
        with (ROOT/path).open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
    (ROOT/'output/dashboard.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(json.dumps({'series':len(report['results']),'observations':len(rows),'metrics':report['metrics'],'orders':sum(r['recommended_order']>0 for r in report['results'])},indent=2))
if __name__=='__main__':export()
