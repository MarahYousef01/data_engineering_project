"""Generate a self-contained interactive dashboard from validated KNIME outputs.
No workflow, SQL, input data, or database is modified.
"""
import argparse,json,base64
from pathlib import Path
import pandas as pd
from plotly.offline import get_plotlyjs

ap=argparse.ArgumentParser()
ap.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
ap.add_argument('--output',type=Path)
a=ap.parse_args();root=a.project.resolve();data=root/'data';out=a.output or root/'dashboard/index.html'
f=pd.read_csv(data/'curated/fact_sales.csv',usecols=['order_id','product_id','seller_id','customer_id','price','freight_value','order_status','order_purchase_timestamp'])
p=pd.read_csv(data/'curated/dim_product.csv',usecols=['product_id','product_category_name','product_category_name_english'])
c=pd.read_csv(data/'curated/dim_customer.csv',usecols=['customer_id','region_name'])
s=pd.read_csv(data/'curated/dim_seller.csv',usecols=['seller_id','seller_state'])
n=len(f)
f=f.merge(p,on='product_id',validate='many_to_one').merge(c,on='customer_id',validate='many_to_one').merge(s,on='seller_id',validate='many_to_one')
assert len(f)==n
region_map={'Sudeste':'Southeast','Sul':'South','Nordeste':'Northeast','Centro-Oeste':'Central-West','Norte':'North'}
f['region']=f.region_name.map(region_map).fillna(f.region_name).fillna('Unknown')
# Keep unmapped Portuguese category labels instead of inventing translations.
f['category']=f.product_category_name_english.fillna(f.product_category_name).fillna('Unknown').str.replace('_',' ',regex=False).str.title()
f['state']=f.seller_state.fillna('Unknown')
f['month']=pd.to_datetime(f.order_purchase_timestamp,errors='raise').dt.to_period('M').astype(str)
f['status']=f.order_status.fillna('unknown').str.capitalize()
def encode(col):
 codes,labels=pd.factorize(f[col],sort=True);return codes.tolist(),[str(x) for x in labels]
orders,ids=pd.factorize(f.order_id,sort=True)
months,monthlabels=encode('month');regions,regionlabels=encode('region');categories,categorylabels=encode('category');states,statelabels=encode('state');statuses,statuslabels=encode('status')
price=(f.price*100).round().astype('int64').tolist();freight=(f.freight_value*100).round().astype('int64').tolist()
rv=pd.read_csv(data/'cleaned/reviews_clean.csv',usecols=['order_id','review_score'])
group=rv.groupby('order_id').review_score.agg(['sum','count']).reindex(ids,fill_value=0)
reviews=group.astype(int).values.tolist()
rows=list(map(list,zip(orders.tolist(),months,regions,categories,states,statuses,price,freight)))
assert len(rows)==n and abs(sum(price)/100-f.price.sum())<0.01 and abs(sum(freight)/100-f.freight_value.sum())<0.01
sql=[]
titles=['Orders by status','Average review score by status','Top 10 categories by item revenue','Seller state performance','Customer region revenue']
for title,path in zip(titles,sorted((root/'documentation').glob('0*_results.csv'))):
 frame=pd.read_csv(path).fillna('')
 sql.append({'title':title,'columns':list(frame.columns),'rows':frame.values.tolist(),'file':path.name})
assert len(sql)==5
model={'rows':rows,'reviews':reviews,'labels':{'month':monthlabels,'region':regionlabels,'category':categorylabels,'state':statelabels,'status':statuslabels},'sql':sql,'dateMin':str(f.order_purchase_timestamp.min()),'dateMax':str(f.order_purchase_timestamp.max()),'quality':'PASS'}
payload=json.dumps(model,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
template=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Olist | Commerce Analytics</title>
<style>
:root{--ink:#152b33;--muted:#647984;--line:#e1e8e8;--teal:#096b60;--light:#eef5f2;--white:#fff;--bg:#f5f7f6;--orange:#d99052;--dark:#143a3b}
*{box-sizing:border-box}body{margin:0;font-family:"Segoe UI",Arial,sans-serif;background:var(--bg);color:var(--ink);font-size:14px}button,select{font:inherit}button{cursor:pointer}header{background:#fff;border-bottom:1px solid var(--line)}.nav{max-width:1510px;margin:auto;display:flex;align-items:center;justify-content:space-between;padding:20px 32px;gap:24px}.brand{display:flex;align-items:center;gap:12px}.mark{display:block;width:48px;height:48px;object-fit:contain;flex-shrink:0}.brand strong{display:block;font-size:19px;letter-spacing:-.5px}.brand span{font-size:11px;color:var(--muted)}.tabs{display:flex;gap:6px;border-radius:10px;background:#f1f4f3;padding:4px}.tab{border:0;background:none;border-radius:8px;padding:10px 22px;color:var(--muted);font-weight:600}.tab.active{background:#fff;color:var(--teal);box-shadow:0 1px 5px #17333312}.source{font-size:12px;color:var(--muted);display:flex;align-items:center;gap:8px}.dot{width:8px;height:8px;border-radius:50%;background:#169271}
main{max-width:1510px;margin:auto;padding:28px 32px 36px}.hero{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:20px}.eyebrow{font-size:11px;letter-spacing:1.6px;text-transform:uppercase;color:var(--teal);font-weight:700;margin-bottom:5px}h1{margin:0;font-size:32px;letter-spacing:-1.2px;font-weight:650}h2{font-size:17px;margin:0;letter-spacing:-.3px}p{margin:0}.sub{font-size:13px;color:var(--muted);margin-top:5px}.period{font-size:12px;color:var(--muted);border:1px solid var(--line);background:#fff;padding:11px 15px;border-radius:9px;white-space:nowrap}
.filters{display:flex;align-items:end;gap:12px;padding:15px 18px;border:1px solid var(--line);border-radius:13px;background:#fff;margin-bottom:18px}.filter{flex:1;min-width:150px}.filter label{display:block;font-size:11px;color:var(--muted);margin-bottom:6px;font-weight:600}.filter select{width:100%;border:1px solid #d8e2e0;border-radius:8px;padding:10px 12px;background:#f8faf9;color:var(--ink);outline-color:var(--teal)}.reset{border:1px solid #d6e2dc;background:#fff;border-radius:8px;padding:10px 15px;color:var(--teal);font-weight:650;white-space:nowrap}.reset:hover{background:var(--light)}
.kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:13px;margin-bottom:18px}.kpi{border:1px solid var(--line);border-radius:14px;background:#fff;padding:17px 18px;min-width:0;position:relative}.kpi.primary{background:var(--dark);border-color:var(--dark);color:#fff}.kpi label{font-size:12px;color:var(--muted);display:block;font-weight:600}.kpi.primary label,.kpi.primary small{color:#c4dad6}.kpi .value{font-size:27px;font-weight:700;letter-spacing:-1px;line-height:1.35;margin:8px 0 4px;white-space:nowrap}.kpi small{display:block;color:var(--muted);font-size:11px;line-height:1.3}.unit{font-size:13px;font-weight:600;letter-spacing:0;opacity:.8}
.grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:15px;margin-bottom:15px}.card{min-width:0;background:#fff;border:1px solid var(--line);border-radius:14px;padding:19px 20px 10px;overflow:hidden;box-shadow:0 2px 6px #1b393906}.card-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:5px}.tag{background:#eef6f2;color:#176f5f;border-radius:6px;padding:5px 8px;font-size:10px;white-space:nowrap}.chart{width:100%;height:285px}.tall{height:320px}.legend{display:flex;flex-wrap:wrap;gap:7px 14px;margin:3px 0 9px;font-size:11px;color:var(--muted)}.legend i{display:inline-block;width:8px;height:8px;margin-right:5px;border-radius:3px}.region-stat{margin:10px 0 7px;padding:10px 12px;border-radius:9px;background:#f1f7f4;display:flex;align-items:center;justify-content:space-between;color:#175e53;font-size:12px}.region-stat b{font-size:15px}.footer{border-top:1px solid var(--line);padding:14px 0;color:var(--muted);display:flex;justify-content:space-between;gap:20px;font-size:11px}.note{color:var(--muted);font-size:11px;padding:0 0 5px}.empty{padding:70px 10px;text-align:center;color:var(--muted)}
#sql-view[hidden],#overview[hidden]{display:none}.sql-info{padding:15px 18px;background:#eef6f2;border:1px solid #d4e6db;border-radius:11px;color:#205a51;margin-bottom:15px}.sql-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.sql-card{background:#fff;border:1px solid var(--line);border-radius:13px;padding:18px;overflow:auto}.sql-card:nth-child(4){grid-column:1/-1}.sql-card h2{margin-bottom:5px}.sql-card .sub{margin-bottom:12px}table{border-collapse:collapse;width:100%;font-size:12px}th,td{border-bottom:1px solid #e5ecea;padding:10px 8px;text-align:left;white-space:nowrap}th{font-size:11px;background:#f2f6f4;color:#526a70;text-transform:uppercase;font-weight:650}td:nth-child(n+2){text-align:right}
@media(max-width:1100px){.kpis{grid-template-columns:repeat(3,1fr)}.grid{grid-template-columns:1fr 1fr}.source{display:none}.kpi .value{font-size:25px}}
@media(max-width:760px){.nav{padding:15px 16px;flex-wrap:wrap;gap:10px;min-width:0}.tabs{max-width:100%}.tab{white-space:nowrap}.tab{padding:8px 13px}.brand strong{font-size:17px}main{padding:20px 14px}.hero{align-items:flex-start;flex-direction:column;gap:10px}h1{font-size:26px}.period{font-size:11px}.filters{flex-wrap:wrap;padding:12px}.filter{min-width:125px;max-width:100%}.kpis{grid-template-columns:1fr 1fr;gap:10px}.kpi.primary{grid-column:1/-1}.kpi{padding:14px}.kpi .value{font-size:23px}.grid,.sql-grid{grid-template-columns:1fr;gap:12px}.sql-card:nth-child(4){grid-column:auto}.card{padding:16px 12px 8px}.chart{height:285px}.footer{flex-direction:column}.card-top{gap:4px}}
</style></head><body>
<header><div class="nav"><div class="brand"><img class="mark" src="__LOGO__" alt="Commerce analytics logo"><div><strong>olist<span style="font-size:19px;color:#096b60">.</span></strong><span>Commerce analytics</span></div></div><nav class="tabs" aria-label="Dashboard pages"><button id="tab-overview" class="tab active">Overview</button><button id="tab-sql" class="tab">SQL results</button></nav><div class="source"><i class="dot"></i> Validated KNIME warehouse</div></div></header>
<main><div id="overview"><section class="hero"><div><div class="eyebrow">Olist e-commerce · Brazil</div><h1>Sales & operations</h1><p class="sub">Explore item revenue, customer demand and fulfillment quality.</p></div><div class="period" id="period"></div></section>
<div class="filters"><div class="filter"><label for="year">Purchase year</label><select id="year"></select></div><div class="filter"><label for="region">Customer region</label><select id="region"></select></div><div class="filter"><label for="category">Product category</label><select id="category"></select></div><button class="reset" id="reset">Reset filters</button></div>
<section class="kpis" aria-label="Key performance indicators"><article class="kpi primary"><label>Item revenue</label><div class="value" id="k-revenue">—</div><small>BRL · excluding freight</small></article><article class="kpi"><label>Unique orders</label><div class="value" id="k-orders">—</div><small>Orders represented in fact sales</small></article><article class="kpi"><label>Order items</label><div class="value" id="k-items">—</div><small>Validated order-item records</small></article><article class="kpi"><label>Average review</label><div class="value" id="k-review">—</div><small>Review records for selected orders</small></article><article class="kpi"><label>Freight value</label><div class="value" id="k-freight">—</div><small>BRL · item-level shipping</small></article></section>
<section class="grid"><article class="card"><div class="card-top"><div><h2>Revenue over time</h2><p class="sub">Monthly item revenue · BRL</p></div><span id="trend-tag" class="tag"></span></div><div id="trend" class="chart" aria-label="Monthly revenue line chart"></div><p class="note">The first and last months may be partial.</p></article><article class="card"><div class="card-top"><div><h2>Customer regions</h2><p class="sub">Share of item revenue</p></div></div><div id="regions-chart" class="chart" aria-label="Revenue by customer region"></div><div id="region-insight" class="region-stat"></div></article></section>
<section class="grid"><article class="card"><div class="card-top"><div><h2>Top revenue categories</h2><p class="sub">Top 10 by item revenue</p></div><span class="tag">Top 10</span></div><div id="categories-chart" class="chart tall" aria-label="Category revenue ranking"></div></article><article class="card"><div class="card-top"><div><h2>Seller state performance</h2><p class="sub">Top 10 states · item revenue</p></div><span class="tag">Brazil</span></div><div id="states-chart" class="chart tall" aria-label="Seller state revenue ranking"></div><p class="note">Seller location, not customer location.</p></article></section>
<section class="grid"><article class="card"><div class="card-top"><div><h2>Order status</h2><p class="sub">Distinct orders within filtered fact sales</p></div></div><div id="statuses-chart" class="chart" aria-label="Order status counts"></div></article><article class="card"><div class="card-top"><div><h2>Customer satisfaction</h2><p class="sub">Average review score by order status · scale 1–5</p></div></div><div id="reviews-chart" class="chart" aria-label="Review score by order status"></div></article></section>
<div class="footer"><span>Source: KNIME curated warehouse (fact_sales + customer, product, seller dimensions) and cleaned review records.</span><span>Category translations from Olist; unavailable translations retain original names.</span></div></div>
<div id="sql-view" hidden><section class="hero"><div><div class="eyebrow">Query evidence</div><h1>Verified SQL results</h1><p class="sub">All five original project queries, as executed against the warehouse.</p></div></section><p class="sql-info">These are the verified, unfiltered SQL outputs. The Overview uses the selected fact-order items, so its order and review counts may differ from queries over all cleaned orders.</p><section class="sql-grid" id="sql-grid"></section></div></main>
<script>/* Original Plotly library for offline rendering */__PLOTLY__</script><script id="model" type="application/json">__DATA__</script>
<script>
const M=JSON.parse(document.getElementById('model').textContent), L=M.labels, $=id=>document.getElementById(id);
const ink='#152b33', muted='#647984', teal='#096b60', palette=['#096b60','#3c9484','#84b7a3','#d99052','#a5abb7','#7189a3','#d8c8ab'];
const nf=new Intl.NumberFormat('en-US'), compact=new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}), money=v=>'BRL '+nf.format(v/100), shortMoney=v=>compact.format(v/100);
function setup(sel,values,label){let el=$(sel);el.add(new Option(label,''));values.forEach((v,i)=>el.add(new Option(v,String(i))));}
setup('year',[...new Set(L.month.map(x=>x.slice(0,4)))],'All years');setup('region',L.region,'All regions');setup('category',L.category,'All categories');
$('period').textContent=M.dateMin+' — '+M.dateMax;
const years=[...new Set(L.month.map(x=>x.slice(0,4)))];
function group(map,key,amount){map.set(key,(map.get(key)||0)+amount)}
function ranked(map,labels,limit=10){return [...map.entries()].sort((a,b)=>b[1]-a[1]).slice(0,limit).map(([i,v])=>({label:labels[i],v}));}
function layout(extra={}){return {autosize:true,margin:{l:50,r:18,t:16,b:36},paper_bgcolor:'#fff',plot_bgcolor:'#fff',font:{family:'Segoe UI, Arial',size:11,color:muted},showlegend:false,hoverlabel:{bgcolor:ink,font:{color:'white'}},...extra}}
const cfg={displayModeBar:false,responsive:true,displaylogo:false};
function chart(id,traces,extra){if(!traces.length){Plotly.purge($(id));$(id).innerHTML='<div class="empty">No records for these filters.</div>';return;}if($(id).querySelector('.empty'))$(id).innerHTML='';Plotly.react($(id),traces,layout(extra),cfg)}
function barH(id,arr,kind,width=132){
 let rev=[...arr].reverse();if(!rev.length)return chart(id,[],{});
 let isReview=kind==='review',isCount=kind==='count',vals=rev.map(x=>isReview||isCount?x.v:x.v/100);
 let texts=rev.map(x=>isReview?x.v.toFixed(2):isCount?nf.format(x.v):shortMoney(x.v));
 chart(id,[{type:'bar',orientation:'h',x:vals,y:rev.map(x=>x.label),marker:{color:rev.map((x,i)=>i===rev.length-1?teal:'#85b6a9'),cornerradius:4},text:texts,textposition:'outside',cliponaxis:false,customdata:rev.map(x=>isReview?x.v.toFixed(2)+' / 5':isCount?nf.format(x.v):money(x.v)),hovertemplate:'%{y}<br>%{customdata}<extra></extra>'}],
 {margin:{l:width,r:58,t:8,b:28},xaxis:{showgrid:true,gridcolor:'#edf1f0',zeroline:false,ticksuffix:isReview?'':'',range:isReview?[0,5.6]:undefined,tickformat:isCount?'~s':isReview?'.0f':'~s',tickvals:isReview?[0,1,2,3,4,5]:undefined},yaxis:{automargin:true,showgrid:false},bargap:.30});
}
function render(){
 const y=$('year').value,r=$('region').value,c=$('category').value;
 const orders=new Map(),tm=new Map(),rm=new Map(),cm=new Map(),sm=new Map();
 let revenue=0,freight=0,items=0;
 for(const row of M.rows){const [o,m,g,k,s,z,p,f]=row;if(y!==''&&L.month[m].slice(0,4)!==years[+y]||r!==''&&g!==+r||c!==''&&k!==+c)continue;
  items++;revenue+=p;freight+=f;orders.set(o,z);group(tm,m,p);group(rm,g,p);group(cm,k,p);group(sm,s,p)}
 let revSum=0,revN=0,statusCounts=new Map(),reviewByStatus=new Map();
 for(const [o,z] of orders){group(statusCounts,z,1);const [sum,n]=M.reviews[o];revSum+=sum;revN+=n;if(n){let a=reviewByStatus.get(z)||[0,0];a[0]+=sum;a[1]+=n;reviewByStatus.set(z,a)}}
 $('k-revenue').innerHTML='<span class="unit">BRL</span> '+shortMoney(revenue);$('k-revenue').title=money(revenue);
 $('k-orders').textContent=nf.format(orders.size);$('k-items').textContent=nf.format(items);
 $('k-review').innerHTML=revN?(revSum/revN).toFixed(2)+' <span class="unit">/ 5</span>':'—';
 $('k-freight').innerHTML='<span class="unit">BRL</span> '+shortMoney(freight);$('k-freight').title=money(freight);
 const monthIds=L.month.map((_,i)=>i).filter(i=>y===''||L.month[i].startsWith(years[+y]));
 const maxMonth=[...tm.entries()].sort((a,b)=>b[1]-a[1])[0];
 $('trend-tag').textContent=maxMonth?'Peak: '+new Date(L.month[maxMonth[0]]+'-01T12:00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'}):'No data';
 chart('trend',items?[{x:monthIds.map(i=>L.month[i]+'-01'),y:monthIds.map(i=>(tm.get(i)||0)/100),type:'scatter',mode:'lines+markers',line:{color:teal,width:3,shape:'linear'},marker:{size:5,color:teal},fill:'tozeroy',fillcolor:'rgba(9,107,96,.10)',hovertemplate:'%{x|%b %Y}<br>BRL %{y:,.2f}<extra></extra>'}]:[],{margin:{l:54,r:19,t:15,b:35},xaxis:{type:'date',tickformat:'%b %y',nticks:8,showgrid:false},yaxis:{tickformat:'~s',gridcolor:'#e9efed',zeroline:false,rangemode:'tozero'}});
 const reg=ranked(rm,L.region,10);
 chart('regions-chart',reg.length?[{type:'pie',hole:.70,labels:reg.map(x=>x.label),values:reg.map(x=>x.v/100),marker:{colors:palette,line:{color:'#fff',width:3}},sort:false,textinfo:'percent',textposition:'outside',hovertemplate:'%{label}<br>BRL %{value:,.2f}<br>%{percent}<extra></extra>'}]:[],{margin:{l:20,r:20,t:9,b:0},showlegend:true,legend:{orientation:'h',x:.5,xanchor:'center',y:-.05,font:{size:10}},annotations:reg.length?[{x:.5,y:.51,text:'<b>'+shortMoney(revenue)+'</b><br><span style="font-size:10px">BRL revenue</span>',font:{size:19,color:ink},showarrow:false}]:[]});
 $('region-insight').innerHTML=reg.length?'<span>Leading region: <b>'+reg[0].label+'</b></span><span>'+ (reg[0].v/revenue*100).toFixed(1)+'% of revenue</span>':'No matching revenue';
 barH('categories-chart',ranked(cm,L.category),'money',175);barH('states-chart',ranked(sm,L.state),'money',45);
 barH('statuses-chart',ranked(statusCounts,L.status),'count',100);
 const reviews=[...reviewByStatus.entries()].map(([i,a])=>({label:L.status[i],v:a[0]/a[1]})).sort((a,b)=>b.v-a.v);
 barH('reviews-chart',reviews,'review',100);
 document.body.dataset.rendered='yes';document.body.dataset.items=items;document.body.dataset.revenue=revenue;document.body.dataset.orders=orders.size;
}
for(const id of ['year','region','category'])$(id).addEventListener('change',render);
$('reset').addEventListener('click',()=>{for(const id of ['year','region','category'])$(id).value='';render()});
function setTab(which){const isOverview=which==='overview';$('overview').hidden=!isOverview;$('sql-view').hidden=isOverview;$('tab-overview').classList.toggle('active',isOverview);$('tab-sql').classList.toggle('active',!isOverview);if(isOverview)render()}
$('tab-overview').onclick=()=>setTab('overview');$('tab-sql').onclick=()=>setTab('sql');
function prettify(s){return s.replaceAll('_',' ').replace(/\b\w/g,x=>x.toUpperCase())}
for(const q of M.sql){let card=document.createElement('article');card.className='sql-card';let title=document.createElement('h2');title.textContent=q.title;card.append(title);let sub=document.createElement('p');sub.className='sub';sub.textContent=q.file;card.append(sub);let table=document.createElement('table'),tr=document.createElement('tr');q.columns.forEach(c=>{let th=document.createElement('th');th.textContent=prettify(c);tr.append(th)});table.append(tr);q.rows.forEach(row=>{let tr=document.createElement('tr');row.forEach(v=>{let td=document.createElement('td');td.textContent=typeof v==='number'?nf.format(v):String(v);tr.append(td)});table.append(tr)});card.append(table);$('sql-grid').append(card)}
// Optional query-string selections permit reproducible local filter smoke tests.
const params=new URLSearchParams(location.search);for(const id of ['year','region','category'])if(params.has(id)){const opt=[...$(id).options].find(x=>x.text===params.get(id));if(opt)$(id).value=opt.value}
render();if(params.get('view')==='sql')setTab('sql');
</script></body></html>'''
out.parent.mkdir(exist_ok=True,parents=True)
logo = root/'dashboard'/'logo.png'
if not logo.exists(): logo = Path(__file__).resolve().parents[1]/'dashboard'/'logo.png'
logo_uri = 'data:image/png;base64,' + base64.b64encode(logo.read_bytes()).decode('ascii')
out.write_text(template.replace('__PLOTLY__',get_plotlyjs()).replace('__LOGO__',logo_uri).replace('__DATA__',payload),encoding='utf-8')
print('Generated',out,'bytes',out.stat().st_size,'items',n,'orders',len(ids),'revenue BRL',sum(price)/100,'freight BRL',sum(freight)/100)
