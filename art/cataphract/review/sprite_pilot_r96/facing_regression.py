"""Native baseline RED vs evaluated-mesh snapshot GREEN, read-only sources."""
from pathlib import Path
import bpy,json,sys,math,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
rec=json.loads((R/'art/cataphract/review/scale_movement_r92/walk_scene_receipt.json').read_text(encoding='utf8'));p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256']
def load():
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();return s,[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
s,objects=load();before={o.name:gk.world_mesh(o)[0] for o in objects};root=bpy.data.objects.new('Baseline_Root',None);s.collection.objects.link(root)
for o in list(s.objects):
 if o is not root and not o.parent and o.type not in ['LIGHT','CAMERA'] and o.name!='Ground':o.parent=root
theta=math.radians(135);root.rotation_euler.z=theta;bpy.context.view_layer.update();rot=np.array(Matrix.Rotation(theta,3,'Z'));red={o.name:float(np.abs(gk.world_mesh(o)[0]-before[o.name]@rot.T).max()) for o in objects};assert max(red.values())>4e-6
s,objects=load();green=[]
for frame in [0,32,64,96]:
 s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for o in objects:
  e=o.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);clone=bpy.data.objects.new('Green',mesh);s.collection.objects.link(clone);native=e.matrix_world.copy();clone.matrix_world=native;xyz=gk.world_mesh(o)[0]
  for f in range(8):
   theta=math.radians((3-f)*45);clone.matrix_world=Matrix.Rotation(theta,4,'Z')@native;bpy.context.view_layer.update();err=float(np.abs(gk.world_mesh(clone)[0]-xyz@np.array(Matrix.Rotation(theta,3,'Z')).T).max());assert err<4e-6,(o.name,frame,f,err);green.append(err)
  bpy.data.objects.remove(clone,do_unlink=True);bpy.data.meshes.remove(mesh)
(H/'facing_regression.json').write_text(json.dumps({'source_sha256':rec['scene_sha256'],'baseline_red_maximum':max(red.values()),'baseline_per_object':red,'snapshot_green_samples':len(green),'snapshot_green_maximum':max(green),'scope':'Four native phases x8facings xall visible mesh surfaces. Unsaved evaluated-mesh snapshot retains deformation/UV/material/attributes; no model or animation correction.'},indent=2)+'\n');assert c.sha(p)==rec['scene_sha256'];print('## R96 reproduced live-turn failure; snapshot-facing preservation PASS',len(green),max(green),flush=True)
