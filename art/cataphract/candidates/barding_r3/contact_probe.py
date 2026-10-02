"""Inspect actual crossed triangles of a saved fit, without rebuilding source."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(R/'art/tools'))
import anim_cookbook as ac
out={};horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
hverts,htris=ac.world_mesh(horse)
ht=BVHTree.FromPolygons([Vector(v) for v in hverts],htris,all_triangles=True)
inv=horse.matrix_world.inverted()
for ob in bpy.data.objects:
 if not ob.name.startswith('Cataphract_R3_') or ob.type!='MESH':continue
 verts,tris=ac.world_mesh(ob);tree=BVHTree.FromPolygons([Vector(v) for v in verts],tris,all_triangles=True)
 ids=sorted({a for a,b in tree.overlap(ht)})
 centres=np.array([list(inv@(sum((Vector(verts[k]) for k in tris[i]),Vector())/3)) for i in ids])
 out[ob.name]={'triangles':len(ids),'centres':centres.tolist()}
 if len(centres):out[ob.name].update(min=centres.min(0).tolist(),max=centres.max(0).tolist(),z_histogram=np.histogram(centres[:,2],bins=[0,.6,.8,1,1.2,1.4,1.6,2])[0].tolist())
path=R/'art/cataphract/review/barding_r3/_work/crossed_triangles.json'
path.write_text(json.dumps(out,indent=2))
print('## crossings location',{k:{a:b for a,b in v.items() if a!='centres'} for k,v in out.items()},flush=True)
