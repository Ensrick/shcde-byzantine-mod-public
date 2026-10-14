"""Fresh attack profile from independent references; never mutate a failed trial."""
import json,math
import migrate_c,migrate_b
def install(rig,source):
 p=migrate_c.install(rig,source);p['schema']='varangian_axe_overhead_reference_frame/2';p['shoulder_twist_deg']=[-175,155];sh=rig.pose.bones[p['names']['Shoulder']]
 old=str(math.radians(50));lo=str(math.radians(175));hi=str(math.radians(155));changed=0
 for fc in rig.animation_data.drivers:
  if old in fc.driver.expression:fc.driver.expression=fc.driver.expression.replace('-'+old,'-'+lo).replace(old,hi);changed+=1
 assert changed==2
 sh.id_properties_ui('twist').update(min=-math.radians(175),max=math.radians(155),soft_min=-math.radians(175),soft_max=math.radians(155))
 p['property_ui_bounds']=migrate_c.ui_signature(rig,p);p['drivers']=[{'data_path':fc.data_path,'array_index':fc.array_index,'expression':fc.driver.expression,'variables':[(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path) for v in fc.driver.variables]} for fc in rig.animation_data.drivers];p['scope']='Fresh source attack-only mechanical frame calibration: independent original human reference−61.7..153.8deg twist and independent approved sword checkpoint−171.9..123deg. Rounded bounds−175..155, shoulder cone175; no clinical ROM claim. Stable fitting, actual geometry and visual review separate.';p=json.loads(json.dumps(p));rig['R4_arm_profile']=json.dumps(p);rig.update_tag(refresh={'OBJECT'});__import__('bpy').context.view_layer.update();validate(rig,p);return p
def validate(rig,p,clearance=None):return migrate_c.validate(rig,p,clearance)
