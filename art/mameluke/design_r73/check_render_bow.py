"""Verify the licensed local render-only bow, without embedding its model."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/shared_gear/recurve_bow'),str(R/'art/cataphract/review/shield_collision_r71')]
import bulk_surface,recurve_bow as rb
from contact_geometry import crossing_pairs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();S=json.loads((H/'scene_receipt.json').read_text())
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];original_bow_data=bow.data;rb.use_model(bow,'bow','cavalry')
P=json.loads((H.parent/'design_r72/scene_receipt.json').read_text());prop_names=list(dict.fromkeys(['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42',S['arrow']]+P['floor_fit']['objects']))
props=[bpy.data.objects[n] for n in prop_names]
obs=[bow]+props;s.frame_set(1);bpy.context.view_layer.update();cache={};proof=[]
for o in obs:
    v,t=bulk_surface.surface(o);t=np.array(t,dtype=np.int32);m=np.asarray(o.matrix_world.inverted(),dtype=np.float64);cache[o.name]=((np.column_stack([v,np.ones(len(v))])@m.T)[:,:3],t,np.unique(t))
def surface(o):
    v,t,used=cache[o.name];m=np.asarray(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world,dtype=np.float64);return v@m[:3,:3].T+m[:3,3],t,used
for f in [1,14,15,32.5,40.5,73,193,233]:
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    for o in obs:
        a,t=bulk_surface.surface(o);v,u,used=surface(o);err=float(np.max(np.abs(a-v)));assert err<3e-6 and np.array_equal(t,u),(f,o.name,err);proof.append({'frame':f,'object':o.name,'actual_native_error_m':err})
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(1);bpy.context.view_layer.update();pose=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])
states=[(m,m.show_viewport) for o in s.objects if o.type=='MESH' for m in o.modifiers]
for m,state in states:m.show_viewport=False
bpy.context.view_layer.update();assert np.max(np.abs(pose-np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])))<2e-6
rows=[];faults=[]
for i in range(465):
    f=1+i/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();bv,bt,used=surface(bow);blo,bhi=bv[used].min(0),bv[used].max(0);tree=None;hits={}
    for o in props:
        av,at,au=surface(o);alo,ahi=av[au].min(0),av[au].max(0)
        if np.any(ahi<blo) or np.any(bhi<alo):continue
        if tree is None:tree=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
        other=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True);count=crossing_pairs(av,at,bv,bt,other.overlap(tree))
        if count:hits[o.name]=count
    row={'frame':f,'bow_minimum_rendered_z_m':float(blo[2]),'prop_bow_crossings':hits};rows.append(row)
    if blo[2]<-.002 or hits:faults.append(row)
# This check never saves. Restore only our swapped bow; the general helper's
# global strip also matches inherited unrelated gear_model-tagged assets.
# Do not modify/remove that protected gear to satisfy a global helper.
bow.data=original_bow_data;assert bow.data==original_bow_data and sha(S['scene'])==S['sha256']
(H/'render_bow_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'private_bow_source_sha256':sha(rb.MODEL_BLEND),'private_bow_data_sha256':sha(rb.MODEL_DATA),'samples':len(rows),'native_cache_proof':proof,'checks':rows,'failed_samples':faults,'scope':'Actual licensed render-only bow versus released props/floor; no source model saved or redistributed; not general rider/horse self-contact','installed':False},indent=2))
print('## actual render-only bow coverage',len(rows),'failures',len(faults),flush=True);assert not faults,faults[:5]
