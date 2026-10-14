"""Inspect native grip plane and actual anatomy of flagged clothing triangles."""
import bpy,json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path.insert(0,str(H));import geometry,arm_fk_i
b=json.loads((O/'build_receipt_l.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];rows=[]
for f in [0,8,16,26,32,32.5,34,36,40]:
 sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();model=arm_fk_i.Arm(rig,b['profile'],Matrix(b['weapon_mount']));q=model.start();q[-1]=0;m=model.fk(q);normal=m['ForearmRoll'][:3,:3].T@m['weapon'][:3,0];roll=math.degrees(math.atan2(normal[2],normal[0]));roll=(roll+90)%180-90
 v,t,w=geometry.surface('Varangian_Armour_Torso');tree=BVHTree.FromPolygons(v,t,all_triangles=True);cv,ct,cw=geometry.surface('Walk R2 cloak | Shoulder wrap');pairs=BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(tree);categories={'body_no_deform_arm':0,'arm_or_joint_garment':0};anatomy=[]
 for a,z in pairs:
  vals=[geometry.deform_armweight(w[i],'r')+geometry.deform_armweight(w[i],'l') for i in t[z]];kind='body_no_deform_arm' if max(vals)<=.01 else 'arm_or_joint_garment';categories[kind]+=1
  if len(anatomy)<8:anatomy.append({'cloak_tri':a,'torso_tri':z,'arm_weights':vals})
 rows.append({'frame':f,'normal_in_zero_roll_frame':list(normal),'plane_aligned_roll_deg':roll,'cloak_torso_contacts':categories,'sample_contact_anatomy':anatomy})
(O/'plane_audit_l.json').write_text(json.dumps({'state':'NATIVE_GRIP_PLANE_AND_CONTACT_ANATOMY_DIAGNOSTIC','rows':rows,'scene_saved':False},indent=2)+'\n');print('NATIVE_PLANE_AUDIT',[(r['frame'],r['plane_aligned_roll_deg'],r['cloak_torso_contacts']) for r in rows],flush=True)
