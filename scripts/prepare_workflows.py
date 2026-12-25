"""Create machine-local KNIME copies without changing the checked-in workflow archives."""
import argparse,pathlib,zipfile,xml.etree.ElementTree as ET
p=argparse.ArgumentParser()
p.add_argument('--project',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1])
p.add_argument('--output',type=pathlib.Path,required=True)
a=p.parse_args();root=a.project.resolve();out=a.output.resolve()
out.mkdir(parents=True,exist_ok=True)
files={}
for f in (root/'data').rglob('*.csv'):
 if f.name in files:raise SystemExit('Ambiguous CSV name: '+f.name)
 files[f.name]=f
ns='http://www.knime.org/2008/09/XMLConfig'; ET.register_namespace('',ns)
for src in sorted((root/'workflows').glob('*.knwf')):
 dst=out/src.name
 if dst.exists():raise SystemExit('Use a fresh output directory: '+str(dst))
 if dst.resolve()==src.resolve():raise SystemExit('Output must be separate')
 changes=0
 with zipfile.ZipFile(src) as zin,zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as zout:
  for n in zin.namelist():
   payload=zin.read(n)
   if n.endswith('/settings.xml'):
    r=ET.fromstring(payload);modified=False
    for e in r.iter():
     key=e.get('key');value=e.get('value','')
     if key not in ('path','sourceIdentifier','sourceId_Internals') or not value.lower().endswith('.csv'):continue
     filename=value.replace('\\','/').rsplit('/',1)[-1]
     if filename not in files:raise SystemExit('Missing project CSV: '+filename)
     e.set('value',str(files[filename]));modified=True;changes+=1
    if modified:payload=ET.tostring(r,encoding='utf-8',xml_declaration=True)
   zout.writestr(n,payload)
 with zipfile.ZipFile(dst) as z:assert z.testzip() is None
 print(src.name,'mapped',changes,'CSV path settings ->',dst)

