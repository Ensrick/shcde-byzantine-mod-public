"""Actual eighteen-bank byte/key/page checks; preserve legacy rows and pages."""
import argparse,csv,hashlib,json
from pathlib import Path
from PIL import Image
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def table(root):
 with (root/'frames.tsv').open(newline='',encoding='utf-8') as f:rows=list(csv.DictReader(f,delimiter='\t'))
 result={(r['slot'],r['alt']):r for r in rows};assert len(result)==len(rows);return result
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--installed',action='store_true');a=ap.parse_args()
p=read(a.plan);O=Path(p['output']);package=O/'package';target=Path(p['plugin']) if a.installed else package
old=Path(p['retained_r135_output'])/'baseline/Vanguard/body_skirmisher';modern=table(target/'units/Vanguard/shields/chevrons_white/body_skirmisher')
assert len(modern)==3288 and sum(k[1]=='1' for k in modern)==512
assert {(str(n),'0') for n in range(768,888)}<=set(modern)
oldrows=table(old);newrows=table(target/'units/Vanguard/body_skirmisher');retained=set(oldrows)-set(modern)
assert set(newrows)==set(oldrows)|set(modern)
for k in retained:assert newrows[k]==oldrows[k],('Legacy row changed',k)
for page in read(old/'manifest.json')['pages']:
 for k in ['name','mask']:assert sha(old/page[k])==sha(target/'units/Vanguard/body_skirmisher'/page[k])
banks=[]
for shape in ['kite','triangular']:
 for pattern in p['patterns']:
  root=target/'units/Vanguard/shields'
  if shape=='triangular':root=root/shape
  root=root/pattern['key']/'body_skirmisher';m=read(root/'manifest.json');rows=table(root)
  assert set(rows)==set(modern) and sha(root/'frames.tsv')==m['framesSha256']
  assert m['frames']==3288 and m['normal']==2776 and m['alternate']==512
  for page in m['pages']:
   for k,h in [('name','sha256'),('mask','maskSha256')]:
    file=root/page[k];assert sha(file)==page[h]
    with Image.open(file) as im:assert im.size==(page['width'],page['height']);im.verify()
  banks.append({'shape':shape,'paint':pattern['key'],'manifestSHA256':sha(root/'manifest.json'),'keys':len(rows)})
files=[]
for src in sorted(package.rglob('*')):
 if src.is_file():
  rel=src.relative_to(package).as_posix();assert sha(src)==sha(target/rel);files.append({'path':rel,'sha256':sha(src),'bytes':src.stat().st_size})
if a.installed:
 b=read(O/'build.json')
 for rel,key in [('ByzantineUnits.dll','dll'),('info.json','info')]:assert sha(target/rel)==sha(b[key])
 assert read(target/'info.json')['Version']==b['version']
result={'schema':'vanguard-r138-actual-graphics/1','passed':True,'installed':a.installed,'banks':banks,'files':files,
 'identicalKeys':3288,'preservedLegacyRows':len(retained),'gameStarted':False,'authorLiveAcceptance':'pending',
 'limits':'Actual byte/page/key/pivot contracts, not game feature activation. Legacy climb/throw/death banks retained.'}
(O/('installed_verification.json' if a.installed else 'package_verification.json')).write_text(json.dumps(result,indent=2)+'\n')
print('PASS18 actual banks;3288 identical keys; legacy rows/pages preserved; installed=',a.installed)
