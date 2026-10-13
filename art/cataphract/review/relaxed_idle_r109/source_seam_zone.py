"""Native authored collar exclusion, inspected separately from trial geometry."""
from pathlib import Path
import bpy,sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H.parent/'cape_restore_r90/scene_receipt.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
ob=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];group=ob.vertex_groups['R90 Sewn Contact Exclusion']
w=np.array([next((x.weight for x in v.groups if x.group==group.index),0) for v in ob.data.vertices],dtype=np.float32)
assert np.array_equal(w,np.r_[np.ones(30),np.zeros(255)])
attr=ob.data.attributes.new(name='R109 Original Authored Sewn Zone',type='FLOAT',domain='POINT');attr.data.foreach_set('value',w)
bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
try:
    v=np.empty(len(me.vertices),dtype=np.float32);me.attributes[attr.name].data.foreach_get('value',v)
    zone=[p.index for p in me.polygons if np.all(v[list(p.vertices)]==1)]
    topology=c.digest([list(p.vertices) for p in me.polygons])
finally:ev.to_mesh_clear()
dest=H/'source_sewn_zone_N.json';assert not dest.exists()
dest.write_text(json.dumps({'source_sha256':rec['scene_sha256'],'native_polygon_topology_sha256':topology,'source_group':group.name,'source_weights_sha256':c.digest(w.tolist()),'exact_original_excluded_vertices':list(range(30)),'fully_authored_sewn_polygons':zone,'rule':'Every evaluated polygon vertex must have original authored exclusion weight exactly1; no coordinate/distance/height enlargement. Source scene not saved.'},indent=2)+'\n',encoding='utf8')
print('## R109 original native sewn region verified',len(zone),'polygons',flush=True)
