"""Compose exact native static images; keep new poses and before/after separate."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];V=R/'art/hoplite/review/dig_pose_r31'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':sha(p)}
def font(n):return ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
def read(phase,view):
 m=json.loads((H/'out'/f'{phase}_review_cpu/render_manifest.json').read_text(encoding='utf-8'))
 row=m['records'][0]['views'][view];p=H/'out'/f'{phase}_review_cpu'/row['image']
 assert sha(p)==row['sha256']
 return p,m
V.mkdir(exist_ok=True)
new={}
for phase in ('start','finish'):
 for view in ('right','front34','left','game'):
  p,m=read(phase,view);dst=V/phase/view/'f00001.png';dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst);new[phase,view]=dst
def board(path,title,rows,columns):
 cell=480;cw=cell*len(columns);ch=100+len(rows)*(cell+28)
 im=Image.new('RGB',(cw,ch),'#edeae4');d=ImageDraw.Draw(im)
 d.text((18,13),title,font=font(23),fill='#292824')
 for i,col in enumerate(columns):d.text((i*cell+18,48),col,font=font(20),fill='#292824')
 for y,(label,images) in enumerate(rows):
  top=94+y*(cell+28)
  for x,p in enumerate(images):
   with Image.open(p) as src:im.paste(src.convert('RGB'),(x*cell,top))
  d.text((18,top+cell+4),label,font=font(16),fill='#292824')
 im.save(path);return rec(path)
outputs=[]
outputs.append(board(V/'lower_start_and_finish_side_oblique.png','Lower working hold · static poses',[
 ('Side · shield hidden for arm review',[new['start','right'],new['finish','right']]),
 ('Oblique · equipped',[new['start','front34'],new['finish','front34']])],['New start','New finish · same left grip station']))
outputs.append(board(V/'lower_start_and_finish_left_game.png','Lower working hold · static poses',[
 ('Opposite side · equipped',[new['start','left'],new['finish','left']]),
 ('Raised game-view angle · equipped',[new['start','game'],new['finish','game']])],['New start','New finish · same left grip station']))
old=R/'art/hoplite/review/dig_end_pose_r29'
for view in ('right','front34'):
 outputs.append(board(V/f'before_after_{view}.png','Previous hold → lower steady midpoint hold',[
 ('Starting hold · previous p14 / new lower start',[old/'start'/view/'f00001.png',new['start',view]]),
 ('Finish · previous R29 / new more upright finish',[old/'end'/view/'f00001.png',new['finish',view]])],['Previous','Revised']))
receipt={'schema':'hoplite_lower_hold_static_review_r31/1','scope':'Two static poses; no interpolation or new motion. Before/after uses pinned native p14/R29 review images, not a rendered R30 timeline.',
 'new_native_images':[rec(p) for p in new.values()],'boards':outputs,'old_native_images':[rec(old/phase/view/'f00001.png') for phase in ('start','end') for view in ('right','front34')],
 'render_manifests':[rec(H/'out'/f'{phase}_review_cpu/render_manifest.json') for phase in ('start','finish')],'left_axial_travel_between_poses_m':0.,
 'review_only_soil':True,'right_shield_hidden_diagnostic':True,'author_approved':False,'installed':False}
(V/'composite_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('R31_BOARDS_DONE',json.dumps({'new_images':len(new),'boards':[q['path'] for q in outputs]}))
