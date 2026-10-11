from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'design_r74')]
import assembly,idle as old
out=assembly.apply();print('## R92 complete source assembly',json.dumps({k:v for k,v in out.items() if k not in ['lower_neck_changed','lower_neck_original','reparented_objects','retargeted_skin_objects']}),flush=True)
s=bpy.context.scene;cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,10);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';r=bpy.data.objects[out['actor_rig']];target=r.matrix_world@r.pose.bones['Head'].head+Vector((0,0,-.015));cam=old.gk.ensure_camera('R92 complete donor body review')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r92/trial');O.mkdir(parents=True,exist_ok=True);rows=[]
for n,d in [('front',(0,1,-.06)),('right',(1,0,-.06)),('left',(-1,0,-.06)),('back',(0,-1,-.06)),('quarter',(-.7,1,-.20))]:
 old.gk.aim_camera(cam,target,d,.96);p=O/(n+'.png');assert not p.exists();old.gk.render_png(cam,p,(560,560));rows.append(dict(name=n,file=str(p),sha256=old.sha(p)));print('## R92 assembly trial view',n,flush=True)
# Unconcealed interface proof on this exact same assembled pose.
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in ['CC0_Head_Only',assembly.TORSO]
old.gk.aim_camera(cam,(0,-.315,2.04),(1,0,-.08),.54);p=O/'unconcealed_neck.png';assert not p.exists();old.gk.render_png(cam,p,(480,480));rows.append(dict(name='unconcealed_neck',file=str(p),sha256=old.sha(p)));print('## R92 unhidden actual neck connection',flush=True)
(H/'trial_receipt.json').write_text(json.dumps(dict(assembly=out,rows=rows,scope='Native in-memory static assembly, original fitted Cataphract body/carrier plus Mameluke face/kit. No source save or motion certification.'),indent=2))
