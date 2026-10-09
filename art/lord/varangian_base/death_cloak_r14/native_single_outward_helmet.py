"""One actual outward helmet response on the checked120-support source.

Compared with shoulderV1, deactivate the redundant wall collider and enable
normal response only on the actual helmet. No local self-contact exception.
Targets/rest/controller use the exact previously audited fixture; complete
saved target and simulated garment gates remain required.
"""
from pathlib import Path
import hashlib,json
lord_outward_base=Path(__file__).with_name('native_shoulder_supports.py')
assert hashlib.sha256(lord_outward_base.read_bytes()).hexdigest()=='f899b4924e4ae21c89f736ec75526b9d85d827df695ba7d0faf92c9c3b8fc3d0'
lord_outward_helper=Path(__file__).with_name('seam_self_contact.py')
exec(compile(lord_outward_helper.read_text(),str(lord_outward_helper),'exec'),globals())
lord_outward_edits=[
 ('check_actual_shoulder_goals()','compare_fixture_targets()'),
 ('helmet_guard,helmet_guard_scale=add_solid_guard(coll)',
  '''helmet_guard,helmet_guard_scale=add_solid_guard(coll)
for modifier in list(helmet_guard.modifiers):
 if modifier.type=='COLLISION':helmet_guard.modifiers.remove(modifier)
assert not any(m.type=='COLLISION' for m in helmet_guard.modifiers)
print('## Added helmet wall archived inactive',flush=True)'''),
 ('ob.collision.use_culling=False;colliders.append(ob)',
  '''ob.collision.use_culling=False
assert original.collision is None or original.collision.as_pointer()!=ob.collision.as_pointer()
ob.collision.use_normal=(original.name=='Lord_Helmet_Cylinder.001')
colliders.append(ob)''')]
lord_outward_code=lord_outward_base.read_text();lord_outward_marker='lord_shoulder_code=lord_shoulder_base.read_text()'
assert lord_outward_code.count(lord_outward_marker)==1
lord_outward_code=lord_outward_code.replace(lord_outward_marker,f'lord_shoulder_edits.extend({lord_outward_edits!r})\n'+lord_outward_marker)
exec(compile(lord_outward_code,str(lord_outward_base),'exec'),globals())
assert [o.name for o in colliders if o.collision.use_normal]==['R14 unified collision Lord_Helmet_Cylinder.001']
assert not c.vertex_group_self_collisions and not c.vertex_group_object_collisions
report.update(helmet_collision_response=dict(actual_normal=True,added_wall_active=False,all_other_actual_normals=False),
 scope=report['scope']+'The added helmet wall is an inactive archived mesh. Only the actual closed helmet collider has normal response; all other actual response flags remain False. No seam-self exception or object-collision exclusions. All final whole-body/garment acceptance gates retained.')
(out/'report.json').write_text(json.dumps(report,indent=2))
