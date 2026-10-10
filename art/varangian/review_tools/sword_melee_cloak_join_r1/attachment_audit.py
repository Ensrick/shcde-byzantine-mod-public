"""Actual live deformation versus named bone/rig assumptions, three phases."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA;bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
sc.frame_set(0);bpy.context.view_layer.update();mesh=bpy.data.meshes.new('Read only bone attachment probe');rest=rig.matrix_world@rig.data.bones['spine_03'].head_local;mesh.from_pydata([rest],[],[]);probe=bpy.data.objects.new('Read only bone attachment probe',mesh);sc.collection.objects.link(probe);g=probe.vertex_groups.new(name='spine_03');g.add([0],1,'REPLACE');arm=probe.modifiers.new('Actual armature probe','ARMATURE');arm.object=rig
rows=[]
for f in (0,24,54):
 sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=rig.evaluated_get(dg);p=probe.evaluated_get(dg);me=p.to_mesh();actual=list(p.matrix_world@me.vertices[0].co);p.to_mesh_clear()
 actor={}
 for name in ('Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only'):
  o=bpy.data.objects[name];e=o.evaluated_get(dg);m=e.to_mesh();co=np.array([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear();actor[name]={'bounds':[co.min(0).tolist(),co.max(0).tolist()],'modifiers':[{'name':mod.name,'type':mod.type,'object':getattr(getattr(mod,'object',None),'name',None),'viewport':mod.show_viewport,'render':mod.show_render} for mod in o.modifiers]}
 rows.append({'frame':f,'named_bone_deform':rig.data.bones['spine_03'].use_deform,'probe_armature_point':actual,'raw_spine_head':list(rig.matrix_world@rig.pose.bones['spine_03'].head),'evaluated_spine_head':list(ev.matrix_world@ev.pose.bones['spine_03'].head),'raw_spine_matrix':[list(row) for row in rig.matrix_world@rig.pose.bones['spine_03'].matrix],'actor':actor})
record('attachment_audit.json',{'source_sha256':SOURCE_SHA,'rows':rows,'scope':'Actual three-phase source bone/armature probe and actor bounds/modifiers; in-memory diagnostic only, no scene saved'})
print(json.dumps([{'frame':x['frame'],'deform':x['named_bone_deform'],'probe':x['probe_armature_point'],'raw':x['raw_spine_head'],'eval':x['evaluated_spine_head'],'torso_mods':x['actor']['Varangian_Armour_Torso']['modifiers']} for x in rows]),flush=True)
