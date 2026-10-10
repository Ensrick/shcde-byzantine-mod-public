"""Unapproved reusable shared human control bank; source hashes and gear cues."""
import json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
record=json.loads((H/'out/motion_native.json').read_bytes());checks=json.loads((H/'out/saved_motion_checks.json').read_bytes());assert checks['passed'] and checks['sha256']==record['sha256']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/record['scene']));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;scene=bpy.context.scene
rows=[]
for frame in range(scene.frame_start,scene.frame_end+1):
 scene.frame_set(frame);bpy.context.view_layer.update()
 rows.append({'frame':frame,'t':(frame-1)/120,'basis':{b.name:mat(b.matrix_basis) for b in pb},'tool':mat(bpy.data.objects['B3_Shovel'].matrix_world),'shield':mat(bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world)})
bank={'schema':'shared_human_native_review_bank/1','state':'UNAPPROVED_MOTION_TRIAL_EQUIPPED_CLEARANCE_OPEN','source_scene':record['scene'],'source_sha256':record['sha256'],'fps':120,'duration':3.2,'bones':{b.name:{'parent':b.parent.name if b.parent else None,'rest_matrix':mat(b.matrix_local),'length':b.length} for b in rig.data.bones},'frames':rows,'action':'Dig_T_Grip_Loaded_Shove_Lift_Dump_Recover','author_approved':False,'receiver_requirements':['Same shared skeleton/rest hierarchy or explicit retargeting','Refit receiver costume, both actual grips and tool station','Recheck all anatomy/equipment contacts and preview before export'],'installed':False,'full_dig_fill_ready':False}
(H/'out/shared_human_body_bank.json').write_text(json.dumps(bank,separators=(',',':'))+'\n',encoding='utf-8');print('SHARED_REVIEW_BANK',len(rows),len(rig.data.bones),flush=True)
