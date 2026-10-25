"""Independent original payload and native articulation/cloth continuity audit."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,overlap
x=json.loads((S/'manifest_b.json').read_text());source=np.load(S/'source_motion.npz');out={}
def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];meshes={}
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        m=o.data;h=hashlib.sha256();a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);h.update(a.tobytes());h.update(str([(tuple(p.vertices),p.material_index) for p in m.polygons]).encode())
        for uv in m.uv_layers:
            a=np.empty(len(uv.data)*2,np.float32);uv.data.foreach_get('uv',a);h.update(a.tobytes())
        h.update(str([q.name if q else None for q in m.materials]).encode())
        h.update(str([[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if o.vertex_groups[g.group].name!='Varangian_Armour_Shown'] for v in m.vertices]).encode())
        if m.shape_keys:
            for key in m.shape_keys.key_blocks:
                a=np.empty(len(key.data)*3,np.float32);key.data.foreach_get('co',a);h.update(key.name.encode());h.update(a.tobytes())
        meshes[o.name]=h.hexdigest()
    rest={b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(r) for r in b.matrix_local]) for b in rig.data.bones}
    return sc,rig,meshes,rest
sc,rig,original,rest=capture(WALK);cloth=[];arm_cloak=[]
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();cloth.append({n:surface(bpy.data.objects[n])['v'] for n in x['cloth']})
sc,rig,current,newrest=capture(x['candidate']);differences=[n for n,v in original.items() if current.get(n)!=v];assert not differences,differences;assert rest==newrest
fail=[];local_error=cloth_error=angle_error=shoulder_error=0.;elbow_min=10.;elbow_max=-10.
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    for k,b in enumerate(rig.pose.bones):
        if b.name not in x['allowed_local_basis_changes']:local_error=max(local_error,float(np.max(np.abs(np.array(b.matrix_basis)-source['basis'][i,k]))))
    upper=rig.pose.bones['upperarm_l'];u=x['bone_order'].index('upperarm_l');original_world=source['world'][i,u];now=np.array(rig.matrix_world@upper.matrix);shoulder_error=max(shoulder_error,float(np.linalg.norm(now[:3,3]-original_world[:3,3])))
    before=__import__('mathutils').Matrix(original_world).to_quaternion();after=(rig.matrix_world@upper.matrix).to_quaternion();angle=before.rotation_difference(after).angle*180/np.pi;angle_error=max(angle_error,abs(angle-10))
    shoulder=rig.matrix_world@upper.head;elbow=rig.matrix_world@rig.pose.bones['lowerarm_l'].head;elbow_min=min(elbow_min,shoulder.z-elbow.z);elbow_max=max(elbow_max,shoulder.z-elbow.z)
    for n in x['cloth']:cloth_error=max(cloth_error,float(np.max(np.linalg.norm(surface(bpy.data.objects[n])['v']-cloth[i][n],axis=1))))
assert local_error<2e-6 and cloth_error<2e-6 and shoulder_error<2e-6 and angle_error<.001
record('asset_articulation_checks_b.json',dict(candidate_sha256=x['candidate_sha256'],original_meshes_checked=len(original),original_mesh_uv_deform_weights_shape_payload_differences=differences,rest_rig_equal=True,samples=121,protected_local_basis_error=local_error,actual_cloth_vertex_error_m=cloth_error,upperarm_rotation_deg=10,rotation_error_deg=angle_error,shoulder_position_error_m=shoulder_error,elbow_below_shoulder_m=[elbow_min,elbow_max],passed=True,
    limits=['Mask212 declared changes excluded from deform-weight payload hash; checked separately by build recipe.','Original source mesh coordinates/topology/material slots/UV/deform weights/shape keys and native rest rig compared; arbitrary attributes and every modifier/material node are not certified by this report.','All121 actual cloak meshes equal source; no fresh cloth simulation. Native elbow/forearm/wrist local channels preserved, no universal clinical joint limit claim.']))
print('WALK_B_ASSETS_ARTICULATION_CLOTH_PASS',flush=True)
