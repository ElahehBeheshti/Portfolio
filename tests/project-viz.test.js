const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {confusion,financeSummary,inventorySlice,riskBins,experimentSlice,agentRows}=require('../project-viz.js');
const load=slug=>JSON.parse(fs.readFileSync(path.join(__dirname,'..','case-studies',slug,'output','dashboard.json'),'utf8'));
test('finance: groups reconcile to published totals',()=>{
 const d=load('financial-analytics'),g=financeSummary(d.mart);
 assert.equal(g.length,4);assert.equal(g.reduce((s,r)=>s+r.actual,0),282000000);assert.equal(g.reduce((s,r)=>s+r.budget,0),290500000);
 assert.equal(financeSummary(d.mart.filter(r=>r.project_id==='P200'),'cost_category').reduce((s,r)=>s+r.actual,0),96100000);
});
test('inventory: every SKU/location combination resolves, forecast comes from pipeline',()=>{
 const d=load('inventory-forecasting');assert.equal(d.results.length,25);assert.equal(d.metrics.selected,4.19);
 for(const r of d.results){assert.equal(inventorySlice(d,r.sku,r.location),r);assert.equal(r.history.length,48);assert.equal(r.forecast.length,3);}
 assert.equal(d.results.filter(r=>r.recommended_order>0).length,9);
});
test('agents: evaluations reflect published baseline and combined outcomes',()=>{
 const d=load('multi-agent-data-quality'),scores=agentRows(d,'scores'),counts=agentRows(d,'counts');
 assert.deepEqual(scores.find(r=>r.name==='Recall').values,[75,100]);assert.deepEqual(counts.find(r=>r.name==='False positives').values,[0,4]);assert.deepEqual(counts.find(r=>r.name==='Missed errors').values,[6,0]);
});
test('maintenance: histogram accounts for each asset and model recall recomputes correctly',()=>{
 const d=load('predictive-maintenance');assert.equal(riskBins(d.assets).reduce((a,b)=>a+b,0),144);const m=confusion(d.assets,'alert'),v=confusion(d.assets,'rule_alert');
 assert.equal(m.tp,30);assert.equal(m.fn,7);assert.equal(v.tp,21);assert.equal(m.tp+m.fp,65);
 for(let equipment of new Set(d.assets.map(r=>r.equipment))){const rows=d.assets.filter(r=>r.equipment===equipment);assert.equal(riskBins(rows).reduce((a,b)=>a+b,0),rows.length);}
});
test('experiment: regional summaries preserve actual counts and overall decision',()=>{
 const d=load('statistical-experimentation'),p=experimentSlice(d,'all');assert.equal(p.events_control,1039);assert.equal(p.events_reminder,1165);
 assert.equal(Object.keys(d.regions).reduce((n,r)=>n+experimentSlice(d,r).n_control,0),1600);
 assert.equal(d.decision,'hold_and_investigate');assert.ok(d.guardrail.upper_one_sided>d.guardrail_margin);
});

const financialDashboard=require('../case-studies/financial-analytics/dashboard.js');
test('financial dashboard: filters reconcile to monthly postings, group totals and exceptions',()=>{
 const d=load('financial-analytics'),m=financialDashboard;
 const s=m.stats(m.selectRows(d));
 assert.equal(s.actual,282000000);assert.equal(s.budget,290500000);assert.equal(s.remaining,8500000);
 assert.equal(s.actualOnly,1250000);assert.equal(s.budgetOnly,6500000);assert.equal(s.transactions,208);
 assert.equal(m.stats(m.selectRows(d,'P200')).remaining,-7100000);
 assert.equal(m.stats(m.selectRows(d,'','','actual_only')).consumed,null);
 for(const p of ['',...new Set(d.mart.map(r=>r.project_id))])
 for(const c of ['',...new Set(d.mart.map(r=>r.cost_category))])
 for(const status of ['','matched','actual_only','budget_only']){
   const rows=m.selectRows(d,p,c,status),s=m.stats(rows),groups=m.groupRows(rows,p?'cost_category':'project_name');
   assert.equal(m.monthlyActuals(d,rows).reduce((n,r)=>n+r.actual,0),s.actual);
   assert.equal(groups.reduce((n,g)=>n+g.actual,0),s.actual);
   assert.equal(groups.reduce((n,g)=>n+g.budget,0),s.budget);
 }
});

