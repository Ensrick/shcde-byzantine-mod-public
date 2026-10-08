"""Independent reopened gaze, protected native motion and equipped cache checks."""
import hashlib,json,math,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
import head_target_r130 as edit
import verify_rear_draw_r124 as preservation
O=edit.O;sha=edit.sha

def native_sample(row):
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];forward=Vector(row['forward_local']);target=Vector(row['target_world'])
    states=[]
    for f in np.linspace(1.,61.,121):
        bpy.context.scene.frame_set(int(f),subframe=f-int(f))
        matrices=edit.matrices(rig);world=rig.matrix_world@matrices['Head']
        gaze=world.to_quaternion()@forward
        desired=(target-world.translation).normalized()
        skin=edit.co(bpy.data.objects['Male_Peasant_Arms'])
        palms={}
        for side in 'lr':
            center=(rig.matrix_world@matrices['hand_'+side]).translation
            ids=np.flatnonzero(np.linalg.norm(skin-np.array(center),axis=1)<.13)
            assert len(ids)>25,('Empty palm skin coverage',side)
            palms[side]=(ids,skin[ids])
        states.append(dict(matrices=matrices,gaze_error=math.degrees(gaze.angle(desired)),
            palms=palms,
            head_world=list(world.translation),joint_locations={n:list(rig.pose.bones[n].location) for n in edit.CHANGED},
            joint_scales={n:list(rig.pose.bones[n].scale) for n in edit.CHANGED}))
    return states

def visible_sample(excluded,row):
    records=[]
    for phase in np.linspace(0.,1.,9):
        frame=row['start']+phase*row['sample_count']
        bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame))
        records.append({o.name:edit.co(o) for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name not in excluded})
    return records

rec=json.loads((O/'build_receipt.json').read_text());results={}
for name,row in rec['actions'].items():
    for key in ('source','native_source','candidate','native_candidate'):assert sha(R/row[key])==row[key+'_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(R/row['native_source']));inv=preservation.inventory()
    baseline=native_sample(row);curves=edit.curves(bpy.data.objects['Shared_Humanoid_CC0_Rig'].animation_data.action,True)
    bpy.ops.wm.open_mainfile(filepath=str(R/row['native_candidate']))
    assert preservation.inventory()==inv
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert edit.curves(rig.animation_data.action,True)==curves
    candidate=native_sample(row);bone_error=0.;locations=0.;scales=0.;compared=0;hand_error=0.;hand_vertices=0
    for a,b in zip(baseline,candidate):
        for key,m in a['matrices'].items():
            if key in edit.CHANGED:continue
            bone_error=max(bone_error,float(np.max(np.abs(np.array(m)-np.array(b['matrices'][key])))));compared+=1
        for key in edit.CHANGED:
            locations=max(locations,float(np.max(np.abs(np.array(a['joint_locations'][key])-np.array(b['joint_locations'][key])))))
            scales=max(scales,float(np.max(np.abs(np.array(a['joint_scales'][key])-np.array(b['joint_scales'][key])))))
        for side in 'lr':
            ids,vertices=a['palms'][side];other_ids,other=b['palms'][side]
            assert np.array_equal(ids,other_ids),'Hand skin selection changed'
            hand_error=max(hand_error,float(np.max(np.abs(vertices-other))));hand_vertices+=len(ids)
    old_error=max(s['gaze_error'] for s in baseline);new_error=max(s['gaze_error'] for s in candidate)
    assert old_error>20.,'Baseline defect not reproduced'
    assert new_error<.8 and bone_error<4e-6 and locations<2e-6 and scales<2e-6,(name,new_error,bone_error,locations,scales)
    assert hand_error<2e-6,('Rendered palm/finger deformation',name,hand_error)
    bpy.ops.wm.open_mainfile(filepath=str(R/row['source']));before=visible_sample(row['changed_displays'],row)
    bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));after=visible_sample(row['changed_displays'],row)
    mesh_error=0.;mesh_comparisons=0
    for a,b in zip(before,after):
        assert a.keys()==b.keys()
        for key,vertices in a.items():
            assert vertices.shape==b[key].shape
            mesh_error=max(mesh_error,float(np.max(np.abs(vertices-b[key]))));mesh_comparisons+=1
    assert mesh_error<2e-6
    assert bpy.context.scene.render.fps==row['fps'] and row['sample_count']/row['fps']==1.
    results[name]=dict(native_sample_count=121,non_head_bone_comparisons=compared,
        original_gaze_error_deg=old_error,candidate_gaze_error_deg=new_error,
        max_non_head_matrix_error=bone_error,max_neck_head_location_change=locations,max_neck_head_scale_change=scales,
        evaluated_palm_finger_vertex_comparisons=hand_vertices,max_palm_finger_vertex_error_m=hand_error,
        equipped_phases=9,unchanged_visible_mesh_comparisons=mesh_comparisons,max_unchanged_vertex_error_m=mesh_error,
        unchanged_native_geometry_materials=True,unchanged_non_head_curves=True,loop_seconds=1.)
    print('## R130 reopened gaze RED/GREEN',name,old_error,new_error,'protected bone',bone_error,'mesh',mesh_error,flush=True)
(O/'saved_audit.json').write_text(json.dumps(dict(actions=results,recipe_sha256=sha(__file__),
    build_receipt_sha256=sha(O/'build_receipt.json'),author_review='pending',installed=False,
    coverage='121 native full-cycle phases, all non-head bones and scoped joint translations/scales;9 equipped phases of all unchanged visible mesh vertices. Does not certify continuous collisions, clinical neck limits, fresh cloth simulation, other facings/variants or live gameplay.'),indent=2)+'\n',newline='\n')
