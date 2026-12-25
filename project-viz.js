/* Data-driven homepage previews. All five case studies read their published pipeline output. */
(function(){
'use strict';
const sum=(rows,key)=>rows.reduce((n,r)=>n+r[key],0);
const unique=(rows,key)=>[...new Set(rows.map(r=>r[key]))];
const money=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}).format(n/100);
const num=n=>new Intl.NumberFormat('en-US',{maximumFractionDigits:2}).format(n);
const percent=n=>n.toFixed(2).replace(/\.00$/,'')+'%';
const pp=n=>(n>=0?'+':'')+(n*100).toFixed(2)+' pp';
function confusion(rows,key){
  let tp=0,fp=0,tn=0,fn=0;
  for(const r of rows){if(r.failed_next_14d){if(r[key])tp++;else fn++;}else{if(r[key])fp++;else tn++;}}
  return {tp,fp,tn,fn,recall:tp+fn?100*tp/(tp+fn):null,precision:tp+fp?100*tp/(tp+fp):null};
}
function financeSummary(rows,field='project_name'){
  return unique(rows,field).map(name=>{const group=rows.filter(r=>r[field]===name);return {name,actual:sum(group,'actual_cents'),budget:sum(group,'budget_cents')};});
}
function inventorySlice(d,sku,location){return d.results.find(r=>r.sku===sku&&r.location===location);}
function riskBins(rows){return Array.from({length:10},(_,i)=>rows.filter(r=>Math.min(9,Math.floor(r.risk*10))===i).length);}
function experimentSlice(d,region){return region==='all'?d.primary:d.regions[region];}
function agentRows(d,mode){
  const fields=mode==='scores'?[['Precision','precision'],['Recall','recall'],['F1 score','f1']]:[['True positives','tp'],['False positives','fp'],['Missed errors','fn']];
  return fields.map(([name,k])=>({name,values:[d.metrics.rules_only[k],d.metrics.multi_agent[k]]}));
}
const core={confusion,financeSummary,inventorySlice,riskBins,experimentSlice,agentRows};
if(typeof module!=='undefined'&&module.exports)module.exports=core;
if(typeof document==='undefined')return;
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function title(root,text,caption){root.replaceChildren();root.append(el('h4',text,'viz-title'));if(caption)root.append(el('p',caption,'viz-caption'));}
function filter(root,label,items,initial,onChange){
  const wrapper=el('label',label,'viz-filter'),s=el('select');
  for(const [value,name] of items){let o=el('option',name);o.value=value;s.append(o);}
  s.value=initial;s.addEventListener('change',onChange);wrapper.append(s);root.append(wrapper);return s;
}
function metrics(root,items){
  root.replaceChildren();
  for(const [label,value,style] of items){let box=el('div',undefined,'viz-metric');box.append(el('span',label),el('strong',value,style));root.append(box);}
}
function legend(root,labels){
  const row=el('div',undefined,'viz-legend');labels.forEach(([name,kind])=>{let l=el('span');l.append(el('i',undefined,'viz-swatch '+kind),document.createTextNode(name));row.append(l);});root.append(row);
}
function paired(root,groups,labels,max,format){
  root.replaceChildren();
  for(let g of groups){let section=el('div',undefined,'viz-group');section.append(el('div',g.name,'viz-group-name'));g.values.forEach((v,i)=>{
      let line=el('div',undefined,'viz-bar-line');let track=el('div',undefined,'viz-track');let fill=el('div',undefined,'viz-fill '+(i?'secondary':'primary'));
      fill.style.width=(v===null?0:Math.max(0,Math.min(100,v/max*100)))+'%';track.append(fill);const value=el('span',v===null?'—':format(v),'viz-value');
      line.setAttribute('aria-label',g.name+', '+labels[i]+': '+value.textContent);line.append(track,value);section.append(line);
    });root.append(section);}
}
function finance(root,d){
  title(root,'Actual costs vs. approved budgets','Synthetic ERP data · '+d.cutoff);
  let controls=el('div',undefined,'viz-controls'),m=el('div',undefined,'viz-metrics'),chart=el('div',undefined,'viz-chart');
  root.append(controls,m);legend(root,[['Actual costs','primary'],['Approved budget','secondary']]);root.append(chart);
  let project=filter(controls,'Construction project',[['all','All projects'],...unique(d.mart,'project_name').map(x=>[x,x])],'all',render);
  function render(){let rows=d.mart.filter(r=>project.value==='all'||r.project_name===project.value),a=sum(rows,'actual_cents'),b=sum(rows,'budget_cents');metrics(m,[['Actual',money(a)],['Budget',money(b)],['Remaining',money(b-a),b-a<0?'viz-alert':'']]);let g=financeSummary(rows,project.value==='all'?'project_name':'cost_category');paired(chart,g.map(x=>({name:x.name,values:[x.actual,x.budget]})),['Actual','Budget'],Math.max(1,...g.flatMap(x=>[x.actual,x.budget])),money);}
  render();
}
function inventory(root,d){
  title(root,'Demand history & forecast','Synthetic bakery network · monthly units');
  let controls=el('div',undefined,'viz-controls'),m=el('div',undefined,'viz-metrics'),canvas=el('canvas',undefined,'viz-canvas');canvas.setAttribute('role','img');
  let summary=el('p',undefined,'viz-note');summary.setAttribute('aria-live','polite');root.append(controls,m);legend(root,[['Observed','primary'],['Forecast','secondary']]);root.append(canvas,summary);
  let sku=filter(controls,'Product',[...new Map(d.results.map(r=>[r.sku,r.product]))],'BRD',render),location=filter(controls,'Location',[...new Map(d.results.map(r=>[r.location,r.store]))],'S01',render);
  function draw(){const r=inventorySlice(d,sku.value,location.value);if(!r)return;const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;const ratio=window.devicePixelRatio||1;canvas.width=w*ratio;canvas.height=h*ratio;let c=canvas.getContext('2d');if(!c)return;c.scale(ratio,ratio);
    const actual=r.history.slice(-12),future=r.forecast,values=[...actual,...future],max=Math.ceil(Math.max(...values)/100)*100||100,L=35,R=12,T=12,B=31,x=i=>L+i*(w-L-R)/14,y=v=>h-B-v*(h-T-B)/max;c.font='11px Arial';c.fillStyle='#45625c';c.textAlign='right';
    for(let i=0;i<=4;i++){let val=max*i/4;c.strokeStyle='#d8e4de';c.lineWidth=1;c.beginPath();c.moveTo(L,y(val));c.lineTo(w-R,y(val));c.stroke();c.fillText(num(val),L-5,y(val)+4);}
    c.textAlign='center';for(let i of [0,5,11,14]){if(i===11&&w<320)continue;let label=new Date(d.months[d.months.length-15+i]+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'2-digit',timeZone:'UTC'});c.fillText(label,x(i),h-10);}
    c.strokeStyle='#95aaa1';c.setLineDash([3,3]);c.beginPath();c.moveTo(x(11),T);c.lineTo(x(11),h-B);c.stroke();c.setLineDash([]);
    function line(v,start,color,dashed){c.strokeStyle=color;c.fillStyle=color;c.lineWidth=2.5;c.setLineDash(dashed?[5,4]:[]);c.beginPath();v.forEach((n,i)=>i?c.lineTo(x(start+i),y(n)):c.moveTo(x(start+i),y(n)));c.stroke();c.setLineDash([]);v.forEach((n,i)=>{c.beginPath();c.arc(x(start+i),y(n),2,0,Math.PI*2);c.fill();});}
    line(actual,0,'#b8103c',false);line([actual[11],...future],11,'#1f6660',true);
    canvas.setAttribute('aria-label',r.product+' at '+r.store+': last 12 actual months '+actual.join(', ')+'; next three forecast months '+future.join(', '));
  }
  function render(){let r=inventorySlice(d,sku.value,location.value);metrics(m,[['Holdout WAPE',percent(r.holdout_wape)],['Inventory position',num(r.inventory_position)+' units'],['Suggested order',num(r.recommended_order)+' units']]);summary.textContent='Forecast '+d.months.slice(-3).join(' / ')+': '+r.forecast.map(num).join(' · ')+' units. '+(r.recommended_order?'Replenishment recommended.':'No replenishment recommended.');draw();}
  render();if(typeof ResizeObserver!=='undefined')new ResizeObserver(draw).observe(canvas);else window.addEventListener('resize',draw);
}
function agents(root,d){
  title(root,'Rules vs. combined agents','Synthetic held-out evaluation · '+d.test_count+' records');
  let controls=el('div',undefined,'viz-controls'),m=el('div',undefined,'viz-metrics'),chart=el('div',undefined,'viz-chart'),note=el('p',undefined,'viz-note');
  root.append(controls,m);legend(root,[['Rules only','primary'],['Combined agents','secondary']]);root.append(chart,note);
  let mode=filter(controls,'Evaluation view',[['scores','Precision, recall & F1'],['counts','Detection counts']],'scores',render);
  function render(){let g=agentRows(d,mode.value),score=mode.value==='scores';metrics(m,[['Injected faults',num(d.injected_count)],['Combined detected',num(d.metrics.multi_agent.tp)+' / '+num(d.injected_count)],['False positives',num(d.metrics.multi_agent.fp)]]);paired(chart,g,['Rules only','Combined agents'],score?100:Math.max(1,...g.flatMap(x=>x.values)),score?percent:num);note.textContent='Combined agents detect '+num(d.metrics.multi_agent.tp-d.metrics.rules_only.tp)+' additional injected faults; statistical outliers require review.';}
  render();
}
function maintenance(root,d){
  title(root,'Equipment failure risk distribution','Synthetic held-out fleet · '+d.counts.test+' assets');
  let controls=el('div',undefined,'viz-controls'),m=el('div',undefined,'viz-metrics'),hist=el('div',undefined,'viz-hist'),note=el('p',undefined,'viz-note');note.setAttribute('aria-live','polite');root.append(controls,m);
  legend(root,[['Below alert threshold','secondary'],['At or above threshold','primary']]);root.append(hist,note);
  let type=filter(controls,'Equipment type',[['all','All equipment'],...unique(d.assets,'equipment').sort().map(x=>[x,x])],'all',render);
  function render(){let rows=d.assets.filter(r=>type.value==='all'||r.equipment===type.value),bins=riskBins(rows),max=Math.max(1,...bins),model=confusion(rows,'alert'),rule=confusion(rows,'rule_alert');metrics(m,[['Assets',num(rows.length)],['Inspection alerts',num(sum(rows,'alert'))],['Model recall',model.recall===null?'—':percent(model.recall)]]);
    hist.replaceChildren();bins.forEach((v,i)=>{let cell=el('div',undefined,'viz-hist-cell'),plot=el('div',undefined,'viz-hist-plot'),bar=el('div',undefined,'viz-hist-bar '+(i/10>=d.threshold?'primary':'secondary'));bar.style.height=(v/max*100)+'%';plot.append(bar);cell.append(el('span',String(v),'viz-hist-count'),plot,el('span',i===9?'90+':String(i*10),'viz-hist-label'));cell.setAttribute('aria-label',i*10+' to '+(i+1)*10+' percent risk: '+v+' assets');hist.append(cell);});
    note.textContent='Risk score (%) · alert threshold '+percent(d.threshold*100)+'. Model detected '+model.tp+' of '+(model.tp+model.fn)+' failures; overdue rule detected '+rule.tp+'. Not calibrated for real equipment.';
  }
  render();
}
function experiment(root,d){
  title(root,'Randomized equipment-return experiment','Synthetic customers · four region blocks');
  let controls=el('div',undefined,'viz-controls'),m=el('div',undefined,'viz-metrics'),chart=el('div',undefined,'viz-chart'),note=el('p',undefined,'viz-note');note.setAttribute('aria-live','polite');root.append(controls,m);legend(root,[['Control','primary'],['Reminder','secondary']]);root.append(chart,note);
  let region=filter(controls,'Region',[['all','All regions'],...Object.keys(d.regions).map(x=>[x,x])],'all',render);
  function render(){let p=experimentSlice(d,region.value);metrics(m,[['Customers',num(p.n_control+p.n_reminder)],['On-time lift',pp(p.difference)],['Decision (overall)',d.decision==='hold_and_investigate'?'Hold':'Stage rollout']]);paired(chart,[{name:'On-time returns',values:[p.rate_control*100,p.rate_reminder*100]}],['Control','Reminder'],100,percent);note.textContent=region.value==='all'?'95% CI: '+pp(p.lower)+' to '+pp(p.upper)+'. Support-contact upper bound '+pp(d.guardrail.upper_one_sided)+' exceeds '+pp(d.guardrail_margin)+' limit; hold rollout.':'Descriptive regional comparison; overall rollout decision is unchanged. '+p.events_control+' / '+p.n_control+' control, '+p.events_reminder+' / '+p.n_reminder+' reminder returned on time.';}
  render();
}
function chest(root){
  title(root,'Reported model evaluation','Source: ChestXRay repository README · academic project');
  let controls=el('div',undefined,'viz-controls'),chart=el('div',undefined,'viz-chart'),note=el('p',undefined,'viz-note');root.append(controls,chart,note);
  let mode=filter(controls,'Evaluation view',[['accuracy','Reported accuracy'],['counts','Reported test set']],'accuracy',render);
  function render(){chart.replaceChildren();if(mode.value==='accuracy'){
    for(let [label,low,high,display] of [['ResNet50',78,82,'~78–82%'],['Fine-tuned XGBoost',86,86,'~86%'],['Voting ensemble',87,87,'~87%']]){
      const group=el('div',undefined,'viz-group'),line=el('div',undefined,'viz-bar-line'),track=el('div',undefined,'viz-track'),fill=el('div',undefined,'viz-fill secondary');fill.style.width=low+'%';track.append(fill);if(high>low){let range=el('div',undefined,'viz-range');range.style.left=low+'%';range.style.width=(high-low)+'%';track.append(range);}line.append(track,el('span',display,'viz-value'));group.append(el('div',label,'viz-group-name'),line);chart.append(group);
    }note.textContent='Accuracy values are approximate as reported in the repository; the shaded segment indicates the stated ResNet50 range.';
  }else{const group=[{name:'Test images',values:[234,390]}];paired(chart,group,['Normal','Pneumonia'],624,num);note.textContent='Reported test set: 234 normal, 390 pneumonia (624 total).';}}
  render();
}
const charts={'financial-analytics':finance,'inventory-forecasting':inventory,'multi-agent-data-quality':agents,'predictive-maintenance':maintenance,'statistical-experimentation':experiment};
for(const root of document.querySelectorAll('[data-project-viz]')){
  const slug=root.dataset.projectViz;if(slug==='chest-xray'){chest(root);continue;}
  if(!charts[slug])continue;
  fetch('case-studies/'+slug+'/output/dashboard.json').then(r=>{if(!r.ok)throw Error('Data unavailable');return r.json();}).then(data=>{charts[slug](root,data);}).catch(()=>{let note=el('p','Interactive results unavailable. Open the full case study to inspect the data.','viz-note');root.append(note);});
}
})();
