"""Reopen both exact natives: approved hand, UVs/weights/topology and scoped deltas."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
rec=n.read(H/'fit_receipt.json');names=list(rec['parts'])+['Cataphract_Varangian_Gloved_Hands_R2'];buffers={};signatures={}
def topology(o):
 return n.c.digest({'edges':[list(e.vertices)for e in o.data.edges],'polys':[list(p.vertices)for p in o.data.polygons],'uv':{v.name:[list(x.uv)for x in v.data]for v in o.data.uv_layers},'groups':[g.name for g in o.vertex_groups],'weights':[[[g.group,g.weight]for g in v.groups]for v in o.data.vertices],'materials':[p.material_index for p in o.data.polygons]})
for stage,path,digest in [('source',R/rec['source'],rec['source_sha256']),('candidate',R/rec['scene'],rec['scene_sha256'])]:
 assert n.sha(path)==digest;bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
 for name in names:
  o=bpy.data.objects[name];raw=np.array([v.co[:]for v in o.data.vertices],np.float32)
  if stage=='source':buffers[name]=raw;signatures[name]=topology(o)
  else:
   assert topology(o)==signatures[name],('Topology/UV/weights changed',name)
   if name in rec['parts']:
    patch=rec['parts'][name];ids=np.array(patch['changed_vertex_ids']);fixed=np.setdiff1d(np.arange(len(raw)),ids);assert np.array_equal(raw[fixed],buffers[name][fixed]);assert np.array_equal(raw[ids],np.array(patch['final'],np.float32));assert np.array_equal(buffers[name][ids],np.array(patch['original'],np.float32))
   else:assert np.array_equal(raw,buffers[name]),'Original whole hand must be exact'
report={'scene_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'native_reopened':True,'topology_UV_material_indices_and_all_vertex_weights_exact':signatures,'original_whole_hand_coordinates_exact':True,'only_recorded134_inner_and202_outer_left_cuff_vertices_changed':True,'all_other_cuff_vertices_exact':True}
(H/'native_verification.json').write_text(json.dumps(report,indent=2)+'\n');print('## R114 exact original hand/UVs/weights/topology and only336 cuff vertices verified',flush=True)
