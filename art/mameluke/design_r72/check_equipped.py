"""Actual reopened geometry throughout release, fall, settle and corpse hold."""
from pathlib import Path
import sys,json,hashlib,math
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
probe='probe' in args
B=json.loads((H.parent/'design_r70/body_receipt.json').read_text());S=json.loads((H/'scene_receipt.json').read_text());O=Path(S['scene']).parent
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/cataphract/review/shield_collision_r71'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import bulk_surface,controls
sys.path.insert(0,str(H.parent/'design_r70'));import grip_contacts
from contact_geometry import crossing_pairs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
right=json.loads(rig['cataphract_arm_guard_setup']);left=json.loads((H.parent/'design_r19/manifest.json').read_text())['setup']
assert all([{'link':slot.link,'material':slot.material.name if slot.material else None} for slot in bpy.data.objects[n].material_slots]==v for n,v in B['material_bindings'].items())
parts=[bpy.data.objects[n] for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42']]
visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render]
static={};cache_proof=[]
safe={'BEVEL','SUBSURF','WEIGHTED_NORMAL','TRIANGULATE','SOLIDIFY','DECIMATE','SMOOTH','EDGE_SPLIT','WELD'}
s.frame_set(1);bpy.context.view_layer.update()
for o in visible:
    if o.type!='MESH' or o.data.shape_keys or o.data.animation_data or any(m.type not in safe for m in o.modifiers):continue
    if o.animation_data and (o.animation_data.drivers or (o.animation_data.action and any(fc.data_path.startswith('modifiers[') for fc in o.animation_data.action.fcurves))):continue
    # The native blood pool starts at zero scale. It cannot be inverted for a
    # rigid local cache; retain its ordinary actual evaluation every phase.
    if abs(o.matrix_world.determinant())<1e-10:continue
    v,t=bulk_surface.surface(o);m=np.asarray(o.matrix_world.inverted(),dtype=np.float64);static[o.name]=((np.column_stack([v,np.ones(len(v))])@m.T)[:,:3],t)
def surface(o):
    if o.name not in static:return bulk_surface.surface(o)
    v,t=static[o.name];m=np.asarray(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world,dtype=np.float64)
    return v@m[:3,:3].T+m[:3,3],t
for f in [1,14,15,32.5,40.5,73,193,233]:
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    for o in visible:
        if o.name not in static:continue
        a,t=bulk_surface.surface(o);v,u=surface(o);err=float(np.max(np.abs(a-v)));assert err<3e-6 and t==u,(f,o.name,err)
        cache_proof.append({'frame':f,'object':o.name,'actual_native_cache_error_m':err})
targets=[o for o in visible if o not in parts and o.name!='Mameluke_R70_Death_Ground_Blood']
assert len(targets)>25 and len(parts)==3
grip_local=Vector((0,0,S['station']))
s.frame_set(1);bpy.context.view_layer.update();hv,ht=bulk_surface.surface(parts[1]);shield_grip_local=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted()@Vector(hv[np.unique(ht)].mean(0))
rows=[];faults=[];reference=None;max_hold=0.;snapshot=[]
phases=[1,14,14.5,15,15.5,25,49,49.5,73,113,153,193,193.5,233] if probe else [1+i/2 for i in range(465)]
for i,f in enumerate(phases):
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    controls.ROT='Cataphract anatomical bounds';controls.LOC='Cataphract no joint translation';controls.SCALE='Cataphract no limb stretch';controls.validate(rig,right)
    controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch';controls.validate(rig,left)
    finger=max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(v)))) for n,v in B['finger_bases'].items())
    assert finger<2e-6,(f,'fist changed',finger)
    surfaces={o.name:surface(o) for o in visible}
    low={n:float(v[np.unique(t),2].min()) for n,(v,t) in surfaces.items() if len(t)}
    assert len(low)==len(visible) and all(np.isfinite(v).all() for v,t in surfaces.values())
    bounds={n:(v[np.unique(t)].min(0),v[np.unique(t)].max(0)) for n,(v,t) in surfaces.items() if len(t)}
    trees={};contacts={};grasp_contacts={}
    if True:
        for ob in parts:
            av,at=surfaces[ob.name];at=np.array(at,dtype=np.int32);alo,ahi=bounds[ob.name];tree=None
            for target in targets:
                n=target.name;blo,bhi=bounds[n]
                if np.any(ahi<blo) or np.any(bhi<alo):continue
                bv,bt=surfaces[n];bt=np.array(bt,dtype=np.int32)
                if tree is None:tree=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True)
                if n not in trees:trees[n]=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
                pairs=tree.overlap(trees[n]);count=crossing_pairs(av,at,bv,bt,pairs)
                if count:
                    label=ob.name+' vs '+n;allowed=False
                    if f<18 and n=='Cataphract_Varangian_Gloved_Hands_R2' and ob in [parts[1],parts[2]]:
                        pts=grip_contacts.points(av,at,bv,bt,pairs)
                        center=np.array(ob.matrix_world@grip_local) if ob==parts[2] else av[np.unique(at)].mean(0)
                        palm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@(Vector(S['palm_local'])) if ob==parts[2] else (rig.matrix_world@rig.pose.bones['hand_l'].matrix)@shield_grip_local
                        grip_distance=float(np.linalg.norm(pts-center,axis=1).max());palm_distance=float(np.linalg.norm(pts-np.array(palm),axis=1).max())
                        allowed=grip_distance<=.07 and palm_distance<=.10
                        if allowed:grasp_contacts[label]={'crossing_pairs':count,'max_grip_distance_m':grip_distance,'max_own_palm_distance_m':palm_distance}
                    if not allowed:contacts[label]=count
    floor={n:z for n,z in low.items() if z<-.002}
    drift=0.
    if f>=193:
        if reference is None:reference={n:v.copy() for n,(v,t) in surfaces.items()}
        else:drift=max(float(np.max(np.abs(v-reference[n]))) for n,(v,t) in surfaces.items())
        max_hold=max(max_hold,drift)
    grip_error=((parts[2].matrix_world@grip_local)-(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@Vector(S['palm_local'])).length if f<=S['release']-1 else None
    if grip_error is not None and grip_error>=.00001:
        (H/'failed_native_grip.json').write_text(json.dumps({'scene_sha256':S['sha256'],'frame':f,'grip_error_m':grip_error},indent=2))
        raise AssertionError((f,'original palm drift',grip_error))
    row={'grip_error_m':grip_error,'frame':f,'floor_failures':floor,'post_release_prop_crossings':contacts,'localized_intentional_grasp_contacts':grasp_contacts,'fist_basis_error':finger,'minimum_rendered_z_m':min(low.values()),'corpse_surface_drift_m':drift}
    rows.append(row)
    if floor or contacts or drift>2e-5:faults.append(row)
    if i%32==0:
        (H/'equipped_check_progress.json').write_text(json.dumps({'scene_sha256':S['sha256'],'checked':len(rows),'failures':len(faults),'failed_samples':faults,'latest':row},indent=2),encoding='utf-8')
        print('## actual equipped native phase',f,'faults',len(faults),flush=True)
    if i in [0,28,96,144,384,464]:snapshot.append({o.name:[list(r) for r in o.matrix_world] for o in parts})
out={'scene_sha256':S['sha256'],'samples':len(rows),'checks':rows,'failed_samples':faults,'targets':[o.name for o in targets],
    'original_material_object_bindings_equal':True,'original_fists_and_native_joint_profiles_preserved':True,'final_hold_max_geometry_drift_m':max_hold,
    'rigid_static_local_cache_native_proof':cache_proof,'cache_scope':'Only undeformed MESH data without shape keys/data animation, drivers or animated modifiers; actual native world matrix each phase; eight actual evaluated geometry/topology probes per object. All deforming/cloth/armature/curve geometry remains evaluated every phase.',
    'status':'NUMERICAL EQUIPPED PASS ONLY' if not faults else 'REVISE: equipped native failures','installed':False,
    'grasp_policy':'All phases checked; only original shield handle/lance vs own mitten contact within70mm of actual grip and100mm of own palm until before18 is classified as grasp/release contact; board, blade beyond grip zone, other body contacts never exempted.',
    'limitations':'465 integer/half phases with actual rendered-vertex floor and segment/triangle prop-vs-actor crossings. Localized original grasp/release intersections are recorded separately. Not continuous clearance, hidden containment, general body self-collision, natural-motion or author/game acceptance.'}
(H/('probe_equipped_checks.json' if probe else 'equipped_saved_checks.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
assert not faults,[(r['frame'],r['floor_failures'],r['post_release_prop_crossings']) for r in faults[:5]]
print('## complete actual equipped checks',len(rows),flush=True)
