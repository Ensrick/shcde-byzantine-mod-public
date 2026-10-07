"""Approved R37 complete relaxed idle on current appearance; rigid equipment only."""
import bpy,json,hashlib,os,sys
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
current=json.loads((AR/'javelin_sprint_r102/manifest.json').read_text())
source=json.loads((AR/'CURRENT_REVIEW.json').read_text())['relaxed_idle_review']
source_path=AR/source['scene'];probe=json.loads((HERE/'probe.json').read_text())
grips=json.loads((AR/'death_arrow_r97/probe.json').read_text())['r85']
assert sha(current['scene'])==current['sha256']==json.loads((AR/'javelin_sprint_r102/approval.json').read_text())['scene_sha256']
assert sha(source_path)==source['sha256']==probe['r37']['sha256']
assert source['author_approval']['quote']=="Ok, good good. Let's see the attack animations"
assert probe['comparison']['rest_error']==0 and not probe['comparison']['parent_mismatches']
assert probe['comparison']['current_only']==['VANGUARD_R55_ARM_R_Twist']
assert sha(grips['scene'])==grips['sha256']
bpy.ops.wm.open_mainfile(filepath=current['scene']);rig=bpy.data.objects[current['rig']];scene=bpy.context.scene
with bpy.data.libraries.load(str(source_path),link=False) as (src,dst):dst.actions=[source['action']]
action=dst.actions[0];action.name='Vanguard_R103_Equipped_R37_Relaxed_Idle';action.use_fake_user=True
ac.play(rig,action)
# The one extra existing review-rig skinning bridge follows the full forearm.
# Keep its local basis identity; it is not a new joint or motion correction.
extra=rig.pose.bones['VANGUARD_R55_ARM_R_Twist'];extra.matrix_basis=Matrix.Identity(4)
for f in (1,157):
    for field in ('rotation_quaternion','location','scale'):extra.keyframe_insert(field,frame=f)
scene.frame_start=1;scene.frame_end=157;scene.render.fps=24;scene.frame_set(1);bpy.context.view_layer.update()
assert max(abs(x-y) for n,entry in probe['r37']['bones'].items() for a,b in zip(entry['rest'],rig.data.bones[n].matrix_local) for x,y in zip(a,b))==0

def fist(side):
    ps=rig.pose.bones
    pts=[ps[f'{n}_0{i}_{side}'].head.copy() for n in ('index','middle','ring','pinky') for i in (1,2,3)]
    pts += [ps[f'{n}_03_{side}'].tail.copy() for n in ('index','middle','ring','pinky')]
    return ps['hand_'+side].matrix.inverted()@(sum(pts,Vector())/len(pts))

names={'javelin':'Vanguard_Javelin_Throw','spare_b':'Vanguard_Javelin_Left_B','spare_c':'Vanguard_Javelin_Left_C','shield':'Vanguard_Kite_Shield'}
mounts={};rows={};props=grips['frames']['1']['props']
for key,name in names.items():
    o=bpy.data.objects[name];side='r' if key=='javelin' else 'l';bone='hand_'+side;local=Matrix(props[name]['relative'][bone]);flip=False
    if key!='shield':
        axis=local.to_3x3().col[2].normalized();palm=fist(side);near=local.translation+axis*(palm-local.translation).dot(axis)
        if key=='javelin':local.translation+=palm-near;near=palm.copy()
        flip=(rig.matrix_world@rig.pose.bones[bone].matrix@local).to_3x3().col[2].normalized().z<0
        if flip:local=Matrix.Translation(near)@Matrix.Rotation(3.141592653589793,4,local.to_3x3().col[0].normalized())@Matrix.Translation(-near)@local
    o.animation_data_clear()
    for c in list(o.constraints):o.constraints.remove(c)
    o.parent=rig;o.parent_type='BONE';o.parent_bone=bone;o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION'
    o.matrix_basis=Matrix.Translation((0,-rig.pose.bones[bone].length,0))@local
    o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    mounts[key]=(bone,local);rows[key]={'object':name,'bone':bone,'tip_reversed_about_grip':flip}

for key,(bone,local) in list(mounts.items()):
    delta=0.
    if key!='shield':
        for f in range(1,158):
            scene.frame_set(f);bpy.context.view_layer.update();world=rig.matrix_world@rig.pose.bones[bone].matrix@local;axis=world.to_3x3().col[2].normalized()
            assert axis.z>.25,(key,f,axis.z)
            delta=max(delta,(.065-min((world@v.co).z for v in bpy.data.objects[names[key]].data.vertices))/axis.z)
        local.translation+=local.to_3x3().col[2].normalized()*max(delta,0)
    bpy.data.objects[names[key]].matrix_basis=Matrix.Translation((0,-rig.pose.bones[bone].length,0))@local
    rows[key]['along_haft_raise_m']=max(delta,0);rows[key]['hand_relative']=[list(r) for r in local]
    mounts[key]=(bone,local)
for name in ('Vanguard_Sword','Vanguard_Javelin_Left_A'):
    o=bpy.data.objects[name];o.hide_render=True;o.hide_set(True)
o=bpy.data.objects['Vanguard_Sword_Sheathed'];o.hide_render=False;o.hide_set(False)
scene.frame_set(1);bpy.context.view_layer.update()
out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-idle-r103/equipped';out.mkdir(parents=True,exist_ok=True)
for count in (3,2,1):
    for key in ('spare_b','spare_c'):
        o=bpy.data.objects[names[key]];hidden=count<(2 if key=='spare_b' else 3);o.hide_render=hidden;o.hide_set(hidden)
    dest=out/f'vanguard_relaxed_javelin{count}_r103.blend';assert not dest.exists()
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    m={'scene':str(dest),'sha256':sha(dest),'rig':rig.name,'action':action.name,'kit':f'javelin{count}','body_source_scene':str(source_path.relative_to(REPO)),'body_source_sha256':source['sha256'],'body_source_action':source['action'],'body_source_rig':'Shared_Humanoid_CC0_Rig','appearance_source_scene':current['scene'],'appearance_source_sha256':current['sha256'],'appearance_source_manifest':'../javelin_sprint_r102/manifest.json','geometry_source_manifest':'../sprint_guard_r92/manifest.json','approved_mount_source':{'scene':grips['scene'],'sha256':grips['sha256'],'frame':1},'mounts':rows,'frames':[1,157],'source_fps':24,'preview_fps':12,'extra_bridge_bone':'VANGUARD_R55_ARM_R_Twist','body_source_author_quote':source['author_approval']['quote'],'raw_render_root':str(out/f'javelin{count}'),'status':'PROPOSED; complete equipped relaxed idle; saved checks and material review pending; no export/install.'}
    (HERE/f'manifest_javelin{count}.json').write_text(json.dumps(m,indent=2)+'\n')
    if count==3:
        (HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        (HERE/'manifest_unfitted.json').write_text(json.dumps(m,indent=2)+'\n')
    print('## R103 equipped relaxed idle saved',count,m['sha256'],flush=True)
assert sha(source_path)==source['sha256'] and sha(current['scene'])==current['sha256']
