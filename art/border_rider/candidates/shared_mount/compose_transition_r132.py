import sys,json,subprocess
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
import compose_shoulder_draw_r127 as m
O=R/'art/border_rider/review/transition_r132';m.O=O
def main():
 keys='--keys' in sys.argv
 rec=json.loads((O/('key_frames.json' if keys else 'native_frames.json')).read_text())
 for p,d in rec['frames'].items():assert m.sha(O/p)==d
 outputs={}
 indices=[0,12,24,36,45,55,67,84] if keys else list(range(0,85,5))+[84]
 for view in ('left','right','quarter'):
  sheet=Image.new('RGB',(1600,430*((len(indices)+3)//4)),m.BG)
  for j,i in enumerate(indices):sheet.paste(m.panel(O/f'_work/frames/{view}/{i+1:03d}.png',f'{view} / {i/30:.2f}s',400),((j%4)*400,(j//4)*430))
  p=O/(view+('_keys.jpg' if keys else '_whole_cycle.jpg'));sheet.save(p,quality=95);outputs[p.name]=m.sha(p)
 if not keys:
  def grid(i):
   sheet=Image.new('RGB',(1800,630),m.BG)
   for j,view in enumerate(('left','right','quarter')):sheet.paste(m.panel(O/f'_work/frames/{view}/{i+1:03d}.png',f'{view} / {i/30:.2f}s'),(j*600,0))
   return sheet
  outputs['bow_to_spear_r132.mp4']=m.encode('bow_to_spear_r132.mp4',grid,'1800x630',85)
 (O/('key_media.json' if keys else 'media_receipt.json')).write_text(json.dumps(dict(outputs=outputs,source_frames_sha256=m.sha(O/('key_frames.json' if keys else 'native_frames.json')),composer_sha256=m.sha(__file__),fps=30,repeats=3 if not keys else None,author_review='pending',installed=False),indent=2)+'\n',newline='\n')
if __name__=='__main__':main()
