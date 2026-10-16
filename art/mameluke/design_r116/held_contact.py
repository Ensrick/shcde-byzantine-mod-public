from pathlib import Path
import json,subprocess
from PIL import Image,ImageDraw
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r116');maintenance='C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1';rows=[]
for mode in ['Retention','Check']:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode',mode,'-ProtectPath',str(root),'-RequiredGiB','0.01'],check=True)
for style in ['scale','lamellar']:
 canvas=Image.new('RGB',(1600,450),(42,46,51));draw=ImageDraw.Draw(canvas)
 for j,weapon in enumerate(['saber','lance']):
  with Image.open(root/style/(weapon+'_held_draw.webp')) as source:
   assert source.n_frames==8
   for i in range(8):
    source.seek(i);frame=source.convert('RGBA');frame.thumbnail((200,200),Image.Resampling.LANCZOS);canvas.paste(frame,(i*200,j*225),frame);draw.text((i*200+4,j*225+202),weapon+' gait '+str(i*3),fill='white')
 path=root/style/'held_draw_all_phases.webp';canvas.save(path,lossless=True,method=4);rows.append(str(path))
(H/'held_contact.json').write_text(json.dumps({'sheets':rows,'source':'Decoded verified lossless native clips; all8 held-draw gait phases per loadout, no raster corrections.'},indent=2)+'\n');subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',maintenance,'-Mode','Retention','-ProtectPath',str(root)],check=True)
