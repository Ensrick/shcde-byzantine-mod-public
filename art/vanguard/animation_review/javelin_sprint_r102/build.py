"""Equip the approved complete R92 sprint; preserve every body key and original fist."""
import hashlib, json, os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent; AR=HERE.parent; ROOT=HERE.parents[3]
m=json.loads((AR/'sprint_guard_r92/manifest.json').read_text())
probe=json.loads((AR/'death_arrow_r97/probe.json').read_text())['r85']
source=Path(m['scene']); sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)==m['sha256']
assert json.loads((AR/'sprint_guard_r92/approval.json').read_text())['scene_sha256']==m['sha256']
assert sha(probe['scene'])==probe['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;rig=bpy.data.objects[m['rig']];ps=rig.pose.bones
assert rig.animation_data.action.name==m['action']
assert max(abs(x-y) for n,rows in probe['rest'].items() for a,b in zip(rows,rig.data.bones[n].matrix_local) for x,y in zip(a,b))<1e-6
scene.frame_set(1);bpy.context.view_layer.update()

def center(side):
    points=[ps[f'{f}_0{i}_{side}'].head.copy() for f in ('index','middle','ring','pinky') for i in (1,2,3)]
    points += [ps[f'{f}_03_{side}'].tail.copy() for f in ('index','middle','ring','pinky')]
    return ps['hand_'+side].matrix.inverted()@(sum(points,Vector())/len(points))

names={'javelin':'Vanguard_Javelin_Throw','spare_b':'Vanguard_Javelin_Left_B','spare_c':'Vanguard_Javelin_Left_C'}
props85=probe['frames']['1']['props'];mounts={};rows={}
for key,name in names.items():
    o=bpy.data.objects[name];side='r' if key=='javelin' else 'l';bone='hand_'+side
    local=Matrix(props85[name]['relative'][bone]);fist=center(side)
    # Keep the approved cylindrical grasp/channel. Reverse the shaft about its
    # grasp point if necessary so its tip points up, without changing the hand.
    axis=local.to_3x3().col[2].normalized()
    near=local.translation+axis*(fist-local.translation).dot(axis)
    if key=='javelin':
        # Actual fist-centre observation replaces old socket translations only.
        local.translation += fist-near
        near=fist.copy()
    initial=(rig.matrix_world@ps[bone].matrix@local).to_3x3().col[2].normalized()
    flipped=initial.z<0
    if flipped:
        local=Matrix.Translation(near)@Matrix.Rotation(3.141592653589793,4,local.to_3x3().col[0].normalized())@Matrix.Translation(-near)@local
    o.animation_data_clear()
    for c in list(o.constraints):o.constraints.remove(c)
    o.parent=rig;o.parent_type='BONE';o.parent_bone=bone
    o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION'
    # Blender's bone-parent frame is at the tail, not the bone's head matrix.
    o.matrix_basis=Matrix.Translation((0,-ps[bone].length,0))@local
    o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    mounts[key]=(bone,local)
    rows[key]=dict(object=name,bone=bone,tip_reversed_about_grip=flipped)
bpy.context.view_layer.update()

# Choose a constant along-haft grip position that clears the ground throughout
# the complete unchanged loop. Never move a hand or stretch the weapon to fit.
for key,(bone,local) in list(mounts.items()):
    o=bpy.data.objects[names[key]];delta=0.0
    for f in range(1,42,1):
        scene.frame_set(f);bpy.context.view_layer.update()
        W=rig.matrix_world@ps[bone].matrix@local;axis=W.to_3x3().col[2].normalized()
        assert axis.z>.25,(key,f,'Carry channel is too horizontal for an upright shaft',axis.z)
        zmin=min((W@v.co).z for v in o.data.vertices)
        delta=max(delta,(.065-zmin)/axis.z)
    local.translation += local.to_3x3().col[2].normalized()*max(delta,0)
    o.matrix_basis=Matrix.Translation((0,-ps[bone].length,0))@local
    mounts[key]=(bone,local);rows[key]['along_haft_raise_m']=max(delta,0)
    rows[key]['hand_relative']=[list(r) for r in local]

for name in ('Vanguard_Sword','Vanguard_Javelin_Left_A'):
    o=bpy.data.objects.get(name)
    if o:o.hide_render=True;o.hide_set(True)
sheathed=bpy.data.objects['Vanguard_Sword_Sheathed'];sheathed.hide_render=False;sheathed.hide_set(False)
scene.frame_set(1);bpy.context.view_layer.update()
mount_error=max(abs(a-b) for key,(bone,local) in mounts.items()
                for ra,rb in zip(bpy.data.objects[names[key]].matrix_world,rig.matrix_world@ps[bone].matrix@local)
                for a,b in zip(ra,rb))
assert mount_error<2e-5,mount_error
out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-sprint-r102/equipped'
out.mkdir(parents=True,exist_ok=True)
for count in (3,2,1):
    for key in ('spare_b','spare_c'):
        o=bpy.data.objects[names[key]];hidden=count<(2 if key=='spare_b' else 3)
        o.hide_render=hidden;o.hide_set(hidden)
    dest=out/f'vanguard_sprint_javelin{count}_r102.blend';assert not dest.exists()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    record=dict(scene=str(dest),sha256=sha(dest),rig=rig.name,action=m['action'],kit=f'javelin{count}',
                source_scene=str(source),source_sha256=m['sha256'],source_manifest='../sprint_guard_r92/manifest.json',
                approved_mount_source=dict(scene=probe['scene'],sha256=probe['sha256'],frame=1),
                mounts=rows,source_body_action_unchanged=True,original_fingers_unchanged=True,
                mount_checkpoint_max_error=mount_error,raw_render_root=str(out/f'javelin{count}'),
                status='PROPOSED; equipped sprinting candidate pending saved contact checks and complete visual review; no export or install.',
                scope='Preserve complete approved R92 body motion and appearance. Equip rigid javelins on original fists using approved R85 channel orientations; reverse tips and slide only along shafts for floor clearance. Hide drawn sword and unused spares; show original sheathed sword.')
    (HERE/f'manifest_javelin{count}.json').write_text(json.dumps(record,indent=2)+'\n')
    if count==3:(HERE/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
    print('## R102 equipped candidate saved',count,record['sha256'],flush=True)
assert sha(source)==m['sha256']
