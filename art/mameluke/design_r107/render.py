from pathlib import Path
import sys,json,bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
sys.path.insert(0,str(H.parent/'design_r93'));import fit
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107')
VIEWS={'game':{'direction':[-.7,1,-.7047458170621991],'target':[0,-.3,1.15],'ortho_m':3.35},'quarter':{'direction':[-.7,1,-.28],'target':[0,-.3,1.13],'ortho_m':3.3},'side':{'direction':[1,0,-.16],'target':[0,-.3,1.15],'ortho_m':3.35},'front':{'direction':[0,1,-.16],'target':[0,-.3,1.15],'ortho_m':3.35},'back':{'direction':[0,-1,-.16],'target':[0,-.3,1.15],'ortho_m':3.35},'arm':{'direction':[1,.3,-.12],'target':[-.35,-.4,1.9],'ortho_m':.95},'arm_front':{'direction':[0,1,-.14],'target':[-.3,-.4,1.84],'ortho_m':1.0},'arm_quarter':{'direction':[.7,1,-.28],'target':[-.3,-.4,1.84],'ortho_m':1.0}}
def run(stage):
 S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1)
 config=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/hoplite/sprites/sprite_config.json');assert a.g.sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
 cam=fit.setup_render(8 if stage=='proofs' else 4);scene=bpy.context.scene;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.cycles.use_denoising=True;scene.render.use_persistent_data=True
 out=O/stage;assert not out.exists();out.mkdir(parents=True);rows=[]
 shots=([(v,f) for v in ['game','quarter','side','front','back'] for f in [1,69,193]]+[(v,f) for v in ['arm','arm_front','arm_quarter'] for f in [69,193]]+[('arm_unobstructed',69)]) if stage=='proofs' else [(v,f) for v in ['game','quarter','side'] for f in range(1,289,4)]
 for view,phase in shots:
  a.frame(phase);camera=dict(VIEWS['arm_front' if view=='arm_unobstructed' else view]);shield=bpy.data.objects[a.SHIELD];hidden=shield.hide_render
  if view=='arm_unobstructed':shield.hide_render=True
  fit.old.gk.aim_camera(cam,camera['target'],camera['direction'],camera['ortho_m']);file=out/(view+'_'+str(phase).zfill(3)+'.png');fit.old.gk.render_png(cam,file,(640,640) if stage=='proofs' else (416,416));shield.hide_render=hidden
  rows.append({'view':view,'frame':phase,'seconds':(phase-1)/40,'path':str(file),'sha256':a.g.sha(file),'camera':camera,'diagnostic_shield_hidden':view=='arm_unobstructed'})
  (H/(stage+'_progress.json')).write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## native look-around review',stage,view,phase,flush=True)
 (H/(stage+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':S['scene_sha256'],'lighting_config_sha256':a.g.sha(config),'renderer':'Cycles CPU2, original production materials and hoplite-b lighting, denoise. No raster anatomy reconstruction.','images':rows,'native_fps':40,'review_frame_duration_ms':100 if stage=='loops' else None,'author_review':'pending','installed':False},indent=2),encoding='utf-8')
