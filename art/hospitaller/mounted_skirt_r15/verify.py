"""Fresh-open preservation, actual lance grip and independent appearance checks."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit
import selection

source,candidate,out=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
assert not out.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def mesh_data(obj):
    m=obj.data
    return dict(co=[list(v.co) for v in m.vertices],groups=[g.name for g in obj.vertex_groups],
                weights=[[(g.group,g.weight) for g in v.groups] for v in m.vertices],
                faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in m.polygons],
                uv={l.name:[list(v.uv) for v in l.data] for l in m.uv_layers},
                colors={l.name:[list(v.color) for v in l.data] for l in m.color_attributes})


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport=False;obj.hide_set(False)
    fit.update()
    meshes={o.name:hashlib.sha256(json.dumps(mesh_data(o)).encode()).hexdigest()
            for o in bpy.context.scene.objects if o.type=='MESH'}
    rigs={o.name:{b.name:dict(basis=b.matrix_basis.copy(),rest=b.bone.matrix_local.copy(),scale=list(b.scale))
                  for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    bank=json.loads(bpy.context.scene['r12_bank'])
    body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
    p,faces,ids=fit.body_regions(body)
    return meshes,rigs,mesh_data(body),p,ids


old_mesh,old_rigs,old_body,old_points,old_ids=capture(source)
new_mesh,new_rigs,new_body,new_points,new_ids=capture(candidate)
assert all(new_mesh[n]==v for n,v in old_mesh.items())
assert all(old_body[k]==new_body[k] for k in old_body if k!='co')
cloth=old_ids['outer_skirt']|old_ids['mail_skirt']
protected={i for i in range(len(old_points)) if i not in cloth or old_points[i].z>=1.48}
assert all(old_body['co'][i]==new_body['co'][i] for i in protected)
changed=[]
for rig,parts in old_rigs.items():
    for name,bone in parts.items():
        current=new_rigs[rig][name]
        assert current['rest']==bone['rest'] and current['scale']==bone['scale']
        if current['basis']!=bone['basis']:
            changed.append([rig,name])
assert changed==[['Templar','mixamorig:RightForeArm']],changed
scene=bpy.context.scene;bank=json.loads(scene['r12_bank'])
combinations=list(itertools.product(('hospitaller','templar','jerusalem'),
    ('white_on_team','team_on_white','quartered'),bank['shields'],('steel','gold'),(False,True)))
hidden=json.loads(scene['r14_hidden_checkpoints'])
straps=json.loads(scene['r14_straps'])
for cross,pattern,shield,finish,fittings in combinations:
    selection.select(scene,cross,pattern,shield,finish,fittings)
    assert all(bpy.data.objects[n].hide_render for n in hidden)
    assert [s for s,n in bank['shields'].items() if not bpy.data.objects[n].hide_render]==[shield]
    assert all(bpy.data.objects[n].hide_render==(shield!='heater') for n in straps)
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
fit.update()
rig=bpy.data.objects['Templar'];fore=rig.pose.bones['mixamorig:RightForeArm'];hand=rig.pose.bones['mixamorig:RightHand']
lance,lance_faces=fit.evaluated(bpy.data.objects['Mounted lance shaft'])
assert len(lance)==32 and lance_faces
a=sum(lance[:16],Vector())/16;b=sum(lance[16:],Vector())/16
axis=(b-a).normalized();palm=fit.world(rig,hand)@Vector((.0764,.2582,.0716))
error=(palm-a-axis*(palm-a).dot(axis)).length
assert error<1e-5,error
fore_axis=(fit.position(rig,fore,True)-fit.position(rig,fore)).normalized()
hand_axis=(fit.position(rig,hand,True)-fit.position(rig,hand)).normalized()
assert fore_axis.angle(hand_axis)<1e-5
report=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),
    source_raw_meshes_exact=len(old_mesh),derived_body_topology_uv_weights_colors_exact=True,
    protected_body_vertices_exact=len(protected),changed_pose_bones=changed,
    all_other_pose_bases_rest_and_scales_exact=True,original_fingers_exact=True,
    appearance_combinations=len(combinations),right_palm_to_lance_axis_m=error,
    hand_forearm_axis_radians=fore_axis.angle(hand_axis),
    scope='Static source preservation and axis calibration; not per-finger enclosure, clinical wrist bounds or motion approval.')
out.write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
