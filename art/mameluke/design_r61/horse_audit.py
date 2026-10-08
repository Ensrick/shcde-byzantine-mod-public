"""Read-only actual saved-pose lance/horse audit; no zero-contact acceptance claim."""
from pathlib import Path
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
lance=bpy.data.objects['Mameluke_Arabic_Lance_R42']
horse=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Kenchoo_Body_CC0_Gaits_PROOF') and not o.hide_render]
assert len(horse)==1,[o.name for o in horse]
def tree(ob):
    dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.loop_triangles],all_triangles=True)
    ev.to_mesh_clear();return t
ht=tree(horse[0]);lt=tree(lance)
samples=[]
for j in range(41):
    z=.045+(2.62-.045)*j/40;p=lance.matrix_world@Vector((0,0,z));hit,n,idx,dist=ht.find_nearest(p)
    samples.append(dict(shaft_z_m=z,nearest_distance_m=dist,normal_signed_distance_m=(p-hit).dot(n)))
armor=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and ('Quarter_Armor' in o.name or o.name.startswith('Mameluke_R56_'))]
r=dict(scope='Actual saved initial riding pose only; surface crossings plus nearest outward-normal signs at 41 shaft centerline points. Not a complete moving containment test or author acceptance.',horse=horse[0].name,horse_triangle_pairs=len(lt.overlap(ht)),barding_triangle_pairs={o.name:len(lt.overlap(tree(o))) for o in armor},shaft_samples=samples,installed=False)
(H/'saved_pose_horse_audit.json').write_text(json.dumps(r,indent=2));print('## R61 saved horse audit',r['horse_triangle_pairs'],r['barding_triangle_pairs'],'negative-centerline',sum(p['normal_signed_distance_m']<-.002 for p in samples),flush=True)
