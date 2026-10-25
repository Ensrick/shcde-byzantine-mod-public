"""Saved-scene orientation regression, complete preservation and actual surfaces."""
import bpy,sys,json,math,numpy as np,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
sys.path.append(str(OLD));from geometry import surface,overlap
x=json.loads((S/'manifest.json').read_text());assert sha(SOURCE)==SOURCE_SHA and sha(x['candidate'])==x['candidate_sha256']
delta=Matrix.Rotation(math.radians(180),4,'Z')
def setup(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    return bpy.context.scene,bpy.data.objects[RIG],bpy.data.objects[WEAPON]
def payload():
    out={}
    for m in bpy.data.meshes:
        h=hashlib.sha256()
        for collection,field,n,dtype in [(m.vertices,'co',3,np.float32),(m.edges,'vertices',2,np.int32),(m.loops,'vertex_index',1,np.int32),(m.polygons,'material_index',1,np.int32)]:
            a=np.empty(len(collection)*n,dtype=dtype);collection.foreach_get(field,a);h.update(a.tobytes())
        for uv in m.uv_layers:
            a=np.empty(len(uv.data)*2,dtype=np.float32);uv.data.foreach_get('uv',a);h.update(a.tobytes())
        for v in m.vertices:h.update(repr([(g.group,g.weight) for g in v.groups]).encode())
        if m.shape_keys:
            for k in m.shape_keys.key_blocks:
                a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get('co',a);h.update(k.name.encode());h.update(a.tobytes())
        out[m.name]=h.hexdigest()
    return out
def action(a):
    return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in f.keyframe_points]) for f in a.fcurves]
def rest(rig):return {b.name:[list(a) for a in b.matrix_local] for b in rig.data.bones}
def direction(o):
    m=o.matrix_world.to_3x3();axis=(m@Vector((0,0,1))).normalized();edge=(m@Vector((0,-1,0))).normalized();want=Vector((0,-1,0));want=(want-axis*axis.dot(want)).normalized()
    return dict(forward_dot=edge.dot(want),lateral_abs=abs(edge.x),edge=list(edge))
sc,rig,o=setup(SOURCE);base_assets=payload();base_rest=rest(rig);actions={a.name:action(a) for a in bpy.data.actions};names=[b.name for b in rig.pose.bones]
objects=[v.name for v in bpy.data.objects if v.type=='MESH' and not v.hide_render and v.name!=WEAPON];keys=[k.name for k in bpy.data.shape_keys]
source=[]
for i in range(241):
    f=i/4;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    source.append(dict(bones=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones]),objects=np.array([bpy.data.objects[n].matrix_world for n in objects]),cloth=np.array([k.value for n in keys for k in bpy.data.shape_keys[n].key_blocks]),weapon=np.array(o.matrix_world),direction=direction(o)))
baseline_direction=[v['direction'] for v in source];baseline_required_delta_error=max(float(np.max(np.abs(v['weapon']-v['weapon']@np.array(delta)))) for v in source);assert baseline_required_delta_error>.5,'Unchanged R2 no longer fails required180degree delta'
np.savez_compressed(S/'source_poses.npz',bones=np.array([v['bones'] for v in source]),weapon=np.array([v['weapon'] for v in source]))
sc,rig,o=setup(x['candidate']);assert payload()==base_assets and rest(rig)==base_rest
assert all(action(bpy.data.actions[n])==a for n,a in actions.items()),'Original action payload changed'
targets=['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']
fail=[];rows=[];maxima=dict(bone=0.,other_object=0.,cloth_value=0.,expected_axe=0.,shaft_line=0.,grip_origin=0.);first=None;last=None
for i in range(241):
    f=i/4;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();b=source[i];world=np.array(o.matrix_world);expected=b['weapon']@np.array(delta)
    errors=dict(bone=float(np.max(np.abs(np.array([rig.matrix_world@v.matrix for v in rig.pose.bones])-b['bones']))),other_object=float(np.max(np.abs(np.array([bpy.data.objects[n].matrix_world for n in objects])-b['objects']))),cloth_value=float(np.max(np.abs(np.array([k.value for n in keys for k in bpy.data.shape_keys[n].key_blocks])-b['cloth']))),expected_axe=float(np.max(np.abs(world-expected))),shaft_line=float(np.max(np.abs(world[:3,2]-b['weapon'][:3,2]))),grip_origin=float(np.max(np.abs(world[:3,3]-b['weapon'][:3,3]))))
    for k,v in errors.items():maxima[k]=max(maxima[k],v)
    d=direction(o);contacts={};minimum=None
    if i%2==0:
        axe=surface(o);minimum=float(axe['lo'][2]);atree=BVHTree.FromPolygons(axe['v'].tolist(),axe['t'].tolist(),all_triangles=True)
        for n in targets:
            g=surface(bpy.data.objects[n],weights=n=='Male_Peasant_Arms');pairs=atree.overlap(BVHTree.FromPolygons(g['v'].tolist(),g['t'].tolist(),all_triangles=True))
            if n=='Male_Peasant_Arms':
                hand_ids={j for j,w in enumerate(g['w']) if sum(value for bn,value in w.items() if bn=='hand_r' or (bn.endswith('_r') and bn.startswith(('index','middle','ring','pinky','thumb'))))>=.99999}
                pairs=[p for p in pairs if not all(int(j) in hand_ids for j in g['t'][p[1]])]
            contacts[n]=len(pairs)
        if any(contacts.values()) or minimum<-.004:fail.append(dict(frame=f,contacts=contacts,minimum=minimum))
    if max(errors.values())>8e-6:fail.append(dict(frame=f,errors=errors,direction=d))
    rows.append(dict(frame=f,errors=errors,direction=d,contacts=contacts,minimum_axe_height_m=minimum))
    if i==0:first=world.copy()
    if i==240:last=world.copy()
    if i%60==0:print('AXE_ORIENTATION_CHECK',f,len(fail),flush=True)
report=dict(candidate_sha256=x['candidate_sha256'],source_sha256=SOURCE_SHA,pose_samples=241,contact_samples=121,baseline_required_delta_error=baseline_required_delta_error,protected_bones=len(names),protected_visible_mesh_transforms=len(objects),identical_mesh_payloads=len(base_assets),original_actions_preserved=len(actions),maxima=maxima,baseline_direction=dict(min_forward=min(v['forward_dot'] for v in baseline_direction),max_forward=max(v['forward_dot'] for v in baseline_direction),min_lateral=min(v['lateral_abs'] for v in baseline_direction)),candidate_direction=dict(min_forward=min(v['direction']['forward_dot'] for v in rows),max_lateral=max(v['direction']['lateral_abs'] for v in rows)),axe_seam_error=float(np.max(np.abs(first-last))),failures=fail,rows=rows,limits=['Actual quarter-frame complete bone/object/cloth/weapon replay and half-frame equipped triangle crossings; not continuous collision or universal containment.','Pure right fist/shaft surface contact is intentional. Shaft line and palm anchor preserved, actual grip still inspected in rendered closeup.','Native mesh coordinates/topology/material-slot indices/UV/group weights/shape payload and rest bones compared. Arbitrary attribute/shader/modifier changes not universally fingerprinted.','No arm, wrist or finger changes. Source in-place travel/foot-floor/kinematic cloth limits retained. Author verdict pending.'])
record('checks.json',report)
print('AXE_HEAD_CHECK',json.dumps({k:v for k,v in report.items() if k not in ['rows','failures','limits']}),flush=True)
if fail:raise SystemExit(2)
