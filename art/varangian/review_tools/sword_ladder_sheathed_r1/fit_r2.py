"""Preserved R1 failure -> torso-clear pelvis mount; full actual checks follow."""
import bpy,bmesh,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
assert REVISION=='r2'
base=OUT.parent;r=json.loads((base/'manifest.json').read_text());candidate=base/r['candidate']
assert sha(candidate)==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc.frame_set(0);bpy.context.view_layer.update()
names=['Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard','Varangian climbing scabbard belt suspension']
props=[bpy.data.objects[n] for n in names]
parent=rig.matrix_world@rig.pose.bones['pelvis'].matrix
relative={o.name:parent.inverted()@o.matrix_world for o in props}
local=[]
for o in props:local.extend(relative[o.name]@v.co for v in o.data.vertices)
# Convex outer envelope conservatively screens locations; final checks use actual triangles.
bm=bmesh.new()
for p in local:bm.verts.new(p)
bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
for v in list(bm.verts):
    if not v.link_faces:bm.verts.remove(v)
bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.verts.ensure_lookup_table();bm.verts.index_update()
co=np.array([list(v.co) for v in bm.verts]);tri=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
restrot=rig.data.bones['pelvis'].matrix_local.to_3x3()
candidates=[(x,y,z) for x in (.04,.08,.12,.16,.20,.24) for y in (-.04,0,.04) for z in (0,-.04,-.08,-.12)]
shifts={c:restrot.inverted()@Vector(c) for c in candidates}
frames=range(0,145,6);cached=[]
for f in frames:
    sc.frame_set(f);bpy.context.view_layer.update();o=bpy.data.objects['Varangian_Armour_Torso'];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
    v=[e.matrix_world@x.co for x in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear()
    cached.append((f,rig.matrix_world@rig.pose.bones['pelvis'].matrix,BVHTree.FromPolygons(v,t,all_triangles=True)))
scores=[]
for c in candidates:
    count=0
    for f,p,body in cached:
        mat=np.array(p@Matrix.Translation(shifts[c]));v=co@mat[:3,:3].T+mat[:3,3]
        count+=len(body.overlap(BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True)))
    scores.append(dict(shift_upright_m=c,triangle_pairs=count))
    print('FIT_TEST',c,count,flush=True)
scores.sort(key=lambda x:(x['triangle_pairs'],sum(v*v for v in x['shift_upright_m']),abs(x['shift_upright_m'][2])))
record('fit_search.json',dict(source_candidate_sha256=r['candidate_sha256'],sampled_frames=list(frames),method='Actual torso versus conservative combined sheathed-gear convex envelope; full145 actual-body/cloth/ladder/floor checks follow',ranked=scores))
assert scores[0]['triangle_pairs']==0,'No torso-clear fitting in bounded search'
chosen=tuple(scores[0]['shift_upright_m']);shift=shifts[chosen]
sc.frame_set(0);bpy.context.view_layer.update();p=rig.matrix_world@rig.pose.bones['pelvis'].matrix
for o in props:
    expected=p@Matrix.Translation(shift)@relative[o.name];o.matrix_world=expected;bpy.context.view_layer.update()
    assert max(abs(x-y) for a,b in zip(o.matrix_world,expected) for x,y in zip(a,b))<1e-5
output=OUT/'Varangian_Sword_Four_Limb_Climb_R2.blend';assert not output.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=False)
r.update(candidate=output.name,candidate_sha256=sha(output),previous_candidate=str(candidate),previous_candidate_sha256=sha(candidate),sheath_fit_upright_shift_m=list(chosen),method=r['method']+' Gear mount fitted against actual Varangian torso; new R2 isolation after R1 contact failure.')
record('manifest.json',r)
for n in ('climb_setup.json','transfer_checks.json'):
    d=json.loads((base/n).read_text());d['candidate_sha256']=sha(output);record(n,d)
print('FIT_R2_READY',chosen,flush=True)
