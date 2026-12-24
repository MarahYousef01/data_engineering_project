"""Prepare and optionally run the four original KNIME stages in an isolated project directory.
No existing repository data, exports or workflow archives are overwritten.
"""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, sys, time, zipfile, xml.etree.ElementTree as ET

ap=argparse.ArgumentParser()
ap.add_argument('--output',type=Path,required=True,help='New, empty test directory outside project')
ap.add_argument('--knime',type=Path,help='Optional path to KNIME batch executable')
a=ap.parse_args()
root=Path(__file__).resolve().parents[1]; out=a.output.resolve()
if out.exists():raise SystemExit('Use a NEW test directory (existing results are protected): '+str(out))
if out.is_relative_to(root):raise SystemExit('Test folder must be outside the repository')
stages=[
 ('01_Orders_Customers','data_eng_project.knwf',['cleaned/orders_clean.csv','cleaned/customer_clean.csv','cleaned/reviews_clean.csv','cleaned/payments_clean.csv','cleaned/orders_without_matching_customers.csv']),
 ('02_Supporting_Data','Ibrahim_Supporting_Data_Pipeline.knwf (0).knwf',['cleaned/geolocation_cleaned.csv','cleaned/product_category_name_translation_cleaned.csv','cleaned/brazil_states.csv']),
 ('03_Products_Sellers_Items','Products_Sellers_Order_Items_Pipeline.knwf',['cleaned/products_clean.csv','cleaned/sellers_clean.csv','cleaned/order_items_clean.csv','curated/fact_order_items.csv','bad_records/items_missing_clean_order.csv']),
 ('04_Final_Integration','Final_Integration.knwf',['curated/fact_sales.csv','curated/dim_customer.csv','curated/dim_product.csv','curated/dim_seller.csv'])]
out.mkdir()
for k in ('raw','cleaned','curated','bad_records'):(out/'data'/k).mkdir(parents=True)
(out/'workflows').mkdir()
shutil.copytree(root/'data/raw',out/'data/raw',dirs_exist_ok=True)
ns='http://www.knime.org/2008/09/XMLConfig'; ET.register_namespace('',ns); q=lambda x:'{'+ns+'}'+x
def cfg(e,k):return e.find(q('config')+'[@key="'+k+'"]')
def entry(e,k):return e.find(q('entry')+'[@key="'+k+'"]')
def val(e,k):return entry(e,k).get('value')
def xml(e):return ET.tostring(e,encoding='utf-8',xml_declaration=True)
# Relative manifest maps logical file names to shared paths. Actual KNIME copies receive local absolute paths.
files={}
for f in (root/'data').rglob('*.csv'):
 if f.name in files:raise SystemExit('Ambiguous source filename: '+f.name)
 files[f.name]=f.relative_to(root).as_posix()
manifest={'stage_order':[],'root_policy':'Project-relative manifest, mapped into isolated machine-local paths','execution':'NOT_RUN','stage_reports':[]}
for label,source,expected in stages:
 src=root/'workflows'/source; target=out/'workflows'/(label+'.knwf')
 pathmap={}; removed_readers=set()
 with zipfile.ZipFile(src) as zin,zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as zout:
  # For the first stage only, feed the existing customer/order validation join directly
  # from the original clean branches rather than rereading writers that may not have run.
  if label.startswith('01'):
   wf_name=next(n for n in zin.namelist() if n.count('/')==1 and n.endswith('/workflow.knime'))
   w=ET.fromstring(zin.read(wf_name)); nodes=cfg(w,'nodes'); cons=cfg(w,'connections')
   for n in list(nodes):
    if val(n,'id') in ('22','23'):
     removed_readers.add(val(n,'node_settings_file').split('/')[0]); nodes.remove(n)
   for e in cons:
    sid=val(e,'sourceID')
    if sid in ('22','23'):
     assert val(e,'destID')=='21'
     entry(e,'sourceID').set('value',{'22':'11','23':'7'}[sid])
   # Ensure the join output stays a customer audit, preserving the original legacy name.
  for n in zin.namelist():
   if any('/'+x+'/' in n or n.endswith('/'+x+'/') for x in removed_readers):continue
   data=zin.read(n)
   if label.startswith('01') and n==wf_name:data=xml(w)
   if n.endswith('/settings.xml'):
    e=ET.fromstring(data); changed=False; model=cfg(e,'model')
    if model is not None:
     for item in model.iter(q('entry')):
      v=item.get('value',''); key=item.get('key')
      if key in ('path','sourceIdentifier','sourceId_Internals') and v.lower().endswith('.csv'):
       filename=v.replace('\\','/').rsplit('/',1)[-1]
       if filename not in files:raise SystemExit('Unmapped file: '+filename)
       rel=files[filename]; dest=out/rel
       item.set('value',str(dest));pathmap[filename]=rel;changed=True
      if key=='if_path_exists' and 'CSV Writer' in n:
       item.set('value','overwrite');changed=True
     if changed:data=xml(e)
   zout.writestr(n,data)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n in z.namelist():
   if n.endswith('/settings.xml'):
    e=ET.fromstring(z.read(n)); m=cfg(e,'model')
    if m is None:continue
    for item in m.iter(q('entry')):
     if item.get('key') in ('path','sourceIdentifier','sourceId_Internals') and item.get('value','').lower().endswith('.csv'):
      assert Path(item.get('value')).is_relative_to(out)
 manifest['stage_order'].append({'label':label,'archive':'workflows/'+target.name,'source_archive':source,'expected_outputs':['data/'+x for x in expected],'path_map':pathmap,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
 print(label,len(pathmap),'mapped files')
(out/'pipeline_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
if a.knime:
 for stage in manifest['stage_order']:
  if not a.knime.is_file():raise SystemExit('KNIME executable not found')
  cmd=[str(a.knime),'-nosplash','-consoleLog','-application','org.knime.product.KNIME_BATCH_APPLICATION','-reset','-nosave','-data',str(out/'batch_workspace'),'-workflowFile='+str(out/stage['archive'])]
  log=out/(stage['label']+'.log')
  with log.open('w',encoding='utf-8') as f:
   child=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT)
   deadline=time.monotonic()+1800
   while child.poll() is None:
    if 'Batch Executor is not installed' in log.read_text(encoding='utf-8',errors='replace') or time.monotonic()>deadline:
     child.terminate()
     try:child.wait(timeout=10)
     except subprocess.TimeoutExpired:child.kill();child.wait()
     break
    time.sleep(2)
   result=child
  missing=[x for x in stage['expected_outputs'] if not (out/x).is_file()]
  passed=result.returncode==0 and not missing and 'Batch Executor is not installed' not in log.read_text(encoding='utf-8',errors='replace')
  manifest['stage_reports'].append({'stage':stage['label'],'exit_code':result.returncode,'missing_outputs':missing,'status':'PASS' if passed else 'FAIL'})
  manifest['execution']='PASS' if passed and len(manifest['stage_reports'])==4 else 'INCOMPLETE'
  (out/'pipeline_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
  if not passed:raise SystemExit('Stopped safely at '+stage['label']+'; see '+str(log))
print('Prepared isolated test:',out)
