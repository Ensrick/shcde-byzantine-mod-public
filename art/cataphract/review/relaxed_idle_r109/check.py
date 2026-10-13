"""Reopen source/candidate; actual equipped half-phase contact/preservation."""
from pathlib import Path
import bpy,sys,json,numpy as np,math
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
def evaluated_surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co)
        m=np.array(ev.matrix_world);q=co.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        me.calc_loop_triangles();t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t)
        owners=np.empty(len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('polygon_index',owners)
        polygons=c.digest([list(p.vertices) for p in me.polygons])
        return q,t.reshape(-1,3),owners,polygons
    finally:ev.to_mesh_clear()
mode=sys.argv[-1];rec=read(H/f'{mode}_scene_receipt.json');reference=read(W/f'{mode}_protected.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
fit=read(H/f'{mode}_fit_receipt_N.json')
# Keep the accepted static tucked shoulder seam distinct from free cape contact.
# The allowance is the EXACT rendered triangle set of the actual approved R90
# source, not an enlarged distance/height tolerance on this trial.
static=read(H.parent/'cape_restore_r90/scene_receipt.json');sp=R/static['scene'];assert sha(sp)==static['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(sp));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
q0,t0,owners0,polygons0=evaluated_surface(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'])
v0,f0=gk.world_mesh(bpy.data.objects['Cataphract_R83_Full_Original_Torso'])
baseline_pairs=BVHTree.FromPolygons(q0.tolist(),t0.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(v0.tolist(),f0.tolist(),all_triangles=True))
baseline_triangle_ids={a for a,b in baseline_pairs}
assert baseline_triangle_ids==set(read(H.parent/'cape_restore_r90/contact_locations.json')['triangles'])
# Blender triangulates a deformed quad along its better diagonal. Stable native
# polygon identity is the contact-region key; triangle vertex triples are not.
allowed_seam={int(owners0[a]) for a,b in baseline_pairs}
triangulation_differences=[]
source_path=R/reference['source']['scene'];assert sha(source_path)==reference['source']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source_path));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
source_states={o.name:c.state(o) for o in bpy.context.scene.objects}
source_visible={o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()}
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
actual=protected();faults=[]
for field,expected in reference['assets'].items():
    for name,value in expected.items():
        if actual[field].get(name)!=value:faults.append({'field':field,'name':name})
assert not faults,faults
for name,expected in source_states.items():
    now=c.state(bpy.data.objects[name]);expected=dict(expected)
    if name in ['R97_Cataphract_Native_Cloth_Cloak_R1','R97_Cataphract_Plume']:
        expected['hide_render']=True
    if name=='R97_Cataphract_Helmet':
        assert [graph(slot.material) for slot in bpy.data.objects[name].material_slots]==reference['helmet_graphs']
        now['materials']=expected['materials']
    assert now==expected,('Protected attachment/visibility changed',name)
actual_visible={o.name for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()}
assert actual_visible==(source_visible-{'R97_Cataphract_Native_Cloth_Cloak_R1','R97_Cataphract_Plume'}|{'R109_Current_Idle_Cloth','R109_Current_Idle_Plume'})
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];setup=json.loads(rig['cataphract_arm_guard_setup'])
cape=bpy.data.objects['R109_Current_Idle_Cloth'];plume=bpy.data.objects['R109_Current_Idle_Plume']
assert cape.data.uv_layers.keys()==bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1'].data.uv_layers.keys()
rest=next(m for m in cape.modifiers if m.type=='CLOTH').settings.rest_shape_key
assert rest is not None and c.digest([list(v.co) for v in rest.data])==fit['physical_pattern_sha256']
assert sha(R/fit['cache'])==fit['cache_sha256']
cloth=np.load(R/fit['cache'])['last_cycle'];plume_cache=np.load(W/'head_turn_plume_A.npz')['raw'];plume_source=np.load(W/f'{mode}_input_A.npz')['plume']
targets=fit['colliders'];targets=list(dict.fromkeys(targets+['R97_Cataphract_Helmet','Cataphract_Mace','Cataphract_R10_Leather_Reins']))
cape_rows=[];plume_rows=[];poses=[]
for phase in range(289):
    f=phase/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();safe_pose.require_safe(rig,setup)
    if phase%2==0:
        assert all(c.rig_hash(bpy.data.objects[n])==v for n,v in reference['rigs'][phase//2].items()),f
        assert np.max(np.abs(raw(cape)-cloth[phase//2]))<3e-6,f
        assert np.max(np.abs(raw(plume)-plume_cache[phase//2]))<3e-6,f
        assert np.max(np.abs(raw(plume)[list(range(10))+[50]]-plume_source[phase//2,list(range(10))+[50]]))<4e-6,f
    trees=gk.FrameTrees();cq,ct,owners,polygons=evaluated_surface(cape)
    assert polygons==polygons0 and len(cq)==len(q0)
    if not np.array_equal(ct,t0):triangulation_differences.append(f)
    trees.trees[cape.name]=BVHTree.FromPolygons(cq.tolist(),ct.tolist(),all_triangles=True)
    contacts={};forbidden={};new_ids={}
    for name in targets:
        pairs=trees.get(cape).overlap(trees.get(bpy.data.objects[name]));contacts[name]=len(pairs)
        bad=[(a,b) for a,b in pairs if name!='R97_Cataphract_R83_Full_Original_Torso' or int(owners[a]) not in allowed_seam]
        forbidden[name]=len(bad);new_ids[name]=sorted({int(owners[a]) for a,b in bad})
    # Exact Subsurf/thickness output, not the collision cage alone.
    pv=gk.world_mesh(plume)[0];cape_rows.append({'frame':f,'surface_triangle_pairs':contacts,'outside_approved_static_seam_pairs':forbidden,'outside_approved_static_seam_cape_polygons':new_ids})
    plume_rows.append({'frame':f,'helmet_pairs':trees.overlap(plume,bpy.data.objects['R97_Cataphract_Helmet'])})
    u=(rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head).normalized();lo=(rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head).normalized();flex=math.degrees(u.angle(lo))
    assert 35<flex<95,('Protected elbow changed',f,flex)
    poses.append({'frame':f,'original_shield_elbow_flex_deg':flex})
    if phase%48==0:print('## R109 actual saved contact phase',mode,f,flush=True)
maxima={name:max(x['surface_triangle_pairs'][name] for x in cape_rows) for name in targets}
bad_maxima={name:max(x['outside_approved_static_seam_pairs'][name] for x in cape_rows) for name in targets}
report={'candidate_sha256':rec['scene_sha256'],'faults':faults,'protected_counts':{k:len(v) for k,v in reference['assets'].items()},'original_attachment_states_checked':len(source_states),'approved_helmet_graphs':True,'complete_original_visibility_preserved_with_declared_cape_plume_replacements':True,'native_half_phases':289,'whole_rendered_cape_contact_maxima':maxima,'outside_approved_static_seam_maxima':bad_maxima,'seam_allowance':{'source_sha256':static['scene_sha256'],'baseline_pairs':len(baseline_pairs),'exact_allowed_cape_polygons':sorted(allowed_seam),'native_polygon_topology_sha256':polygons0,'triangulation_changed_phases':triangulation_differences,'scope':'Exact original R90 sewn torso seam polygons only; quad diagonal changes retain face identity. No allowances for other equipment or free cloth.'},'plume_max_helmet_pairs':max(x['helmet_pairs'] for x in plume_rows),'cape_contacts':cape_rows,'plume_contacts':plume_rows,'shield_elbow':poses,'limits':'Actual full-current rendered surfaces, native integer/half phases and exact protected original actions/meshes/materials/images/rests. The accepted sewn shoulder fold is retained; this is not zero-contact or continuous contact/general anatomical/positive-grip proof. Original small-round shield fit/guard retained; new unit-wide acceptance is not inferred.'}
(H/f'{mode}_saved_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
from classify_seam import classify
classify(mode)
print('## R109 complete saved idle checks pass',mode,flush=True)
