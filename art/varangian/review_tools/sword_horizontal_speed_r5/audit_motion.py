"""Measure the saved cut, actual blade plane and full recovery."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).absolute().parent))
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_speed_r5'
r=json.loads((OUT/'manifest.json').read_text());END=r['frames'][1];ACTIVE=r['body_active_frames'][1];CUT0,CUT1=r['delivery_frames'];fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
candidate=OUT/r['candidate'];assert hashlib.sha256(candidate.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
for o in sc.objects:
    if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
tip=Vector(fit['tip_local']);axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local'])
def at(t):
    sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update();return weapon.matrix_world.copy()
rows=[]
for i in range(4*(END-25)+1):
    t=25+i*.25;a=at(max(25,t-.0625));b=at(min(END,t+.0625));m=at(t)
    velocity=(b@tip-a@tip)/((min(END,t+.0625)-max(25,t-.0625))/30)
    s=rig.pose.bones['upperarm_r'].head;e=rig.pose.bones['lowerarm_r'].head;w=rig.pose.bones['hand_r'].head
    long=(m.to_3x3()@axis).normalized();perp=velocity-long*velocity.dot(long)
    error=math.degrees(math.asin(min(1,abs((m.to_3x3()@normal).normalized().dot(perp.normalized()))))) if perp.length>1e-5 else None
    rows.append({'frame':t,'elbow_flex_deg':math.degrees((e-s).angle(w-e)),
        'arm_reach_fraction':(w-s).length/((e-s).length+(w-e).length),'tip_world':list(m@tip),
        'tip_speed_m_s':velocity.length,'tip_vertical_velocity_m_s':velocity.z,'blade_plane_error_deg':error})
cut=[x for x in rows if CUT0+.25<=x['frame']<=CUT1-.25]
at(25);start={b.name:b.matrix_basis.copy() for b in rig.pose.bones};at(END)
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


from continuity import scan
report['continuity']=scan(rows,r['followthrough_frames'][0],ACTIVE)
delivery=[x for x in rows if CUT0+.25<=x['frame']<=CUT1-.25]
groups=[delivery[int(len(delivery)*i/3):int(len(delivery)*(i+1)/3)] for i in range(3)]
report['delivery_third_mean_tip_speed_m_s']=[sum(x['tip_speed_m_s'] for x in g)/len(g) for g in groups]
windup=[x for x in rows if 27<=x['frame']<=CUT0-.25]
report['preparation_mean_tip_speed_m_s']=sum(x['tip_speed_m_s'] for x in windup)/len(windup)
report['delivery_mean_tip_speed_m_s']=sum(x['tip_speed_m_s'] for x in delivery)/len(delivery)
(OUT/'motion_checks.json').write_text(json.dumps(report,indent=2))
print('WHOLE_ACTION_CONTINUITY',json.dumps(report['continuity']),flush=True)
print('DELIVERY',report['delivery_third_mean_tip_speed_m_s'],report['preparation_mean_tip_speed_m_s'],report['delivery_mean_tip_speed_m_s'],flush=True)
assert not report['continuity']['stop_then_restart_windows'], 'Inherited follow-through/recovery stop and restart remains'
assert all(a<b for a,b in zip(report['delivery_third_mean_tip_speed_m_s'],report['delivery_third_mean_tip_speed_m_s'][1:]))
assert report['delivery_mean_tip_speed_m_s']>1.5*report['preparation_mean_tip_speed_m_s']
