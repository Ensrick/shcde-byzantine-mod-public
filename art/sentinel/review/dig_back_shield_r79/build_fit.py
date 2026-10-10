"""Rigid back-shield fit only; approved body/tool/dirt motion is immutable."""
import bpy,json,hashlib,sys,math,importlib.util,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
case=json.loads((H/'case.json').read_text());source=ROOT/case['source']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)==case['source_sha256'];assert Path(bpy.data.filepath).resolve()==source.resolve()
sys.path.insert(0,str(ROOT/'art/shared_motions'))
from apply_dense_human_dig import geometry,err
helperpath=ROOT/'art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py'
spec=importlib.util.spec_from_file_location('_r79_triangle_checks',helperpath);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene.frame_set(1)
parts=[o for o in scene.objects if o.type=='MESH' and o.name.startswith('Sentinel_Alt_Round_R8_') and not o.hide_render and o.visible_get()]
assert len(parts)==3
hidden=['Sentinel_Bow','Sentinel_B3_String']
for name in hidden:bpy.data.objects[name].hide_render=True
spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
mounts={o.name:spine.inverted()@o.matrix_world for o in parts}
original_geometry=geometry(rig)
protected_objects=[o for o in scene.objects if o.name not in mounts]
original_actions={o.name: str(o.animation_data.action.name) if o.animation_data and o.animation_data.action else None for o in protected_objects}
props=['B3_Shovel']+[f'R47_Dirt_Grain_{i:02}' for i in range(14)]
expected=[]
for q in range(769):
    f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1)
    expected.append(({b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones},{n:bpy.data.objects[n].matrix_world.copy() for n in props}))
scene.frame_set(1)

def meshpack(objects,transform):
    verts=[];faces=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();base=len(verts)
        verts.extend(transform@(e.matrix_world@v.co) for v in m.vertices)
        faces.extend(tuple(base+i for i in t.vertices) for t in m.loop_triangles)
        e.to_mesh_clear()
    return {'verts':verts,'faces':faces,'tree':BVHTree.FromPolygons(verts,faces,all_triangles=True,epsilon=0.0)}

def crossing(a,b):
    return sum(helper.c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing' for i,j in a['tree'].overlap(b['tree']))

body_objects=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o.visible_get() and o not in parts and o.name not in props and not o.name.startswith(('R47_Dirt','B3_Soil'))]
assert bpy.data.objects['Byzantine_Quilted_Cuirass'] in body_objects
base=meshpack(parts,spine.inverted())
handle=next(o for o in parts if 'Handle' in o.name)
handle_points=[spine.inverted()@(handle.matrix_world@v.co) for v in handle.data.vertices]
# Actual innermost handle surface is the back-contact anchor, not its object origin.
inner=sorted(handle_points,key=lambda p:p.z,reverse=True)[:max(3,len(handle_points)//8)]
anchor=sum(inner,Vector())/len(inner)
sample_frames=[1,49,97,129,161,193,225,257,289,321,353,385]
bodies=[];coats=[]
for f in sample_frames:
    scene.frame_set(f);inv=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).inverted()
    bodies.append(meshpack(body_objects,inv));coats.append(meshpack([bpy.data.objects['Byzantine_Quilted_Cuirass']],inv))

def anchor_gaps(delta):
    result=[]
    for coat in coats:
        origin=anchor+delta
        hit=coat['tree'].ray_cast(origin,Vector((0,0,1)),.6)
        if hit[0] is None:return None
        result.append(hit[3])
    return result

trials=[];best=None
for y in np.arange(.14,.321,.02):
    for z in np.arange(.04,.161,.01):
        delta=Vector((0,float(y),float(z)));gaps=anchor_gaps(delta)
        if gaps is None or min(gaps)<.003:continue
        verts=[v+delta for v in base['verts']];candidate={'verts':verts,'faces':base['faces'],'tree':BVHTree.FromPolygons(verts,base['faces'],all_triangles=True)}
        crossings=[crossing(candidate,b) for b in bodies]
        score=sum(gaps)/len(gaps)+abs(y)*.005
        row={'translation_spine_m':list(delta),'anchor_gap_m':gaps,'crossings':crossings,'score':score};trials.append(row)
        if not any(crossings) and (best is None or score<best['score']):best=row
(OUT/'fit_search.json').write_text(json.dumps({'anchor':list(anchor),'body_objects':[o.name for o in body_objects],'trials':trials,'best':best},indent=2))
assert best is not None,'No close contact-free rigid mount found; do not alter the body or shield shape.'
delta=Vector(best['translation_spine_m'])
for o in parts:
    mounts[o.name].translation+=delta;o.animation_data_clear();o.parent=None;o.rotation_mode='QUATERNION'
prior={}
for f in range(1,386):
    scene.frame_set(f);spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
    for o in parts:
        o.matrix_world=spine@mounts[o.name]
        if o.name in prior and o.rotation_quaternion.dot(prior[o.name])<0:o.rotation_quaternion.negate()
        prior[o.name]=o.rotation_quaternion.copy()
        for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=f)
for o in parts:
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
pose_max=prop_max=mount_max=0.0;surface=[]
for q,(bones,prop_matrices) in enumerate(expected):
    f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1)
    pose_max=max(pose_max,max(err(rig.matrix_world@rig.pose.bones[n].matrix,m) for n,m in bones.items()))
    prop_max=max(prop_max,max(err(bpy.data.objects[n].matrix_world,m) for n,m in prop_matrices.items()))
    spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
    mount_max=max(mount_max,max(err(o.matrix_world,spine@mounts[o.name]) for o in parts))
    if q%8==0 or q==768:
        inv=spine.inverted();shield=meshpack(parts,inv);body=meshpack(body_objects,inv)
        n=crossing(shield,body);surface.append({'frame':f,'shield_equipped_crossings':n})
assert pose_max<2e-5 and prop_max<2e-5 and mount_max<2e-5
assert geometry(rig)==original_geometry
assert original_actions=={o.name:str(o.animation_data.action.name) if o.animation_data and o.animation_data.action else None for o in protected_objects}
report={'schema':'sentinel_dig_back_shield_r79/1','source':case['source'],'source_sha256':sha(source),'hidden':hidden,'shield_parts':[o.name for o in parts],'spine_mounts':{n:[list(row) for row in m] for n,m in mounts.items()},'rig':rig.name,'best_fit':best,'trial_count':len(trials),'search_report':'out/fit_search.json','preservation_samples':769,'body_pose_error_max':pose_max,'shovel_dirt_error_max':prop_max,'mount_error_max':mount_max,'body_geometry_uv_weights_unchanged':True,'protected_action_assignments_unchanged':True,'surface_samples':surface,'surface_passed':not any(r['shield_equipped_crossings'] for r in surface),'author_approved':False,'installed':False}
(OUT/'fit_checks.json').write_text(json.dumps(report,indent=2));print('R79_FIT',best,'preservation',pose_max,prop_max,mount_max,'surface violations',sum(r['shield_equipped_crossings']>0 for r in surface),flush=True)
assert report['surface_passed'],'Intermediate shield/body contact remains: preserve report and revise only the rigid mount.'
scene.frame_set(1);dest=OUT/'Sentinel_Dig_Back_Shield_R79.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report['candidate']={'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)};(OUT/'fit_checks.json').write_text(json.dumps(report,indent=2))
assert sha(source)==case['source_sha256']
print('R79_SAVED',str(dest),flush=True)
