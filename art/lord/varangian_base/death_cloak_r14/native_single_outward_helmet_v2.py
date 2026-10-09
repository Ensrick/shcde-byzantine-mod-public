"""One actual outward helmet response, verified before and throughout physics.

V1 multiline injection dedented the normal flag and list append out of the
collider loop. It is rejected as a startup-contract failure, not this test's
cloth verdict. V2 leaves that loop verbatim and changes the named private
helmet after creation, with pre-solve and per-frame actual settings checks.
"""
from pathlib import Path
import hashlib,json
lord_outward_base=Path(__file__).with_name('native_shoulder_supports.py')
assert hashlib.sha256(lord_outward_base.read_bytes()).hexdigest()=='f899b4924e4ae21c89f736ec75526b9d85d827df695ba7d0faf92c9c3b8fc3d0'
lord_outward_helper=Path(__file__).with_name('seam_self_contact.py')
exec(compile(lord_outward_helper.read_text(),str(lord_outward_helper),'exec'),globals())
def check_outward_scene():
 expected=[o for o in protected if len(references[o.name][0])]
 assert len(colliders)==len(expected)
 assert [o.name for o in colliders if o.collision.use_normal]==['R14 unified collision Lord_Helmet_Cylinder.001']
 assert not any(m.type=='COLLISION' for m in helmet_guard.modifiers)
 for ob in colliders:
  original=bpy.data.objects[ob.name.removeprefix('R14 unified collision ')]
  assert original.collision is None or ob.collision.as_pointer()!=original.collision.as_pointer()
 assert c.use_collision and c.use_self_collision and not c.vertex_group_self_collisions and not c.vertex_group_object_collisions
lord_outward_edits=[
 ('check_actual_shoulder_goals()','compare_fixture_targets()'),
 ('helmet_guard,helmet_guard_scale=add_solid_guard(coll)',
  '''helmet_guard,helmet_guard_scale=add_solid_guard(coll)
for modifier in list(helmet_guard.modifiers):
 if modifier.type=='COLLISION':helmet_guard.modifiers.remove(modifier)
helmet_actual=bpy.data.objects['R14 unified collision Lord_Helmet_Cylinder.001']
helmet_actual.collision.use_normal=True
assert not any(m.type=='COLLISION' for m in helmet_guard.modifiers)
print('## One actual outward helmet; added wall archived inactive',flush=True)'''),
 ('c.friction=5','c.friction=5\ncheck_outward_scene()\nprint("## Actual outward response verified1/",len(colliders),flush=True)'),
 ('for f in range(1,hi+1):\n scene.frame_set(f);bpy.context.view_layer.update();q,t=gk.world_mesh(cloth)',
  'for f in range(1,hi+1):\n check_outward_scene()\n scene.frame_set(f);bpy.context.view_layer.update();q,t=gk.world_mesh(cloth)')]
lord_outward_code=lord_outward_base.read_text();lord_outward_marker='lord_shoulder_code=lord_shoulder_base.read_text()'
assert lord_outward_code.count(lord_outward_marker)==1
lord_outward_code=lord_outward_code.replace(lord_outward_marker,f'lord_shoulder_edits.extend({lord_outward_edits!r})\n'+lord_outward_marker)
exec(compile(lord_outward_code,str(lord_outward_base),'exec'),globals())
check_outward_scene()
report.update(helmet_collision_response=dict(actual_normal=True,added_wall_active=False,all_other_actual_normals=False,pre_solve_and_every_frame_checked=True),
 scope=report['scope']+'Only the actual closed helmet collider has outward normal response; all other actual response flags remain False. Added wall is an inactive archived mesh. No internal-self or object-collision exclusions. Complete actual response ownership is checked before and throughout native physics; final whole-body/garment gates retained.')
(out/'report.json').write_text(json.dumps(report,indent=2))
