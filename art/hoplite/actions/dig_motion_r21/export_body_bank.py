"""Export dense, rest-aware reusable human motion + separate equipment paths.

Run on the validated saved candidate. This review bank is NOT an approved game
action. Matching rests transfer exactly; different human proportions need a
rest-aware adapter and a fresh tool fit. No character source is overwritten.
"""
import bpy, json, sys, hashlib
from pathlib import Path

H=Path(__file__).resolve().parent
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; scene=bpy.context.scene
check=json.loads((H/'out/reopened_checks.json').read_text())
source=Path(bpy.data.filepath).resolve()
source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
if check.get('candidate_sha256') != source_sha:
    raise ValueError('Checks do not belong to this scene')
if not check.get('mechanical_checks_passed'):
    raise ValueError('Refuse to publish a review bank with failed mechanical checks')
names=[b.name for b in rig.data.bones]
data={
    'schema':'shared_human_motion_review/2','id':'dig_motion_r21_review',
    'status':'PROPOSED; author review pending','author_approved':False,'installed':False,
    'scene_sha256':source_sha,'baseline_tag':'hoplite-dig-primed-v14',
    'scope':'Human skeleton and source-rest motion. Props are separate tracks; receiver clothes/shield need their own fit review.',
    'fps':scene.render.fps/scene.render.fps_base,'fps_integer':scene.render.fps,'fps_base':scene.render.fps_base,
    'duration_s':(scene.frame_end-scene.frame_start)/(scene.render.fps/scene.render.fps_base),
    'body_bones':names,'rig_world':[list(r) for r in rig.matrix_world],
    'rig_rest':{b.name:{'parent':b.parent.name if b.parent else None,'matrix':[list(r) for r in b.matrix_local],
                      'use_inherit_rotation':b.use_inherit_rotation,'inherit_scale':b.inherit_scale,'use_local_location':b.use_local_location} for b in rig.data.bones},
    'phase_bank':{'frames':[],'rotation_quaternion':{n:[] for n in names},'location':{n:[] for n in names},'scale':{n:[] for n in names}},
    'evaluated_armature_matrices':[], 'equipment_tracks':[],
    'tool_contacts':json.loads((H/'../dig_r20/out/key/p14_key.json').read_text())['hand_rel'],
    'timing_note':'Dense 60fps 3D review. Native dig/fill phase retiming is a separate step after author approval.',
}
for f in range(scene.frame_start,scene.frame_end+1):
    scene.frame_set(f); bpy.context.view_layer.update()
    bank=data['phase_bank'];bank['frames'].append(f)
    for n in names:
        b=rig.pose.bones[n]
        bank['rotation_quaternion'][n].append(list(b.rotation_quaternion));bank['location'][n].append(list(b.location));bank['scale'][n].append(list(b.scale))
    data['evaluated_armature_matrices'].append({n:[list(r) for r in rig.pose.bones[n].matrix] for n in names})
    data['equipment_tracks'].append({n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in ('B3_Shovel','B3_Soil_Lump','Byzantine_Left_Forearm_Shield')})
out=H/'out/shared_human_dig_r21_review.json';out.write_text(json.dumps(data,separators=(',',':'))+'\n')
print('R21_BODY_BANK',json.dumps({'path':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bones':len(names),'frames':len(data['phase_bank']['frames'])}),flush=True)
