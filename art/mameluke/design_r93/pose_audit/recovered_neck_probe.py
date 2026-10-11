"""Diagnostic actual authored neck append + native posture, no native save."""
from pathlib import Path
import bpy,json,numpy as np,sys,math,hashlib
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent.parent/'design_r74')]
import append_authored_neck as a,idle as old
S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();r=bpy.data.objects[S['assembly']['actor_rig']];h=bpy.data.objects['CC0_Head_Only']
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):h.data.vertices[i].co=p
h.data.update();result=a.apply(h,source_floor=1.49)
disabled=[]
for m in h.modifiers:
 if m.type=='MASK':disabled.append(dict(name=m.name,group=m.vertex_group));m.show_viewport=False;m.show_render=False
bpy.context.view_layer.update();before_h=r.matrix_world@r.pose.bones['Head'].matrix;n=r.pose.bones['neck_01'];w=r.matrix_world@n.matrix;d=(r.matrix_world.to_3x3()@(n.tail-n.head)).normalized();angle=-math.atan2(-d.y,d.z);w=Matrix.Translation(w.translation)@Matrix.Rotation(angle,4,'X')@Matrix.Translation(-w.translation)@w;w.translation.z-=.020;n.matrix=r.matrix_world.inverted()@w;bpy.context.view_layer.update();hd=r.pose.bones['Head'];p=(r.matrix_world@hd.matrix).translation;d=before_h.to_3x3().col[1].normalized();target=before_h.copy();target.translation=p;target=Matrix.Translation(p)@Matrix.Rotation(-math.atan2(-d.y,d.z),4,'X')@Matrix.Translation(-p)@target;hd.matrix=r.matrix_world.inverted()@target;bpy.context.view_layer.update()
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,10);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R93 actual authored neck diagnostic')
keep={'CC0_Head_Only','CC0_Eyes','CC0_Eyebrows','Mameluke_R88_Cataphract_R83_Full_Original_Torso'}
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/recovered_neck');O.mkdir(parents=True,exist_ok=True);rows=[]
for key,dr in [('front',(0,1,-.02)),('side',(1,0,-.02)),('back',(0,-1,-.02))]:
 q=O/(key+'.png');assert not q.exists();old.gk.aim_camera(cam,(0,-.315,2.055),dr,.60);old.gk.render_png(cam,q,(600,600));rows.append(dict(key=key,file=str(q)));print('## recovered neck proof',key,flush=True)
assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['scene_sha256'];(H/'recovered_neck_probe.json').write_text(json.dumps(dict(append=result,disabled_masks=disabled,seat_mm=20,rows=rows,scope='Diagnostic only: original skin restored and actual source faces appended; source scalp MASK disabled only in memory. No native save and no fit/author verdict.'),indent=2))
