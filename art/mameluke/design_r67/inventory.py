"""Read sealed native mounted lance donor and untouched Mameluke recipient."""
from pathlib import Path
import bpy, json, hashlib, numpy as np
from mathutils import Matrix, Vector
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
approval=json.loads((R/'art/cataphract/review/downward_lance_r67/author_approval.json').read_text(encoding='utf-8'))
donor=Path(approval['candidate_scene'])
recipient=Path('D:/CodexArt/shcde-mameluke-design/design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(donor)==approval['candidate_sha256']
inv=json.loads((H.parent/'design_r63/source_inventory.json').read_text(encoding='utf-8'))
assert sha(recipient)==inv['native_mameluke']['sha256']
BODY=['pelvis','spine_01','spine_02','spine_03','clavicle_r','clavicle_l','neck_01','Head','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r']
rows={};samples=[]
for kind,path in [('donor',donor),('recipient',recipient)]:
    bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
    scene.frame_set(1 if kind=='donor' else 0);bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
    setup=json.loads(rig['cataphract_arm_guard_setup'])
    lance=bpy.data.objects['Cataphract_Lance' if kind=='donor' else 'Mameluke_Arabic_Lance_R42']
    hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
    station=1.375 if kind=='donor' else .65
    rows[kind]=dict(path=str(path),sha256=sha(path),setup=setup,
        bones={b.name:dict(rest=list(map(list,b.matrix_local)),basis=list(map(list,rig.pose.bones[b.name].matrix_basis)),mode=rig.pose.bones[b.name].rotation_mode) for b in rig.data.bones},
        lance_hand_relative=list(map(list,hand.inverted()@lance.matrix_world)),
        palm_local=list(hand.inverted()@(lance.matrix_world@Vector((0,0,station)))),
        shaft_hand_axis=list((hand.inverted().to_3x3()@lance.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),
        horse_idle=horse.animation_data.action.name,
        rig_world=list(map(list,rig.matrix_world)))
    if kind=='donor':
        bone_names=BODY+list(setup['controls'].values())
        for f in np.arange(0,100.5,.5):
            scene.frame_set(int(f)+1,subframe=float(f%1));bpy.context.view_layer.update()
            samples.append(dict(frame=float(f),basis=[list(map(list,rig.pose.bones[n].matrix_basis)) for n in bone_names],
                rig_world=list(map(list,rig.matrix_world)),horse_basis=[list(map(list,b.matrix_basis)) for b in horse.pose.bones],
                lance_world=list(map(list,lance.matrix_world)),hand_world=list(map(list,rig.matrix_world@rig.pose.bones['hand_r'].matrix))))
        rows[kind]['sample_bones']=bone_names;rows[kind]['horse_bones']=[b.name for b in horse.pose.bones]
same=[]
for n,b in rows['donor']['bones'].items():
    if n in rows['recipient']['bones']:
        err=float(np.max(np.abs(np.array(b['rest'])-np.array(rows['recipient']['bones'][n]['rest']))))
        assert err<1e-6,(n,err)
        same.append(n)
assert rows['donor']['setup']==rows['recipient']['setup'],'Native arm guard differs'
result=dict(approval=approval,scenes=rows,shared_rest_bones=same,source_kind='Author-approved local whole mounted action, derived from Quaternius CC0 Punch_Cross; not motion capture',original_meshes_modified=False)
(H/'inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
np.savez_compressed(H/'donor_samples.npz',frames=np.array([s['frame'] for s in samples]),basis=np.array([s['basis'] for s in samples]),rig_world=np.array([s['rig_world'] for s in samples]),horse_basis=np.array([s['horse_basis'] for s in samples]),lance_world=np.array([s['lance_world'] for s in samples]),hand_world=np.array([s['hand_world'] for s in samples]))
print('## R67 donor samples',len(samples),'shared native rest bones',len(same),flush=True)
print('## R67 palm/shaft',json.dumps({k:{n:r[n] for n in ['palm_local','shaft_hand_axis']} for k,r in rows.items()}),flush=True)
