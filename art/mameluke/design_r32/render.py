"""Matched R31/R32 front quarter and R32 opposite-side/detail views."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);out.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();receipt=[]
for state in ('before','after'):
 p=Path(m['source'] if state=='before' else m['candidate']);assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False;cam=gk.ensure_camera('Mameluke_R32_Review')
 def render(label,target,d,size,res):
  gk.aim_camera(cam,Vector(target),Vector(d).normalized(),size);dest=out/f'{state}_{label}.png';gk.render_png(cam,dest,res);receipt.append({'state':state,'view':label,'path':str(dest),'sha256':sha(dest)});print('## R32 rendered',state,label,flush=True)
 render('shield_side',(0,-.05,1.36),(-.7071,.7071,-.08),3.4,(800,950))
 render('detail',(0,-.20,1.85),(-.6,1,-.14),1.55,(900,900))
 if state=='after':render('sword_side',(0,-.05,1.36),(.7071,.7071,-.08),3.4,(800,950))
 assert sha(p)==m['source_sha256' if state=='before' else 'candidate_sha256']
(out/'media_receipt.json').write_text(json.dumps({'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'views':receipt,'renderer':'Cycles24 production hoplite-b lights, Standard display. Matching source and variant camera/lighting; no painted pixels.'},indent=2))
