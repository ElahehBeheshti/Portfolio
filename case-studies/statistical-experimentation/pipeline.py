"""Blocked randomized synthetic experiment: automated rental return reminders."""
import math,random,csv,json
from pathlib import Path
ROOT=Path(__file__).parent
REGIONS={'North':.66,'South':.70,'West':.64,'Central':.72}
ALPHA=.05;PRACTICAL=.02;GUARDRAIL_MARGIN=.02
def sample_size(p0=.68,p1=.73):
    # Equal-sized two-sample normal approximation, two-sided alpha=.05, 80% power.
    p=(p0+p1)/2
    return math.ceil((1.959964*math.sqrt(2*p*(1-p))+.841621*math.sqrt(p0*(1-p0)+p1*(1-p1)))**2/(p1-p0)**2)
def fixture():
    rng=random.Random(731);rows=[]
    for region,rate in REGIONS.items():
        assignments=['control']*400+['reminder']*400;rng.shuffle(assignments)
        for variant in assignments:
            treated=variant=='reminder'
            rows.append(dict(customer_id=f'C{len(rows)+1:04d}',region=region,variant=variant,returned_on_time=int(rng.random()<rate+.05*treated),support_contact=int(rng.random()<.08+.004*treated)))
    return rows
def effect(rows,outcome):
    c=[r[outcome] for r in rows if r['variant']=='control'];t=[r[outcome] for r in rows if r['variant']=='reminder']
    n0,n1=len(c),len(t);p0,p1=sum(c)/n0,sum(t)/n1;diff=p1-p0
    se=math.sqrt(p0*(1-p0)/n0+p1*(1-p1)/n1)
    pooled=(sum(c)+sum(t))/(n0+n1);null_se=math.sqrt(pooled*(1-pooled)*(1/n0+1/n1));z=diff/null_se if null_se else 0
    return dict(n_control=n0,n_reminder=n1,events_control=sum(c),events_reminder=sum(t),rate_control=p0,rate_reminder=p1,difference=diff,relative_lift=diff/p0 if p0 else None,lower=diff-1.959964*se,upper=diff+1.959964*se,p_value=math.erfc(abs(z)/math.sqrt(2)),upper_one_sided=diff+1.644854*se)
def blocked_effect(rows,outcome):
    """Standardize risk differences to region sample shares; block-wise Wald variance."""
    overall=effect(rows,outcome)
    total=len(rows); estimate=0; variance=0
    for region in sorted({r['region'] for r in rows}):
        block=[r for r in rows if r['region']==region]
        m=effect(block,outcome);w=len(block)/total
        estimate+=w*m['difference']
        p0,p1=m['rate_control'],m['rate_reminder']
        variance+=w*w*(p0*(1-p0)/(m['n_control']-1)+p1*(1-p1)/(m['n_reminder']-1))
    se=math.sqrt(variance);z=estimate/se if se else 0
    return {**overall,'difference':estimate,'relative_lift':estimate/overall['rate_control'] if overall['rate_control'] else None,'lower':estimate-1.959964*se,'upper':estimate+1.959964*se,'p_value':math.erfc(abs(z)/math.sqrt(2)),'upper_one_sided':estimate+1.644854*se}
def decision(primary,guardrail):
    return 'eligible_for_staged_rollout' if primary['p_value']<ALPHA and primary['lower']>=PRACTICAL and guardrail['upper_one_sided']<GUARDRAIL_MARGIN else 'hold_and_investigate'
def analyze(rows):
    primary=blocked_effect(rows,'returned_on_time');guardrail=blocked_effect(rows,'support_contact');counts={v:sum(r['variant']==v for r in rows) for v in ['control','reminder']}
    n=sum(counts.values());chi=sum((v-n/2)**2/(n/2) for v in counts.values());srm_p=math.erfc(math.sqrt(chi/2))
    return dict(primary=primary,guardrail=guardrail,regions={r:effect([x for x in rows if x['region']==r],'returned_on_time') for r in REGIONS},decision=decision(primary,guardrail),planned_per_arm=sample_size(),allocation=counts,srm_p=srm_p,alpha=ALPHA,practical=PRACTICAL,guardrail_margin=GUARDRAIL_MARGIN,notes='Synthetic outcomes; region-standardized risk differences with block-wise Wald variance; regional effects descriptive only.')
def stable(value):
    """Use 12 significant digits for deterministic cross-platform numeric exports."""
    if isinstance(value,float):return float(format(value,'.12g'))
    if isinstance(value,dict):return {k:stable(v) for k,v in value.items()}
    if isinstance(value,list):return [stable(v) for v in value]
    return value
def export():
    rows=fixture();report=analyze(rows);report=stable(report);(ROOT/'data').mkdir(exist_ok=True);(ROOT/'output').mkdir(exist_ok=True)
    with (ROOT/'data/experiment.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    (ROOT/'output/dashboard.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    summary=[]
    for name in ['primary','guardrail']:summary.append({'metric':name,**report[name]})
    with (ROOT/'output/effect_estimates.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n');w.writeheader();w.writerows(summary)
    print(json.dumps({k:report[k] for k in ['primary','guardrail','decision','planned_per_arm','allocation']},indent=2))
if __name__=='__main__':export()
