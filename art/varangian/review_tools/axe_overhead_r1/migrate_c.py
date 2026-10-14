"""Complete attack calibration including F-curve-evaluated property hard bounds."""
import json,math
import migrate_b
def ui_signature(rig,p):
 sh=rig.pose.bones[p['names']['Shoulder']]
 return {k:{n:sh.id_properties_ui(k).as_dict()[n] for n in ['min','max']} for k in ['swing_x','swing_z','twist']}
def install(rig,source):
 p=migrate_b.install(rig,source);sh=rig.pose.bones[p['names']['Shoulder']]
 for k in ['swing_x','swing_z','twist']:
  bound=math.radians(p['swing_cone_deg'] if k!='twist' else p['shoulder_twist_deg'][1]);sh.id_properties_ui(k).update(min=-bound,max=bound,soft_min=-bound,soft_max=bound)
 p['property_ui_bounds']=ui_signature(rig,p);rig['R4_arm_profile']=json.dumps(p);return p
def validate(rig,p,clearance=None):
 if ui_signature(rig,p)!=p['property_ui_bounds']:raise ValueError('Changed animation-property hard bounds')
 return migrate_b.original.validate(rig,p,clearance)
