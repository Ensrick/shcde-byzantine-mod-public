import sys,json,hashlib
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def snapshot(p):
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];data={}
 for o in bpy.data.objects:
  if o.type=='MESH':
   mesh={'v':[list(v.co) for v in o.data.vertices],'polys':[list(p.vertices) for p in o.data.polygons],'uvs':[[list(t.uv) for t in layer.data] for layer in o.data.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]}
   data[o.name]=hashlib.sha256(json.dumps(mesh,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return {'meshes':data,'rests':{b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones},'start':{b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones},'tool':[list(r) for r in bpy.data.objects['B3_Shovel'].matrix_world]}
a=snapshot(H.parent/'dig_tgrip_motion_r44/out/hoplite_tgrip_motion.blend');b=snapshot(H/'out/hoplite_tgrip_motion.blend')
e=max(abs(a['start'][n][i][j]-b['start'][n][i][j]) for n in a['start'] for i in range(4) for j in range(4));e=max(e,max(abs(a['tool'][i][j]-b['tool'][i][j]) for i in range(4) for j in range(4)));r={'passed':a['meshes']==b['meshes'] and a['rests']==b['rests'] and e<2e-5,'mesh_count':len(b['meshes']),'meshes':b['meshes'],'source_start_error':e,'scope':'Direct saved R44/R45 source comparison, mesh local vertices/topology/UVs/weights and all rest matrices plus exact initial65-bone basis/tool. Materials retain native source and review renderer recipe.'};(H/'out/preservation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('PRESERVATION',r['passed'],e);assert r['passed']
