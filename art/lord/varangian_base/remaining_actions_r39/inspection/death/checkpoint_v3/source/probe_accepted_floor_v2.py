"""Read-only exact R9 floor witness; exclusive root native grant required.

No scene save or physics bake. Actual existing source action/body/mace and
evaluated equipment are observed, excluding cape cloth from body-floor claims.
Current numerical rigid findings are not automatically accepted as native.
"""
from pathlib import Path
import bpy,sys,json,hashlib
import numpy as np
OWN=Path(__file__).resolve().parent;REPO=Path('${REPO_FWD}')
SOURCE=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend')
EXPECTED='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk,model_signature as ms
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=False)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==EXPECTED
scene=bpy.context.scene;body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace'];ground=bpy.data.objects['Ground']
assert body.animation_data.action.name=='Varangian_Danish_Forward_Fall_R4'
samples=np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz')
phases=[0,21,24,30,46,49.5,53,68.5,85,132,162]
selected=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground' and not any(m.type=='CLOTH' for m in o.modifiers)]
excluded=[o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and any(m.type=='CLOTH' for m in o.modifiers)]
typed=json.loads(Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json').read_text(encoding='utf-8'))
typed_roles={o['name']:o['role'] for o in typed['objects']}
def checkpoint(name,row):
    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n');f.flush()
rows=[]
for t in phases:
    scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    checkpoint('OBJECT_ENTER.jsonl',dict(source_phase=t,name=ground.name,typed_current_role='ground',raw_vertices=len(ground.data.vertices),raw_polygons=len(ground.data.polygons),visible_flags=dict(hide_render=ground.hide_render,hide_viewport=ground.hide_viewport,hidden=ground.hide_get(),camera_ray_visible=getattr(ground,'visible_camera',True))))
    g,tris=gk.world_mesh(ground)
    checkpoint('OBJECT_RESULTS.jsonl',dict(source_phase=t,name=ground.name,evaluated_vertices=len(g),evaluated_triangles=len(tris),required_physical_role='actual Ground'))
    assert len(g)>=3 and len(tris)>0,'Required actual Ground has empty evaluated geometry'
    floor=float(g[:,2].min());assert np.ptp(g[:,2])<1e-5
    index=int(t*2);assert np.max(abs(np.asarray(mace.matrix_world)-samples['mace'][index]))<2e-5,'Source dropped world path mismatch'
    objects=[]
    checkpoint('PHASE_HEADERS.jsonl',dict(source_phase=t,ground_z=floor,ground_world=np.asarray(ground.matrix_world).tolist(),active_body_action=body.animation_data.action.name))
    for o in selected:
        flags=dict(hide_render=o.hide_render,hide_viewport=o.hide_viewport,hidden=o.hide_get(),camera_ray_visible=getattr(o,'visible_camera',True))
        telemetry=dict(source_phase=t,name=o.name,typed_current_role=typed_roles.get(o.name,'not_in_current_typed_inventory'),raw_vertices=len(o.data.vertices),raw_polygons=len(o.data.polygons),visible_flags=flags,parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers])
        checkpoint('OBJECT_ENTER.jsonl',telemetry)
        v,tr=gk.world_mesh(o);telemetry.update(evaluated_vertices=len(v),evaluated_triangles=len(tr))
        if not len(v) or not len(tr):
            telemetry['status']='EMPTY_EVALUATED_GEOMETRY; retained preservation-only, no physical pass'
            checkpoint('OBJECT_RESULTS.jsonl',telemetry);objects.append(telemetry)
            assert o.name!='Lord_Mace','Required actual mace has empty evaluated geometry'
            continue
        telemetry['status']='NONEMPTY_EVALUATED_SURFACE; floor observation only'
        checkpoint('OBJECT_RESULTS.jsonl',telemetry)
        minimum=int(np.argmin(v[:,2]));depth=max(0,floor-float(v[minimum,2]));below=np.flatnonzero(v[:,2]<floor-.003)
        implicated=np.flatnonzero(np.any(np.isin(tr,below),axis=1)) if len(below) else np.array([],dtype=int)
        objects.append(dict(**telemetry,minimum_z=float(v[minimum,2]),minimum_world_vertex=v[minimum].tolist(),minimum_vertex_index=minimum,below_actual_source_ground_mm=depth*1000,below3mm_vertex_count=len(below),implicated_triangle_ids=implicated.tolist(),world_matrix=np.asarray(o.matrix_world).tolist()))
    physical=[o for o in objects if 'minimum_z' in o and o['visible_flags']['camera_ray_visible']]
    actor=[o for o in physical if o['name']!='Lord_Mace']
    skinned=[o for o in actor if any(m['type']=='ARMATURE' for m in o['modifiers'])]
    assert any(o['name']=='Lord_Mace' for o in physical),'Actual render-visible mace missing'
    assert len(actor)>=3 and len(skinned)>=1,('Nonempty physical actor body/equipped set missing',len(actor),len(skinned))
    rows.append(dict(source_phase=t,scene_fps=scene.render.fps,fps_base=scene.render.fps_base,ground_world=np.asarray(ground.matrix_world).tolist(),ground_z=floor,body_world=np.asarray(body.matrix_world).tolist(),mace_world=np.asarray(mace.matrix_world).tolist(),root_basis=np.asarray(body.pose.bones['root'].matrix_basis).tolist(),objects=objects))
    checkpoint('COMPLETE_PHASES.jsonl',rows[-1])
    print('R39 accepted source floor witness',t,'worst_mm',max(r['below_actual_source_ground_mm'] for r in physical),'physical_actor',len(actor),'skinned_actor',len(skinned),flush=True)
result=dict(status='READONLY exact accepted-source actual floor/equipment witnesses; no current-model floor acceptance',source=str(SOURCE),source_sha256=EXPECTED,active_body_action=body.animation_data.action.name,active_mace_action=mace.animation_data.action.name if mace.animation_data and mace.animation_data.action else None,scene_range=[scene.frame_start,scene.frame_end],fps=scene.render.fps,fps_base=scene.render.fps_base,phases=phases,rows=rows,excluded_cloth=excluded,limits='Actual evaluated selected source render-visible noncloth meshes. Not the current Lord model, a fresh rigidbody/cloth simulation, all325 floor clearance or source-vs-current body native equivalence.')
archive=json.loads(Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/candidate_signature.json').read_text(encoding='utf-8'))
old_mace=dict(co=ms.buffer_hash(mace.data.vertices,'co','f',len(mace.data.vertices)*3),loops=ms.buffer_hash(mace.data.loops,'vertex_index','i',len(mace.data.loops)),face_loops=ms.buffer_hash(mace.data.polygons,'loop_total','i',len(mace.data.polygons)),weights=ms.weights_hash(mace))
result.update(typed_current_inventory='D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json',empty_evaluated_geometry_is_preservation_only=True,incremental_object_and_phase_receipts=True,recipe_sha256=sha(__file__),accepted_source_raw_mace_geometry=old_mace,current_raw_mace_geometry_match={k:v==archive['meshes']['Lord_Mace'][k] for k,v in old_mace.items()},source_render_fps_with_base=scene.render.fps/scene.render.fps_base)
(OUT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
if '--clock-check' in sys.argv:
    # New disposable action only. Source action assignment/values and scene FPS
    # remain untouched; this is actual native curve math, not a rendered actor.
    sys.path.insert(0,str(OWN));from retime_body_v2 import verify_and_retime
    original=body.animation_data.action;derivative=original.copy()
    derivative.name='R39 disposable death clock preflight'
    try:
        clock=verify_and_retime(original,derivative,np.arange(0,324.01,.5).tolist())
        clock['source_sha256']=EXPECTED;clock['helper_sha256']=sha(OWN/'retime_body_v2.py')
        (OUT/'CLOCK_PREFLIGHT.json').write_text(json.dumps(clock,indent=2)+'\n',encoding='utf-8')
    finally:bpy.data.actions.remove(derivative)
assert sha(SOURCE)==EXPECTED
print('R39_SOURCE_FLOOR_READONLY_DONE',sha(OUT/'RESULT.json'),flush=True)
