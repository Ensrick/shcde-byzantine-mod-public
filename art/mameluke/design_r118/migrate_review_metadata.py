"""Preserve generated metadata outside disposable roots so24h expiry works."""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r118').resolve();source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1';rows=[]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for suffix in ['116','118']:
 review=Path('C:/CodexArtReviews/shcde-mameluke-r'+suffix)
 for mode in ['Retention','Check']:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode',mode,'-ProtectPath',str(review),'-RequiredGiB','0.01'],check=True)
for p in (root/'jobs').glob('*/result.json'):
 assert p.resolve().is_relative_to(root) and not p.is_symlink();key=p.parent.name;target=source/(key+'_delivery.json');assert target.exists() and sha(p)==sha(target),('Preserve exact manifest before cleanup',p);rows.append({'removed_verified_generated_duplicate':str(p),'preserved':str(target),'sha256':sha(p)})
old=Path('C:/CodexArtReviews/shcde-mameluke-r116/index.html');new=old.with_name('review.html')
if old.exists():
 assert old.resolve().parent==Path('C:/CodexArtReviews/shcde-mameluke-r116').resolve() and not old.is_symlink();digest=sha(old)
 if new.exists():assert sha(new)==digest
 else:old.rename(new)
 rows.append({'generated_page':str(old),'disposable_page':str(new),'sha256':digest})
(H/'metadata_relocation.json').write_text(json.dumps({'files':rows,'reason':'The maintenance allowlist recognizes review.html as generated media; arbitrary JSON/index.html count as source and prevent24h expiry. Keep manifests in protected project source, generated pages under recognized disposable names.'},indent=2)+'\n')
for row in rows:
 if 'removed_verified_generated_duplicate' in row:Path(row['removed_verified_generated_duplicate']).unlink()
 elif old.exists():old.unlink()
for suffix in ['116','118']:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath','C:/CodexArtReviews/shcde-mameluke-r'+suffix],check=True)
print('Generated cache manifests preserved outside review roots; review page made expiry-compatible.')
