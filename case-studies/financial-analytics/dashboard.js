/* All financial values are computed from the validated, published reporting mart. */
(function(){
'use strict';
const money=c=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}).format(c/100);
const compact=c=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',notation:'compact',maximumFractionDigits:2}).format(c/100);
const countFmt=n=>n.toLocaleString('en-US');
const statusNames={matched:'Matched',actual_only:'Actual only',budget_only:'Budget only'};
const sum=(rows,key)=>rows.reduce((acc,r)=>acc+r[key],0);
function selectRows(data,p='',c='',s=''){return data.mart.filter(r=>(!p||r.project_id===p)&&(!c||r.cost_category===c)&&(!s||r.match_status===s));}
function groupRows(rows,field){const groups=new Map();for(const row of rows){const label=row[field];const g=groups.get(label)||{label,actual:0,budget:0};g.actual+=row.actual_cents;g.budget+=row.budget_cents;groups.set(label,g)}return [...groups.values()].sort((a,b)=>b.budget-a.budget||b.actual-a.actual||a.label.localeCompare(b.label));}
function monthlyActuals(data,rows){
  const keys=new Set(rows.map(r=>r.project_id+'|'+r.cost_code)),months=new Map(),dates=data.daily.map(r=>r.transaction_date).sort(),start=(dates[0]||data.cutoff).slice(0,7),end=data.cutoff.slice(0,7);
  const t=new Date(start+'-01T00:00:00Z');
  while(t.toISOString().slice(0,7)<=end){months.set(t.toISOString().slice(0,7),0);t.setUTCMonth(t.getUTCMonth()+1)}
  for(const r of data.daily){if(keys.has(r.project_id+'|'+r.cost_code)&&r.transaction_date<=data.cutoff){const m=r.transaction_date.slice(0,7);months.set(m,(months.get(m)||0)+r.actual_cents)}}
  return [...months].map(([month,actual])=>({month,actual}));
}
function stats(rows){const actual=sum(rows,'actual_cents'),budget=sum(rows,'budget_cents'),actualOnly=rows.filter(r=>r.match_status==='actual_only'),budgetOnly=rows.filter(r=>r.match_status==='budget_only');return {actual,budget,remaining:budget-actual,consumed:budget?actual/budget:null,actualOnly:sum(actualOnly,'actual_cents'),budgetOnly:sum(budgetOnly,'budget_cents'),actualOnlyCount:actualOnly.length,budgetOnlyCount:budgetOnly.length,transactions:sum(rows,'transaction_count')}}
if(typeof module!=='undefined'&&module.exports)module.exports={selectRows,groupRows,monthlyActuals,stats};
if(typeof document==='undefined')return;
const el=id=>document.getElementById(id);
function node(tag,content,cls){let e=document.createElement(tag);if(content!==undefined)e.textContent=content;if(cls)e.className=cls;return e}
function option(select,value,label){let o=node('option',label);o.value=value;select.append(o)}
function cell(tr,value,cls){let td=node('td',value,cls);tr.append(td);return td}
function formatSigned(n){return n>0?'+'+money(n):money(n)}
function niceMax(v){if(v===0)return 100;let magnitude=10**Math.floor(Math.log10(v)),unit=v/magnitude;return (unit<=1?1:unit<=2?2:unit<=2.5?2.5:unit<=5?5:10)*magnitude}
function empty(target){target.append(node('div','No records match these filters.','empty-chart'))}
function comparison(groups){
  const chart=el('chart');chart.replaceChildren();if(!groups.length){empty(chart);return}
  const max=niceMax(Math.max(0,...groups.flatMap(g=>[g.actual,g.budget])));
  for(const g of groups){let row=node('div',undefined,'chart-row'),bars=node('div',undefined,'bars');row.append(node('div',g.label,'chart-name'),bars);
    for(const [i,val] of [g.actual,g.budget].entries()){let line=node('div',undefined,'barline'),track=node('div',undefined,'track'),bar=node('div',undefined,'bar'+(i?' budget':''));
      bar.style.width=Math.max(0,val/max*100)+'%';track.append(bar);line.append(track,node('span',money(val),'barval'));line.setAttribute('aria-label',g.label+', '+(i?'approved budget':'actual costs')+': '+money(val));bars.append(line)}
    chart.append(row)}
  const axis=node('div',undefined,'axis-row');for(const fraction of [0,.5,1])axis.append(node('span',compact(max*fraction)));chart.append(axis);
}
function variance(groups){
  const chart=el('varianceChart');chart.replaceChildren();if(!groups.length){empty(chart);return}
  const max=niceMax(Math.max(0,...groups.map(g=>Math.abs(g.budget-g.actual))));
  for(const g of groups){const v=g.budget-g.actual,row=node('div',undefined,'variance-row'),head=node('div',undefined,'var-head'),track=node('div',undefined,'var-track'),bar=node('i',undefined,'var-bar'+(v<0?' negative':''));
    head.append(node('span',g.label),node('strong',formatSigned(v),v<0?'bad':'good'));let width=Math.abs(v)/max*50;bar.style.width=width+'%';bar.style.left=(v<0?50-width:50)+'%';track.append(bar);track.setAttribute('aria-label',g.label+' remaining budget '+formatSigned(v));row.append(head,track);chart.append(row)}
  const axis=node('div',undefined,'var-axis');for(const v of [-max,0,max])axis.append(node('span',compact(v)));chart.append(axis);
}
function months(values){
  const chart=el('monthly');chart.replaceChildren();if(!values.length){empty(chart);return}
  let max=Math.max(0,...values.map(g=>g.actual)),min=Math.min(0,...values.map(g=>g.actual));if(max===min)max=1;const span=max-min,zero=(max/span)*100;
  for(const g of values){const col=node('div',undefined,'month-col'),plot=node('div',undefined,'month-plot'),bar=node('div',undefined,'month-bar'+(g.actual<0?' credit':'')),line=node('span',undefined,'month-baseline');
    plot.style.position='relative';line.style.top=zero+'%';bar.style.position='absolute';bar.style.top=(g.actual>=0?(max-g.actual)/span*100:zero)+'%';bar.style.height=Math.abs(g.actual)/span*100+'%';plot.append(line,bar);
    const label=new Date(g.month+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'2-digit',timeZone:'UTC'});col.append(node('span',compact(g.actual),'month-amount'),plot,node('span',label,'month-label'));
    col.setAttribute('aria-label',label+' posted actual cost '+money(g.actual));col.title=label+': '+money(g.actual);chart.append(col)}
}
function render(data){
  const p=el('project').value,c=el('category').value,s=el('status').value,rows=selectRows(data,p,c,s),st=stats(rows);
  el('actual').textContent=money(st.actual);el('budget').textContent=money(st.budget);el('variance').textContent=money(st.remaining);el('variance').className=st.remaining<0?'bad':'good';
  el('varianceLabel').textContent=st.remaining<0?'Posted costs exceed budget':'Not realized savings';
  el('consumed').textContent=st.consumed===null?'—':(100*st.consumed).toFixed(1)+'%';el('consumed').className=st.consumed>1?'bad':'';
  el('consumedFill').style.width=(st.consumed===null?0:Math.min(100,Math.max(0,st.consumed*100)))+'%';el('consumedFill').classList.toggle('over',st.consumed>1);el('consumedLabel').textContent=st.consumed===null?'No approved budget':st.consumed>1?'Above full-project budget':'Of full-project approved budget';
  const field=p?'cost_category':'project_name',label=p?'cost category':'project',groups=groupRows(rows,field);el('chartTitle').textContent='Actual vs. budget by '+label;el('varianceTitle').textContent='Remaining budget by '+label;
  comparison(groups);variance(groups);months(monthlyActuals(data,rows));
  el('actualOnly').textContent=money(st.actualOnly);el('budgetOnly').textContent=money(st.budgetOnly);el('actualOnlyCount').textContent=countFmt(st.actualOnlyCount)+' unmatched cost-code record'+(st.actualOnlyCount===1?'':'s');el('budgetOnlyCount').textContent=countFmt(st.budgetOnlyCount)+' unmatched cost-code record'+(st.budgetOnlyCount===1?'':'s');
  el('summary').textContent=countFmt(st.transactions)+' ERP transactions · '+rows.length+' reporting rows';el('rowCount').textContent=rows.length+' rows';
  const detail=el('detail');detail.replaceChildren();
  for(const r of rows){let tr=node('tr');cell(tr,r.project_name);cell(tr,r.cost_category);cell(tr,r.budget_revision??'—');cell(tr,money(r.actual_cents),'num');cell(tr,money(r.budget_cents),'num');cell(tr,money(r.variance_cents),'num '+(r.variance_cents<0?'bad':'good'));cell(tr,'').append(node('span',statusNames[r.match_status],'status-pill '+r.match_status));detail.append(tr)}
  if(!rows.length){let tr=node('tr'),td=cell(tr,'No records match these filters.');td.colSpan=7;detail.append(tr)}
}
fetch('output/dashboard.json').then(r=>{if(!r.ok)throw Error('Dataset unavailable');return r.json()}).then(data=>{
  el('cutoff').textContent=data.cutoff;for(const [id,name] of new Map(data.mart.map(r=>[r.project_id,r.project_name])))option(el('project'),id,name);for(const c of [...new Set(data.mart.map(r=>r.cost_category))].sort())option(el('category'),c,c);
  for(const id of ['project','category','status'])el(id).addEventListener('change',()=>render(data));el('reset').addEventListener('click',()=>{for(const id of ['project','category','status'])el(id).value='';render(data)});
  el('loading').hidden=true;el('content').hidden=false;render(data);
  el('checkSummary').textContent=data.checks.filter(c=>c.passed).length+' of '+data.checks.length+' build-time checks passed';for(const c of data.checks){const li=node('li',c.name);if(!c.passed)li.classList.add('bad');el('checks').append(li)}
}).catch(e=>{el('loading').hidden=false;el('content').hidden=true;el('loading').textContent='Unable to load report data. '+e.message});
})();
