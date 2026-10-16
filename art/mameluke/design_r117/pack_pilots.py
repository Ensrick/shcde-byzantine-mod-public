from pathlib import Path
import sys,json,subprocess,shutil
H=Path(__file__).parent;sys.path.insert(0,str(H.parent/'design_r116'));import media
root=Path('C:/CodexArtReviews/shcde-mameluke-r117');source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r117');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1';rows=[];delivered=[]
for mode in ['Retention','Check']:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode',mode,'-ProtectPath',str(root),'-RequiredGiB','0.02'],check=True)
for name in ['pilot','pilot_current_palette']:
 folder=source/name
 if not folder.exists():continue
 assert folder.resolve().is_relative_to(source.resolve()) and not folder.is_symlink();images=[]
 for p in folder.glob('*.png'):
  assert not p.is_symlink();digest=media.sha(p);dest=root/'pilot_evidence'/name/p.name;dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();shutil.move(str(p),str(dest));assert media.sha(dest)==digest;row={'old':str(p),'path':str(dest),'sha256':digest,'label':p.stem};images.append(row);rows.append(row)
 if images:delivered.append(media.sheet(images,root/'pilot_evidence'/(name+'.webp'),5,190));media.cleanup(images,root,H/(name+'_cleanup.json'))
(H/'pilot_evidence.json').write_text(json.dumps({'relocated':rows,'deliverables':delivered,'scope':'Two compact historical pilot sheets; full-action current-outfit clips supersede their full-frame PNGs. No source/native/model/texture changes.'},indent=2)+'\n');subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True)
