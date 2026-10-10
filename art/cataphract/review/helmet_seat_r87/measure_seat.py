from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
r=json.loads((R/'art/cataphract/review/helmet_fit_r86/scene_receipt.json').read_text(encoding='utf-8'));rows={}
for body,ref in r['variants'].items():
 bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];row={}
 for name in ['Head','Neck','Spine2']:
  b=rig.pose.bones.get(name)
  if b:row[name]={'head_world':list(rig.matrix_world@b.head),'tail_world':list(rig.matrix_world@b.tail)}
 for name in ['CC0_Head_Only','Cataphract_Helmet','Cataphract_R83_Full_Original_Torso' if body=='scale' else 'Cataphract_Varangian_Torso_R1']:
  v,t=gk.world_mesh(bpy.data.objects[name]);v=v[np.unique(t)];row[name]={'bounds':[v.min(0).tolist(),v.max(0).tolist()]}
  # Actual central neck/collar band, explicitly not shoulder or skirt bounds.
  near=v[(abs(v[:,0])<.095)&(v[:,1]>-.49)&(v[:,1]<-.15)&(v[:,2]>1.87)&(v[:,2]<2.14)]
  row[name]['neck_band']={'count':len(near),'bounds':[near.min(0).tolist(),near.max(0).tolist()] if len(near) else None}
  row[name]['central_front']={}
  for maxy in [-.43,-.40,-.37,-.34]:
   a=v[(abs(v[:,0])<.03)&(v[:,1]<maxy)&(v[:,2]>1.93)&(v[:,2]<2.13)]
   row[name]['central_front'][str(maxy)]={'count':len(a),'z_range':[float(a[:,2].min()),float(a[:,2].max())] if len(a) else None}
 rows[body]=row
(H/'seat_measurements.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8');print('## actual head/collar',json.dumps(rows),flush=True)
