"""Native single-pose visual diagnosis of L fitting (not a final preview)."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_l as sling,render_sprites as rs,gear_kit as gk
row=json.loads((O/'fitting_manifest.json').read_bytes())['sources'][1]
bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));read.frame(751)
ref=np.load(P/'_work/body_reference.npz')['points'];chest,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,chest);guide,_=geo.world(bpy.data.objects[row['guide']]);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis)
p,f,rp,rf,info=sling.fit(guide[0],axis,rot,off,bpy.data.objects,geo.world,shapes)
mat=bpy.data.objects[row['new_parts'][2]].data.materials[0]
for name in row['new_parts'][1:]:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
for name,points,faces in [('R152_L_Fit',p,f),('R152_L_Collars',rp,rf)]:
 m=bpy.data.meshes.new(name);m.from_pydata(points,[],faces);m.materials.append(mat);ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
bpy.context.scene.cycles.device='GPU';cam=gk.ensure_camera('R152_L_Diagnosis')
for view,direction in {'right':(1,0,-.15),'rear':(0,-1,-.16),'front_quarter':(1,1,-.5)}.items():
 gk.aim_camera(cam,Vector((0,-.12,1.9)),Vector(direction),1.65);dest=O/'_work'/('l_'+view+'.png');assert not dest.exists();gk.render_png(cam,dest,(500,650))
