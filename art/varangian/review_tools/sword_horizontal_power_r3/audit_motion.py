"""Measure the saved cut, actual blade plane and full recovery."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_power_r3'
r=json.loads((OUT/'manifest.json').read_text());fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
candidate=OUT/r['candidate'];assert hashlib.sha256(candidate.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
tip=Vector(fit['tip_local']);axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local'])
def at(t):
    sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update();return weapon.matrix_world.copy()
rows=[]
for i in range(497):
    t=25+i*.25;a=at(max(25,t-.0625));b=at(min(149,t+.0625));m=at(t)
    velocity=(b@tip-a@tip)/((min(149,t+.0625)-max(25,t-.0625))/30)
    s=rig.pose.bones['upperarm_r'].head;e=rig.pose.bones['lowerarm_r'].head;w=rig.pose.bones['hand_r'].head
    long=(m.to_3x3()@axis).normalized();perp=velocity-long*velocity.dot(long)
    error=math.degrees(math.asin(min(1,abs((m.to_3x3()@normal).normalized().dot(perp.normalized()))))) if perp.length>1e-5 else None
    rows.append({'frame':t,'elbow_flex_deg':math.degrees((e-s).angle(w-e)),
        'arm_reach_fraction':(w-s).length/((e-s).length+(w-e).length),'tip_world':list(m@tip),
        'tip_speed_m_s':velocity.length,'tip_vertical_velocity_m_s':velocity.z,'blade_plane_error_deg':error})
cut=[x for x in rows if 69.25<=x['frame']<=76.75]
at(25);start={b.name:b.matrix_basis.copy() for b in rig.pose.bones};at(149)
end_error=max(abs(x-y) for n,m in start.items() for a,b in zip(m,rig.pose.bones[n].matrix_basis) for x,y in zip(a,b))
report={'candidate_sha256':r['candidate_sha256'],'rows':rows,'sample_count':len(rows),
    'cut_mean_blade_plane_error_deg':sum(x['blade_plane_error_deg'] for x in cut)/len(cut),
    'cut_max_blade_plane_error_deg':max(x['blade_plane_error_deg'] for x in cut),
    'cut_tip_height_range_m':[min(x['tip_world'][2] for x in cut),max(x['tip_world'][2] for x in cut)],
    'cut_peak_tip_speed_m_s':max(x['tip_speed_m_s'] for x in cut),'guard_recovery_basis_max_error':end_error,
    'limits':['Kinematic observations, no impact force simulation.','Blade plane measured against velocity perpendicular to its shaft.','No universal anatomical or continuous collision certificate.']}
(OUT/'motion_checks.json').write_text(json.dumps(report,indent=2));print('MOTION',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
assert end_error<1e-5
assert report['cut_max_blade_plane_error_deg']<15

delivery=[x for x in rows if 69.5<=x['frame']<=76.5]
groups=[delivery[:10],delivery[10:20],delivery[20:]]
speeds=[sum(x['tip_speed_m_s'] for x in g)/len(g) for g in groups]
report['delivery_third_mean_tip_speed_m_s']=speeds
(OUT/'motion_checks.json').write_text(json.dumps(report,indent=2))
print('DELIVERY_SPEED',speeds,flush=True)
assert speeds[0]<speeds[1]<speeds[2]

windup=[x for x in rows if 33<=x["frame"]<=68.5]
report["preparation_mean_tip_speed_m_s"]=sum(x["tip_speed_m_s"] for x in windup)/len(windup)
report["preparation_peak_tip_speed_m_s"]=max(x["tip_speed_m_s"] for x in windup)
report["delivery_mean_tip_speed_m_s"]=sum(x["tip_speed_m_s"] for x in delivery)/len(delivery)
report["delivery_median_tip_speed_m_s"]=sorted(x["tip_speed_m_s"] for x in delivery)[len(delivery)//2]
(OUT/"motion_checks.json").write_text(json.dumps(report,indent=2))
print("PREP_VS_DELIVERY",report["preparation_mean_tip_speed_m_s"],report["preparation_peak_tip_speed_m_s"],report["delivery_mean_tip_speed_m_s"],flush=True)
assert report["delivery_mean_tip_speed_m_s"]>2*report["preparation_mean_tip_speed_m_s"]
assert report["delivery_median_tip_speed_m_s"]>report["preparation_peak_tip_speed_m_s"]
