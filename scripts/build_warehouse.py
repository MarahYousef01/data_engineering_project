"""Load existing KNIME exports into SQLite; run existing SQL, final region query, and report actual results."""
from pathlib import Path
import sqlite3,time,statistics,json
import pandas as pd
import argparse
p=argparse.ArgumentParser()
p.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
p.add_argument('--database',type=Path)
a=p.parse_args()
root=a.project.resolve(); data=root/'data'; doc=root/'documentation'; sql=root/'sql'
db=a.database or root/'warehouse'/'olist_warehouse.sqlite'
db.parent.mkdir(parents=True,exist_ok=True)
# Build to a temporary file; publish only after checks pass.
tmp=db.with_suffix('.building.sqlite')
if tmp.exists():tmp.unlink()
con=sqlite3.connect(tmp)
con.execute('PRAGMA foreign_keys=ON')
def read(rel):
 return pd.read_csv(data/rel,low_memory=False,dtype={k:'string' for k in ('customer_zip_code_prefix','seller_zip_code_prefix','geolocation_zip_code_prefix')})
clean={'orders':'orders_clean.csv','order_reviews':'reviews_clean.csv','order_payments':'payments_clean.csv','customers':'customer_clean.csv','products':'products_clean.csv','sellers':'sellers_clean.csv','order_items':'order_items_clean.csv','geolocation':'geolocation_cleaned.csv','categories':'product_category_name_translation_cleaned.csv','states':'brazil_states.csv'}
for table,file in clean.items():read('cleaned/'+file).to_sql(table,con,index=False,if_exists='fail')
read('curated/fact_order_items.csv').to_sql('fact_order_items',con,index=False)
pk={'dim_customer':['customer_id'],'dim_product':['product_id'],'dim_seller':['seller_id'],'fact_sales':['order_id','order_item_id']}
int_cols={'order_item_id','product_name_lenght','product_description_lenght','product_photos_qty','product_weight_g','product_height_cm','product_length_cm','product_width_cm'}
real_cols={'price','freight_value','geolocation_lat','geolocation_lng'}
dictionary=[]
def quote(x):return '"'+x.replace('"','""')+'"'
for table,keys in pk.items():
 df=read('curated/'+table+'.csv')
 fk={k:'dim_'+k[:-3] for k in ('customer_id','product_id','seller_id')} if table=='fact_sales' else {}
 fields=[]
 for col in df.columns:
  typ='INTEGER' if col in int_cols else ('REAL' if col in real_cols else 'TEXT')
  nn=col in keys or col in fk or (table=='fact_sales' and col in ['price','freight_value'])
  fields.append(quote(col)+' '+typ+(' NOT NULL' if nn else ''))
  dictionary.append({'table':table,'column':col,'sqlite_type':typ,'key':'PK' if col in keys else ('FK' if col in fk else ''),'references':fk.get(col,''),'missing_values':int(df[col].isna().sum())})
 fields.append('PRIMARY KEY ('+','.join(map(quote,keys))+')')
 for col,ref in fk.items():fields.append('FOREIGN KEY ('+quote(col)+') REFERENCES '+quote(ref)+'('+quote(col)+')')
 if table=='fact_sales':fields.extend(['CHECK(price > 0)','CHECK(freight_value >= 0)','CHECK(order_item_id > 0)'])
 con.execute('CREATE TABLE '+quote(table)+' ('+','.join(fields)+')')
 df.to_sql('_load',con,index=False,if_exists='replace')
 cols=','.join(map(quote,df.columns));con.execute('INSERT INTO '+quote(table)+' ('+cols+') SELECT '+cols+' FROM _load');con.execute('DROP TABLE _load');con.commit()
 for col in fk:con.execute('CREATE INDEX '+quote('ix_'+table+'_'+col)+' ON '+quote(table)+'('+quote(col)+')')
con.commit()
assert not con.execute('PRAGMA foreign_key_check').fetchall()
assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
pd.DataFrame(dictionary).to_csv(doc/'final_warehouse_data_dictionary.csv',index=False)
# Reuse all previous SQL scripts as written. New query 05 uses the new star schema.
queries=sorted(sql.glob('[0-9][0-9]_*.sql'))
results={}
for f in queries:
 frame=pd.read_sql_query(f.read_text(encoding='utf-8-sig'),con);results[f.stem]=frame
 path=doc/(f.stem+'_results.csv')
 if path.exists():
  prev=pd.read_csv(path)
  if not prev.equals(frame):
   # Validate actual existing results rather than silently overwriting other members' files.
   raise RuntimeError('Existing result changed: '+f.name)
 else:frame.to_csv(path,index=False)
 print(f.name,len(frame),'rows')
# Compare identical Portuguese-category revenue questions from the already-curated wide fact
# and new fact/dimension schema. Include source joins only as a separate measured comparison.
wide="""SELECT COALESCE(NULLIF(product_category_name,''),'Unknown') category,COUNT(*) items_sold,ROUND(SUM(price),2) revenue FROM fact_order_items GROUP BY category ORDER BY revenue DESC,category"""
star="""SELECT COALESCE(NULLIF(d.product_category_name,''),'Unknown') category,COUNT(*) items_sold,ROUND(SUM(f.price),2) revenue FROM fact_sales f JOIN dim_product d USING(product_id) GROUP BY category ORDER BY revenue DESC,category"""
source="""SELECT COALESCE(NULLIF(p.product_category_name,''),'Unknown') category,COUNT(*) items_sold,ROUND(SUM(i.price),2) revenue FROM order_items i JOIN products p USING(product_id) JOIN sellers s USING(seller_id) JOIN orders o USING(order_id) GROUP BY category ORDER BY revenue DESC,category"""
# Index Join keys in the source model as well; compare warmed, alternating runs in one SQLite database.
for t,k in [('orders','order_id'),('products','product_id'),('sellers','seller_id')]:
 con.execute('CREATE INDEX IF NOT EXISTS '+quote('ix_'+t+'_key')+' ON '+quote(t)+'('+quote(k)+')')
con.commit()
expected=con.execute(wide).fetchall()
assert expected==con.execute(star).fetchall()==con.execute(source).fetchall()
q={'source_joins':source,'existing_wide_fact':wide,'star_schema':star}
timings={k:[] for k in q};names=list(q)
for i in range(7):
 for k in names[i%3:]+names[:i%3]:
  t=time.perf_counter();rows=con.execute(q[k]).fetchall();timings[k].append(round((time.perf_counter()-t)*1000,3))
  assert rows==expected
benchmark={'method':'Same 74-or-fewer category result rows, identical SQL semantics; seven warm, rotating runs on the local SQLite database; excludes load/index time. No speedup assumed.','result_row_count':len(expected),'median_ms':{k:statistics.median(v) for k,v in timings.items()},'runs_ms':timings}
(doc/'performance_comparison.json').write_text(json.dumps(benchmark,indent=2),encoding='utf-8')
# The standalone dashboard builder uses the same verified CSV and SQL outputs.
facts=con.execute('SELECT COUNT(*),ROUND(SUM(price),2),ROUND(SUM(freight_value),2) FROM fact_sales').fetchone()
con.close()
tmp.replace(db)
import subprocess,sys
subprocess.run([sys.executable,str(Path(__file__).resolve().parent/'build_dashboard.py'),'--project',str(root)],check=True)
print('Database:',db,'bytes:',db.stat().st_size,'Facts:',facts)
print('Benchmark:',json.dumps(benchmark))

