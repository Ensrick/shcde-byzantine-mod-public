"""Name the original anatomy and chest directions at the connector failure."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;data=np.load(folder/'sewn_display.npz');N=data['positions'].shape[1];bridge={frozenset(map(int,f)) for f in data['bridge']}
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];body=bpy.data.objects['Male_Peasant_Body']
sc.frame_set(120);bpy.context.view_layer.update();start=rig.matrix_world@rig.pose.bones['spine_03'].matrix
local={n:start.inverted().to_3x3()@Vector(axis) for n,axis in [('rear',(0,1,0)),('left',(-1,0,0)),('up',(0,0,1))]}
q0,t0=gk.world_mesh(body);sc.frame_set(270);bpy.context.view_layer.update();q,t=gk.world_mesh(body);v,tri=gk.world_mesh(ob)
faces=[f for f in tri if frozenset(int(i)%N for i in f) in bridge];tree=BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True);pairs=tree.overlap(gk.world_bvh(body));ids=sorted({int(x) for i,j in pairs for x in t[j]})
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
axes={n:list((chest.to_3x3()@axis).normalized()) for n,axis in local.items()}
out=dict(frame=270,chest_directions=axes,source_body_contact_vertices=[dict(index=i,standing=q0[i].tolist(),fall=q[i].tolist()) for i in ids],connector_vertices={str(i):v[i].tolist() for i in [686,687,688,689,690,1492,1493,1494]},scope='Sparse failure localization only, no acceptance or scene saves')
(folder/'join_anatomy_diagnosis.json').write_text(json.dumps(out,indent=2));print('## Join anatomy',json.dumps(out),flush=True)
