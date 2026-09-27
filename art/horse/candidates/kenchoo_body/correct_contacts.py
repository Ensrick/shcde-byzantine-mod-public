"""Private per-gait correction: lift only IK target of a penetrating hoof."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'
rig=bpy.data.objects['AnimalArmature']
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
base=json.loads((OUT/'bind_metrics.json').read_text(encoding='utf-8'))
hoof_groups={'FL':'FF.L','FR':'FF.R','HL':'FFB.L','HR':'FFB.R'}
targets={'FL':'IKFrontLeg.L','FR':'IKFrontLeg.R',
         'HL':'IKBackLeg.L','HR':'IKBackLeg.R'}
ids={k:[] for k in targets}
names={g.index:g.name for g in body.vertex_groups}
for v in body.data.vertices:
    if not v.groups:continue
    top=max(v.groups,key=lambda gw:gw.weight)
    for k,g in hoof_groups.items():
        if names[top.group]==g:ids[k].append(v.index)
if not all(ids.values()):raise RuntimeError('Missing author-weighted hoof vertices')

def points():
    dg=bpy.context.evaluated_depsgraph_get()
    ob=body.evaluated_get(dg)
    mesh=ob.to_mesh()
    pts=[ob.matrix_world @ v.co for v in mesh.vertices]
    ob.to_mesh_clear()
    return pts

def bottoms():
    pts=points()
    return {k:min(pts[i].z for i in inds) for k,inds in ids.items()}

report={}
for gait in ('Walk','Canter','Gallop'):
    name='Horse_'+gait
    action=bpy.data.actions[name].copy()
    action.name='Kenchoo_Proof_'+gait+'_Registered'
    action.use_fake_user=True
    rig.animation_data_create().action=action
    corrections=[]
    for f in range(33):
        bpy.context.scene.frame_set(f)
        before=bottoms()
        requested={}
        for k in targets:
            if before[k]>=-0.005:continue
            delta=-0.004-before[k]
            pb=rig.pose.bones[targets[k]]
            matrix=pb.matrix.copy()
            matrix.translation.z += delta
            pb.matrix=matrix
            bpy.context.view_layer.update()
            pb.keyframe_insert(data_path='location',frame=f,group=targets[k])
            requested[k]=round(delta,5)
        corrections.append({'frame':f,'before':{k:round(v,5) for k,v in before.items()},
                            'requested':requested,'after':{k:round(v,5) for k,v in bottoms().items()}})
    samples=[]
    for f in range(33):
        bpy.context.scene.frame_set(f)
        samples.append({'frame':f,'bottoms':{k:round(v,5) for k,v in bottoms().items()}})
    lowest=min(v for s in samples[:32] for v in s['bottoms'].values())
    closure=max(abs(samples[0]['bottoms'][k]-samples[32]['bottoms'][k]) for k in targets)
    report[gait]={'action':action.name,'lowest_z':round(lowest,5),
                  'foot_z_loop_closure':round(closure,6),
                  'corrections':corrections,'samples':samples}
    print('CORRECTED',gait,'lowest',lowest,'closure',closure,flush=True)

(OUT/'contact_corrections.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'kenchoo_body_cc0_registered_PROOF.blend'))
