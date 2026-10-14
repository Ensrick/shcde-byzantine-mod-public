"""Explicit new attack calibration, frozen before trial motion; approved idle untouched."""
import bpy,json,sys,copy,math
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_combat_idle_r1'));import arm_controls as original
def install(rig,source):
 original.validate(rig,source);p=copy.deepcopy(source);p.update(schema='varangian_axe_overhead_guard/1',swing_cone_deg=175,shoulder_twist_deg=[-50,50],native_elbow_flex_deg=[5,135],alert_elbow_flex_deg=[8,120],forearm_roll_deg=[-90,90],elbow_outward_min_m=-.015)
 sh=rig.pose.bones[p['names']['Shoulder']];sh['swing_cone_deg']=175.;sh['twist_limit_deg']=50.
 oldangle='1.3962634015954636';newangle=str(math.radians(175));oldtw='0.6981317007977318';newtw=str(math.radians(50));changed=0
 for fc in rig.animation_data.drivers:
  d=fc.driver
  if oldangle in d.expression or oldtw in d.expression:d.expression=d.expression.replace(oldangle,newangle).replace(oldtw,newtw);changed+=1
 assert changed==5,changed
 elbow=rig.pose.bones[p['names']['Elbow']];c=next(c for c in elbow.constraints if c.type=='LIMIT_ROTATION');c.max_x=math.radians(135-p['neutral_flex_deg'])
 roll=rig.pose.bones[p['names']['ForearmRoll']];c=next(c for c in roll.constraints if c.type=='LIMIT_ROTATION');c.min_y=-math.pi/2;c.max_y=math.pi/2
 p['drivers']=[{'data_path':fc.data_path,'array_index':fc.array_index,'expression':fc.driver.expression,'variables':[(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path) for v in fc.driver.variables]} for fc in rig.animation_data.drivers];p['constraint_signatures']={n:original.constraint_signature(rig.pose.bones[n]) for n in p['constraint_signatures']};p['scope']='New attack-only candidate calibration: full overhead shoulder elevation, stable ±50deg axial twist, original hinge/roll and fixed transforms. No clinical ROM claim; full contacts/visual review separate.';p=json.loads(json.dumps(p));rig['R4_arm_profile']=json.dumps(p);rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update();original.validate(rig,p);return p
