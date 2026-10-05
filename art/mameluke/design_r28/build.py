"""Fit newly supplied Seljuk eagle shield to existing verified grip, no arm edits."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r27/manifest.json').read_text());probe=json.loads((H.parent/'design_r27/shield_probe.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];handframe=rig.matrix_world@rig.pose.bones['hand_l'].matrix;land=json.loads((H.parent/'design_r16/grip_landmarks.json').read_text());anchor=handframe@Vector(land['channel_center_hand_local']);up=(handframe.to_3x3()@(-Vector(land['channel_axis_hand_local']))).normalized();out=(handframe.to_3x3()@Vector((-.9887530208,0,-.1495576203))).normalized();out=(out-up*out.dot(up)).normalized();right=up.cross(out).normalized();rotation=Matrix((right,-out,up)).transposed().to_4x4()
audition=json.loads((H/'fit_probe.json').read_text())['selected'];assert audition and audition['total']==0
diameter=audition['diameter_m'];fit=Matrix(audition['fit']);out=Vector(audition['out'])
with bpy.data.libraries.load(probe['prepared'],link=False) as (a,b):b.objects=[x['object'] for x in probe['objects']]
added=[]
for ob in b.objects:
 bpy.context.scene.collection.objects.link(ob);world=ob.matrix_world.copy();ob.name='Mameluke_Seljuk_Eagle_Shield_R28';ob.parent=rig;ob.parent_type='BONE';ob.parent_bone='hand_l';bpy.context.view_layer.update();ob.matrix_world=fit@world;ob.hide_render=False;ob.hide_viewport=False;ob['attachment']='Original R16 grip channel carried by unchanged R19 hand_l. Donor lacks straps; retained original handle.';added.append(ob.name)
hidden=[];handle='Mameluke_Original_Round_VikingShieldHandle_R16'
for ob in bpy.context.scene.objects:
 if ob.name.startswith('Mameluke_Original_Round_') and ob.name!=handle:ob.hide_render=True;ob.hide_viewport=True;hidden.append(ob.name)
assert not bpy.data.objects[handle].hide_render
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r28/Mameluke_Woven_Team_Cloth_Seljuk_Eagle_Shield_R28.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'added_objects':added,'old_shield_hidden':hidden,'retained_handle':handle,'shield_diameter_m':diameter,'shield_rotation_about_grip_deg':audition['angle_deg'],'shield_plane_offset_from_grip_m':audition['offset_m'],'rig':'Shared_Humanoid_CC0_Rig','parent_bone':'hand_l','hand_grip_local':land['channel_center_hand_local'],'hand_grip_axis_local':land['channel_axis_hand_local'],'anchor_world':list(anchor),'shield_outward_world':list(out),'fit_matrix':list(map(list,fit)),'shield_import_probe':probe,'source_archive_receipt':json.loads(Path('D:/CodexArt/shcde-mameluke-design/seljuk_shield_source/source_receipt.json').read_text()),'review_directory':'D:/CodexArt/shcde-mameluke-design/design_r28/review','scope':'New original Seljuk shield, original map reconstruction and rigid hand attachment only; no arm, wrist, hand mesh, other poses/geometry/material edits. Old rejected shell hidden; retain its central grip handle. R27 lowered woven turban and sash preserved.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R28 saved',m['candidate_sha256'],flush=True)
