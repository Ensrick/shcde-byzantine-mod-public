"""Character unchanged; real shovel has exactly one rigid 180-degree axial roll."""
import json,hashlib,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def snapshot(p,undo_tool_roll=False):
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];data={};raw={}
 for o in bpy.data.objects:
  if o.type=='MESH':
   verts=[list(v.co) for v in o.data.vertices]
   if undo_tool_roll and o.name=='B3_Shovel':verts=[list(Matrix.Rotation(-math.pi,3,'Z')@Vector(v)) for v in verts]
   mesh={'v':verts,'polys':[list(p.vertices) for p in o.data.polygons],'uvs':[[list(t.uv) for t in layer.data] for layer in o.data.uv_layers],'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]}
   raw[o.name]=mesh;data[o.name]=hashlib.sha256(json.dumps(mesh,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return {'meshes':data,'raw':raw,'rests':{b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones},'start':{b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones},'tool':[list(r) for r in bpy.data.objects['B3_Shovel'].matrix_world]}
a=snapshot(H.parent/'dig_tgrip_amplitude_r45/out/hoplite_tgrip_motion.blend');b=snapshot(H/'out/hoplite_tgrip_motion.blend',True)
e=max(abs(a['start'][n][i][j]-b['start'][n][i][j]) for n in a['start'] for i in range(4) for j in range(4));e=max(e,max(abs(a['tool'][i][j]-b['tool'][i][j]) for i in range(4) for j in range(4)))
character=all(v==b['meshes'].get(n) for n,v in a['meshes'].items() if n!='B3_Shovel')
x,y=a['raw']['B3_Shovel'],b['raw']['B3_Shovel'];tool_error=max(abs(v[i]-w[i]) for v,w in zip(x['v'],y['v']) for i in range(3));tool_match=all(x[k]==y[k] for k in ('polys','uvs','weights')) and tool_error<2e-6
r={'passed':character and tool_match and a['rests']==b['rests'] and e<2e-5,'character_meshes_identical':character,'tool_rigid_roll_verified':tool_match,'tool_inverse_roll_error_m':tool_error,'mesh_count':len(b['meshes']),'meshes':b['meshes'],'source_start_error':e,'scope':'Saved R45/R46 native comparison. All character local vertices/topology/UVs/weights and rest matrices identical; initial65-bone basis/tool unchanged. Actual shovel vertices rigidly rolled 180 degrees around local shaft Z, reversing downward scoop, with unchanged topology/UV/weights and dimensions.'}
(H/'out/preservation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('PRESERVATION',r['passed'],e,tool_error);assert r['passed']
