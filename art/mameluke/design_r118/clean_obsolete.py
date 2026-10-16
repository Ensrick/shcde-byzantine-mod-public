from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r118').resolve();source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1';version=hashlib.sha256(b''.join((H/p).read_bytes() for p in ['variant_scene.py','variant_materials.py','render_variant.py','palettes.json'])).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True);stale=[]
for p in source.glob('*_delivery.json'):
 data=json.loads(p.read_text());folder=root/'jobs'/data['key']
 if data.get('source_version')==version or not folder.exists():continue
 sheet=folder/'all.webp'
 if sheet.exists():stale.append((sheet.stat().st_mtime,data))
stale.sort(key=lambda r:r[0],reverse=True);keep={r[1]['key'] for r in stale[:2]};removed=[]
for _,data in stale:
 for row in data['deliverables']:
  p=Path(row['path']).resolve();assert p.is_relative_to(root) and p.suffix=='.webp' and not p.is_symlink()
  if p.name=='all.webp' and data['key'] in keep:continue
  assert sha(p)==row['sha256'];removed.append({'path':str(p),'sha256':row['sha256'],'reason':'Obsolete native recipe version; latest two compact pilot sheets retained, native sources/recipes/manifests remain outside review storage.'})
(H/'obsolete_variant_cleanup.json').write_text(json.dumps({'files':removed,'retained_pilot_sheets':sorted(keep)},indent=2)+'\n')
for row in removed:Path(row['path']).unlink()
subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True);print('Removed obsolete variant full frames:',len(removed))
