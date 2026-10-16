"""Bound pilot evidence to contact sheets; remove verified owned full frames."""
from pathlib import Path
import json,subprocess
import media
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r116');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1'
subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True)
subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Check','-ProtectPath',str(root),'-RequiredGiB','0.01'],check=True)
relocated=json.loads((H/'media_relocation.json').read_text());delivered=[]
for name in ['pilot','pilot2']:
 rows=[{**r,'label':Path(r['path']).stem} for r in relocated['files'] if r.get('path') and name in Path(r['path']).relative_to(root).parts]
 if not rows:continue
 delivered.append(media.sheet(rows,root/'pilot_evidence'/(name+'.webp'),4,220));media.cleanup(rows,root,H/(name+'_cleanup.json'))
(H/'pilot_evidence.json').write_text(json.dumps({'deliverables':delivered,'purpose':'Compact original-camera clock-transport pilot evidence. pilot1 wrong-clock root rejected, pilot2 corrected. Original source scenes/recipes/readbacks retained outside review root.'},indent=2)+'\n')
subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True)
