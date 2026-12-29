const main = document.querySelector('main'), buttons = [...document.querySelectorAll('button')]
let tab=0, index=0, lead=2, service=90, report, data, request=0
const fmt=x=>x.toLocaleString('en-IN',{maximumFractionDigits:2})
const rs=x=>'₹'+fmt(x)
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const metrics=items=>'<div class="metrics">'+items.map(([label,value])=>
  '<article><small>'+label+'</small><strong>'+value+'</strong></article>').join('')+'</div>'
const bar=(key,v,label)=>'<div class="row"><span>'+esc(key)+'</span><b>'+label+'</b></div><div class="track"><div class="fill" style="width:'+v+'%"></div></div>'
function table(head,rows){
  return '<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(row=>'<tr>'+row.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function title(name,caption){
  return '<div class="row"><h1>'+name+'</h1>'+(!tab?'<span class="tag">WORKBOOK AUDIT</span>':
    data.demo?'<span class="tag demo">SYNTHETIC DEMO</span>':'<span class="tag">LOCAL FILE</span>')+'</div><p>'+caption+'</p>'
}
function study(){
  const r=report,b=r.backtest
  return title('Naadul Milk · Sales review','1 April – 30 May 2025 &nbsp; / &nbsp; IIT Madras BDM capstone &nbsp; / &nbsp; Aman Kumar Rawat')+
    metrics([['Recorded sales',rs(r.sales)],['Sales lines',r.rows],['Distinct products',r.products],['Top 3 revenue share',r.top3+'%']])+
    '<div class="grid"><article><h2>Where revenue comes from</h2>'+
    Object.entries(r.groups).map(([k,g])=>bar('Class '+k+' · '+g.products+' products',100*g.revenue/r.sales,rs(g.revenue))).join('')+
    '<p>Three milk products account for nearly two thirds of recorded sales.</p></article>'+
    '<article class="accent"><h2>Two-day inventory simulation</h2><strong>'+b.covered+' / '+b.windows+'</strong><p>Holdout windows with enough forecast supply after adding a buffer</p><br>'+
    bar('With buffer',100*b.covered/b.windows,fmt(100*b.covered/b.windows)+'%')+
    bar('Forecast alone',100*b.unbuffered/b.windows,fmt(100*b.unbuffered/b.windows)+'%')+'</article></div>'+
    '<article><h2>How to read these results</h2><p>Sales were recorded on 57 of 60 days. We excluded windows crossing 6, 16 or 26 May. The simulation covers 41 product and unit combinations. Many had no sales during testing, which makes coverage easier to achieve. Actual stockouts, waste and savings were not recorded.</p></article>'+
    '<div class="note">The case study uses verified aggregate figures. Open Sales through Customers to explore '+(data.demo?'fictional transactions.':'the configured local dataset.')+'</div>'
}
function controls(){
  return '<div class="row note"><label>Product and unit<select id="sku">'+data.plans.map((p,i)=>
    '<option value="'+i+'" '+(i===index?'selected':'')+'>'+esc(p.item+' / '+p.unit)+'</option>').join('')+
    '</select></label><label>Lead time<select id="lead">'+[1,2,3].map(n=>'<option value="'+n+'" '+(lead===n?'selected':'')+'>'+n+' day'+(n===1?'':'s')+'</option>').join('')+
    '</select></label><label>Target coverage · '+service+'%<input id="service" type="range" min="50" max="99" value="'+service+'"></label></div>'
}
function sales(){
  const r=data, peak=Math.max(...r.daily)
  return title('Sales overview',r.dates[0]+' to '+r.dates.at(-1))+
    metrics([['Revenue',rs(r.sales)],['Products',r.products],['Missing dates',r.missing.length],['Top 3 share',r.top3+'%']])+
    '<div class="grid"><article><h2>Daily revenue</h2><small>Peak '+rs(peak)+' · Hover for daily values</small><svg viewBox="0 0 600 230">'+
    r.daily.map((x,i)=>'<rect x="'+600*i/r.days+'" y="'+(220-x*210/peak)+'" width="'+540/r.days+'" height="'+x*210/peak+'" fill="#178570"><title>'+r.dates[i]+' · '+rs(x)+'</title></rect>').join('')+
    '</svg><div class="row"><small>'+r.dates[0]+'</small><small>'+r.dates.at(-1)+'</small></div></article><article><h2>Top products by revenue</h2>'+
    r.mix.slice(0,5).map(m=>bar(m.item,m.share,fmt(m.share)+'%')).join('')+'</article></div>'+
    '<article><h2>Data checks</h2><p>'+r.rows+' accepted lines · '+r.duplicates+' repeated rows retained · Missing dates '+(r.missing.join(', ')||'none')+'</p></article>'
}
function planning(){
  const p=data.plans[index]
  let html=title(tab===2?'Forecast comparison':'Inventory planner','Sales history through '+data.dates.at(-1)+' · Quantities in '+esc(p.unit))+controls()+
    metrics([['Lead-time demand',fmt(p.forecast)],['Safety stock',fmt(p.buffer)],['Reorder point',fmt(p.reorder)],['ABC–XYZ class',p.group]])
  if(tab===2)return html+'<div class="grid"><article><h2>Rolling backtest</h2>'+
    table(['Model','Val MAE','Test MAE','RMSE','WAPE'],p.scores.map(s=>[s.name,fmt(s.validation),fmt(s.mae),fmt(s.rmse),s.wape===null?'—':fmt(s.wape)+'%']))+
    '<p>'+p.validation_windows+' validation windows · '+p.windows+' holdout windows</p></article><article class="accent"><h2>Selected by validation MAE</h2><strong>'+p.model+'</strong><br>'+
    bar('Buffered coverage',100*p.covered/p.windows,p.covered+' of '+p.windows)+
    '<p>Holdout performance is assessed after model selection. WAPE is undefined when total sales are zero.</p></article></div>'
  return html+'<article><h2>Replenishment review</h2><p>Review inventory position at or below the reorder point. Check shelf life and outstanding orders before purchasing.</p>'+
    table(['Product','Unit','Sales','Active days','CV','Class','Buffer','Reorder at'],data.plans.map(x=>[x.item,x.unit,rs(x.sales),x.active,x.cv,x.group,x.buffer,x.reorder]))+'</article><div class="note">A–C rank revenue contribution. X–Z reflect increasing variability. Sparse items need manual review.</div>'
}
function customers(){
  return title('Customer segments','Recency, purchase days and total spend')+'<article style="margin-top:22px">'+
    (data.customers?table(['Segment','Customers','Mean purchase days','Revenue'],data.customers.map(c=>[c.name,c.buyers,c.average_days,rs(c.sales)]))+
    '<p>Inactive after 14 days without sales. Among active repeat buyers, high value means spending at or above the overall 75th percentile.</p>':
    'Customer IDs are unavailable or incomplete. Add a pseudonymous Customer column to enable segmentation.')+'</article>'
}
async function refresh(){
  const id=++request
  try{
    const response=await fetch('/api/plan?lead='+lead+'&service='+service)
    if(!response.ok)throw Error()
    const next=await response.json()
    report ||= await (await fetch('/verified.json')).json()
    if(id!==request)return
    data=next
    draw()
  }catch{main.textContent='Analysis unavailable. Check the sales file and reload.'}
}
function draw(){
  buttons.forEach((b,i)=>b.classList.toggle('active',tab===i))
  main.innerHTML=[study,sales,planning,planning,customers][tab]()
  if(tab===2||tab===3){
    document.querySelector('#sku').onchange=e=>{index=+e.target.value;draw()}
    document.querySelector('#lead').onchange=e=>{lead=+e.target.value;refresh()}
    document.querySelector('#service').onchange=e=>{service=+e.target.value;refresh()}
  }
}
buttons.forEach((b,i)=>b.onclick=()=>{tab=i;if(data)draw()})
refresh()
