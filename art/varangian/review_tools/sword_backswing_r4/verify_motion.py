"""Fresh saved reach, hinge, edge-plane and delivered-speed observations."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_backswing_r4'
r=json.loads((OUT/'manifest.json').read_text());fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
tip=Vector(fit['tip_local']);axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local'])
def evaluated(t):
 sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
 return weapon.matrix_world.copy()
rows=[]
for i in range(193):
 t=25+i*.25;a=evaluated(max(25,t-.0625));b=evaluated(min(73,t+.0625));m=evaluated(t)
 velocity=(b@tip-a@tip)/(max(.001,min(73,t+.0625)-max(25,t-.0625))/30)
 s=rig.pose.bones['upperarm_r'].head;e=rig.pose.bones['lowerarm_r'].head;w=rig.pose.bones['hand_r'].head
 flex=math.degrees((e-s).angle(w-e));reach=(w-s).length/((e-s).length+(w-e).length)
 long=(m.to_3x3()@axis).normalized();perp=velocity-long*velocity.dot(long)
 error=math.degrees(math.asin(min(1,abs((m.to_3x3()@normal).normalized().dot(perp.normalized()))))) if perp.length>1e-5 else None
 rows.append({'frame':t,'elbow_flex_deg':flex,'shoulder_wrist_fraction_of_arm_length':reach,'tip_speed_m_s':velocity.length,'tip_vertical_velocity_m_s':velocity.z,'blade_plane_error_deg':error,'blade_axis_world':list(long),'tip_world':list(m@tip),'hand_world':list(rig.matrix_world@w)})
delivery=[x for x in rows if 43.5<=x['frame']<=54.5]
groups=[delivery[i:i+len(delivery)//3] for i in range(0,len(delivery),len(delivery)//3)][:3]
speeds=[sum(x['tip_speed_m_s'] for x in g)/len(g) for g in groups]
edge=[x for x in delivery if x['blade_plane_error_deg'] is not None and x['tip_vertical_velocity_m_s']<-.1]
report={'candidate_sha256':r['candidate_sha256'],'sample_count':len(rows),'rows':rows,'delivery_third_mean_tip_speed_m_s':speeds,
 'strike_end':min(rows,key=lambda x:abs(x['frame']-55)), 'windup_end':min(rows,key=lambda x:abs(x['frame']-43)),
 'descending_delivery_mean_plane_error_deg':sum(x['blade_plane_error_deg'] for x in edge)/len(edge),
 'descending_delivery_max_plane_error_deg':max(x['blade_plane_error_deg'] for x in edge),
 'limits':['Tip speed observations are kinematic; no impact force or sword inertia simulation.','A near-straight elbow is kept slightly bent, with original bone lengths and no hyperextension.','Constant blade mount; full mesh/contact and visual checks are separate.']}
(OUT/'motion_checks.json').write_text(json.dumps(report,indent=2))
print('DELIVERY_SPEED',speeds,'ELBOW',report['windup_end']['elbow_flex_deg'],report['strike_end']['elbow_flex_deg'],'EDGE',report['descending_delivery_mean_plane_error_deg'],flush=True)
assert speeds[0]<speeds[1]<speeds[2]
assert report['strike_end']['elbow_flex_deg']<5.5

peak=report['windup_end']
assert peak['blade_axis_world'][1]>.8, peak
print('BACKSWING_PEAK',peak['blade_axis_world'],peak['tip_world'],peak['hand_world'],flush=True)
