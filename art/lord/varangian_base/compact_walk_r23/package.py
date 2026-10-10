"""Create full-loop30fps GIFs and all-frame sheets from real Blender output."""
import json,hashlib,shutil,sys
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);dest=Path('C:/Users/danjo/Downloads/Lord_Compact_Carry_Walk_R23');dest.mkdir(exist_ok=True);own=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();audit=json.loads((root/'audit.json').read_text());media={}
baseline=json.loads(Path('C:/CodexArtBackups/lord-varangian/compact_walk_r23/source_contacts_v1/contacts.json').read_text())
comparison={n:dict(source_max=max(r['cape_contacts'][n] for r in baseline['rows']),candidate_max=max(r['cape_contacts'][n] for r in audit['cape_contacts'])) for n in audit['cape_contacts'][0]['cape_contacts']}
views=[sys.argv[2]] if len(sys.argv)>2 else ['front','quarter','side']
for view in views:
 paths=sorted((root/view).glob('frame_*.png'));assert len(paths)==60
 images=[Image.open(p).convert('RGB') for p in paths];palettes=[im.quantize(colors=256) for im in images];duration=[round((i+1)*1000/30/10)*10-round(i*1000/30/10)*10 for i in range(60)]
 gif=dest/('Lord_Compact_Carry_Walk_R23_'+view+'.gif');palettes[0].save(gif,save_all=True,append_images=palettes[1:],duration=duration,loop=0,disposal=2,optimize=False);assert Image.open(gif).n_frames==60
 canvas=Image.new('RGB',(2080,2400),(35,35,35));draw=ImageDraw.Draw(canvas)
 for i,im in enumerate(images):
  x=(i%8)*260;y=(i//8)*300;small=im.copy();small.thumbnail((250,274));canvas.paste(small,(x+(260-small.width)//2,y+22));draw.text((x+6,y+5),f'{view} {240+2*i} / {i/30:.2f}s',fill='white')
 sheet=dest/(view+'_all_frames.png');canvas.save(sheet)
 media[view]=dict(gif=str(gif),gif_sha256=sha(gif),frames=60,fps=30,sheet=str(sheet),sheet_sha256=sha(sheet),render_hashes={p.name:sha(p) for p in paths})
if len(sys.argv)>2:
 print('Complete single-view preview packaged',views);sys.exit(0)
for p in own.glob('*.py'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
report=dict(status='PROPOSED walking motion; author review pending; cape clearance FAILED',audit=audit,cape_clearance=dict(status='FAILED compared with source; requires cloth/garment fitting before export',comparison=comparison,source_comparison_sha256=sha(Path('C:/CodexArtBackups/lord-varangian/compact_walk_r23/source_contacts_v1/contacts.json'))),media=media,recipes={p.name:sha(p) for p in own.glob('*.py')},installation='No sprites/export/install; cape clearance blocks promotion',review='Actual all-frame sheets must be inspected before delivery; see VISUAL_INSPECTION.json')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(report,indent=2)+'\n');shutil.copy2(own/'PROPOSED_REVIEW.json',dest/'Review.json');print('Three complete walking GIFs packaged',dest)
