"""Reduce selected glow only; preserve approved R10 model/camera and other states."""
from pathlib import Path
import json,hashlib,copy
from PIL import Image,ImageFilter,ImageDraw
from finish_gui_r1 import finish_body,panel,FONT,SMALL,BG

HERE=Path(__file__).resolve().parent
OUT=HERE/'_native/gui_r11';OUT.mkdir(parents=True,exist_ok=True)
GUI=HERE/'gui/r11';GUI.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
baseline=json.loads((HERE/'gui/r10/manifest.json').read_text())
for item in baseline['assets']:assert sha(HERE/item['source'])==item['sha256']
def load(path):return Image.open(path).convert('RGBA')
def softer(body):
 a=body.getchannel('A');expanded=a.filter(ImageFilter.MaxFilter(3))
 glow=expanded.filter(ImageFilter.GaussianBlur(1.1)).point(lambda v:round(v*.18))
 rim=expanded.filter(ImageFilter.GaussianBlur(.35)).point(lambda v:round(v*.50))
 out=Image.new('RGBA',body.size,(242,208,133,0));out.putalpha(glow)
 core=Image.new('RGBA',body.size,(250,242,212,0));core.putalpha(rim)
 out.alpha_composite(core);out.alpha_composite(body);return out
medium=finish_body(load(HERE/'review/gui_r10/normal_50mm_raw.png').resize((100,100),Image.Resampling.LANCZOS),midtone_gamma=1,saturation=1,sharp_amount=.65)
heavy=load(HERE/'_native/gui_reference/UISprites_I041.png')
heavy_contour=heavy.copy();heavy_contour.putalpha(heavy.getchannel('A').point(lambda v:0 if v<96 else v))
selected={'medium':softer(medium),'heavy':softer(heavy_contour)}
selected['heavy'].alpha_composite(heavy)
new=copy.deepcopy(baseline)
new.update({'revision':'GUI R11','status':'author-directed softer highlight; pending in-game verdict',
 'author_direction':"The highlight around it is a bit extreme",
 'baseline_manifest_sha256':sha(HERE/'gui/r10/manifest.json'),
 'scope':'Only selected-state contour softened: core opacity 50%, warm-white instead of full white, outer glow opacity 18%. Approved R10 model/camera and normal/hover pixels unchanged.'})
for item in new['assets']:
 if 'selected' not in item['path']:continue
 if 'button' in item['path']:
  name='heavy' if 'heavy_' in item['path'] else 'medium'
  im=load(HERE/'_native/gui_r9/UI-Buttons_N018.png');im.alpha_composite(selected[name],(7,7))
  path=OUT/Path(item['path']).name
 else:
  im=selected['medium'];path=GUI/'medium_armor_selected.png'
 im.save(path);item['source']=str(path.relative_to(HERE)).replace('\\','/');item['sha256']=sha(path)
 item.pop('review_source',None)
sheet=Image.new('RGB',(750,375),BG[:3]);d=ImageDraw.Draw(sheet)
for i,(label,path) in enumerate([('Normal',HERE/'_native/gui_r10/approved/medium_button_normal.png'),('Previous selection',HERE/'_native/gui_r10/approved/medium_button_selected.png'),('Softer selection',OUT/'medium_button_selected.png')]):
 im=load(path);d.text((15+i*250,12),label,font=FONT,fill='white');sheet.paste(panel(im,2),(12+i*250,42));sheet.paste(panel(im.resize((57,57),Image.Resampling.LANCZOS)),(95+i*250,300))
sheet.save(OUT/'softer_highlight.png')
(GUI/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
print('R11 selected contour softened; all normal/hover image hashes remain R10. Not installed.')
