"""Independent reproducible validation of existing KNIME exports; never changes source or cleaned data."""
from pathlib import Path
import argparse, json
import pandas as pd

parser=argparse.ArgumentParser()
parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
args=parser.parse_args()
root=args.project.resolve()
raw=root/'data/raw'; clean=root/'data/cleaned'; bad=root/'data/bad_records'; doc=root/'documentation'
bad.mkdir(parents=True,exist_ok=True); doc.mkdir(parents=True,exist_ok=True)
def read(folder,name):return pd.read_csv(folder/name, low_memory=False,dtype=str,keep_default_na=False)
def num(df,col):return pd.to_numeric(df[col],errors='coerce')
def missing(df,cols):return df[cols].apply(lambda s:s.str.strip().eq('')).any(axis=1)
def duplicate(df,cols):return df.duplicated(cols,keep=False)
def export(df,name):df.to_csv(bad/name,index=False,encoding='utf-8')
pairs={
 'orders':('olist_orders_dataset.csv','orders_clean.csv',['order_id']),
 'customers':('olist_customers_dataset.csv','customer_clean.csv',['customer_id']),
 'reviews':('olist_order_reviews_dataset.csv','reviews_clean.csv',['review_id']),
 'payments':('olist_order_payments_dataset.csv','payments_clean.csv',['order_id','payment_sequential']),
 'products':('olist_products_dataset.csv','products_clean.csv',['product_id']),
 'sellers':('olist_sellers_dataset.csv','sellers_clean.csv',['seller_id']),
 'order_items':('olist_order_items_dataset.csv','order_items_clean.csv',['order_id','order_item_id']),
 'geolocation':('olist_geolocation_dataset.csv','geolocation_cleaned.csv',['geolocation_zip_code_prefix']),
 'category_translation':('product_category_name_translation.csv','product_category_name_translation_cleaned.csv',['product_category_name'])}
R={k:read(raw,a) for k,(a,b,c) in pairs.items()}
C={k:read(clean,b) for k,(a,b,c) in pairs.items()}
C['brazil_states']=read(clean,'brazil_states.csv')
def removed(k):
 cols=pairs[k][2]
 a=R[k]; b=C[k]
 return a.loc[~pd.MultiIndex.from_frame(a[cols]).isin(pd.MultiIndex.from_frame(b[cols]))]
def bounds(a):return num(a,'geolocation_lat').between(-34,6)&num(a,'geolocation_lng').between(-74,-34)
rules=[]
def rule(code,owner,table,meaning,invalid,filename):
 export(invalid,filename)
 rules.append(dict(rule_id=code,owner=owner,table=table,check=meaning,invalid_clean_rows=len(invalid),status='PASS' if len(invalid)==0 else 'FAIL',evidence='data/bad_records/'+filename))
o=C['orders']; c=C['customers']; r=C['reviews']; s=C['sellers']; p=C['products']; i=C['order_items']; g=C['geolocation']; t=C['category_translation']
rule('M1','Marah','orders','Order ID is required and unique',o[missing(o,['order_id'])|duplicate(o,['order_id'])],'quality_M1_order_id.csv')
rule('M2','Marah','orders','Every order references an existing customer',o[missing(o,['customer_id'])|~o.customer_id.isin(c.customer_id)],'quality_M2_order_customer.csv')
rule('M3','Marah','reviews','Review score is an integer from 1 to 5',r[~num(r,'review_score').isin([1,2,3,4,5])],'quality_M3_review_score.csv')
rule('R1','Rama','products','Product ID is required and unique',p[missing(p,['product_id'])|duplicate(p,['product_id'])],'quality_R1_product_id.csv')
rule('R2','Rama','sellers','Required seller/location fields; unique seller ID; ZIP 0..99999',s[missing(s,list(s.columns))|duplicate(s,['seller_id'])|~num(s,'seller_zip_code_prefix').between(0,99999)],'quality_R2_seller.csv')
rule('R3','Rama','order_items','Required fields; unique order/item key; positive item number and price; nonnegative freight',i[missing(i,list(i.columns))|duplicate(i,['order_id','order_item_id'])|~(num(i,'order_item_id')>0)|~(num(i,'price')>0)|~(num(i,'freight_value')>=0)],'quality_R3_order_item.csv')
rule('I1','Ibrahim','geolocation','Unique required ZIP; valid coordinates within workflow bounds: latitude [-34,6], longitude [-74,-34]',g[missing(g,['geolocation_zip_code_prefix'])|duplicate(g,['geolocation_zip_code_prefix'])|~bounds(g)],'quality_I1_geolocation.csv')
rule('I2','Ibrahim','category_translation','Unique Portuguese category and nonmissing translation',t[missing(t,list(t.columns))|duplicate(t,['product_category_name'])],'quality_I2_translation.csv')
# Additional raw exclusions: identified by retained keys or exact duplicate policy.
rejected={}
def reject(name,rows):export(rows,name);rejected[name]=len(rows)
reject('orders_removed_during_cleaning.csv',removed('orders'))
reject('payments_removed_during_cleaning.csv',removed('payments'))
rd=R['reviews']; rdkey=rd[['review_id','order_id']]
retained=r[['review_id','order_id']]
reject('reviews_duplicate_ids_removed.csv',rd.loc[~pd.MultiIndex.from_frame(rdkey).isin(pd.MultiIndex.from_frame(retained))])
assert len(rd)-len(r)==rejected['reviews_duplicate_ids_removed.csv'], 'Review key difference not identical to removal count'
gg=R['geolocation']; dd=gg.duplicated()
reject('geolocation_exact_duplicates.csv',gg[dd])
reject('geolocation_invalid_coordinates.csv',gg[~dd & ~bounds(gg)])
tt=R['category_translation']
reject('category_translation_rejected.csv',tt[tt.duplicated(['product_category_name'])|missing(tt,list(tt.columns))])
# Coverage gap is not invalid source data; optional missing mappings stay in dimensions.
coverage=p.loc[p.product_category_name.ne('') & ~p.product_category_name.isin(t.product_category_name),['product_id','product_category_name']]
coverage.to_csv(doc/'products_without_category_translation.csv',index=False)
# dictionary includes every existing cleaned field, logical type rather than pandas inference alone.
def logical(col):
 if 'timestamp' in col or col.endswith('_date') or col in ('order_approved_at','order_delivered_carrier_date','order_delivered_customer_date','order_estimated_delivery_date'):return 'Date/DateTime'
 if col.endswith('_id') and col not in ('state_id','order_item_id'):return 'String identifier'
 if 'zip_code_prefix' in col:return 'ZIP identifier (string)'
 if col in ('price','freight_value','payment_value','geolocation_lat','geolocation_lng'):return 'Decimal'
 if col in ('order_item_id','state_id','review_score','payment_sequential','payment_installments') or any(x in col for x in ('lenght','length','weight','height','width','qty')):return 'Integer'
 return 'String'
dictionary=[];counts=[]
for k,a in C.items():
 key=pairs[k][2] if k in pairs else ['state_code']
 counts.append(dict(table=k,raw_rows=len(R[k]) if k in R else '',clean_rows=len(a),clean_file=pairs[k][1] if k in pairs else 'brazil_states.csv'))
 for col in a:
  dictionary.append(dict(table=k,column=col,logical_type=logical(col),key='PK component' if col in key else 'FK' if (k,col) in [('orders','customer_id'),('reviews','order_id'),('payments','order_id'),('order_items','product_id'),('order_items','seller_id'),('order_items','order_id')] else '',missing_clean_rows=int(a[col].str.strip().eq('').sum()),description=col.replace('_',' ')))
pd.DataFrame(dictionary).to_csv(doc/'cleaned_data_dictionary.csv',index=False)
pd.DataFrame(counts).to_csv(doc/'source_row_counts.csv',index=False)
pd.DataFrame(rules).to_csv(doc/'shared_quality_rules.csv',index=False)
# Verify repaired values against original retained keys (independent of KNIME execution).
date_cols=['review_creation_date','review_answer_timestamp']
joined=r.merge(rd[['review_id','order_id']+date_cols],on=['review_id','order_id'],suffixes=('_clean','_raw'),validate='one_to_one')
date_mismatch={x:int((pd.to_datetime(joined[x+'_clean'],format='mixed',errors='coerce')!=pd.to_datetime(joined[x+'_raw'],format='mixed',errors='coerce')).sum()) for x in date_cols}
report={'method':'Independent Python checks of existing exports, not new KNIME execution','rules':rules,'raw_exclusions':rejected,'unmapped_nonempty_product_category_rows':len(coverage),'review_date_comparison':{'matched_rows':len(joined),'mismatches':date_mismatch},'all_eight_rules_pass':all(x['status']=='PASS' for x in rules),'source_counts':counts}
(doc/'shared_quality_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'rules':[(x['rule_id'],x['status']) for x in rules],'raw_exclusions':rejected,'date_mismatch':date_mismatch,'category_coverage_gap_rows':len(coverage)},indent=2))
assert report['all_eight_rules_pass'] and all(v==0 for v in date_mismatch.values())
