"""Use only the thicker helmet proxy with a separately verified starting fit.

All visible source body/helmet contacts remain audited. No contact exemption.
"""
from pathlib import Path
import hashlib,json,numpy as np
guard_parent=Path(__file__).with_name('native_head_margin_v1.py')
guard_root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
guard_gate_path=guard_root/'head_margin_v1/guard_only_margin_preflight.json'
guard_fit=guard_root/'rest_guard_fit_v5'
assert json.loads(guard_gate_path.read_text())['pass_margin']
assert hashlib.sha256((guard_fit/'rest_fit.npz').read_bytes()).hexdigest()=='0f535333660b4122dc4c5da722e60172317f94ad92b4fc4ea07745b80d67f1d5'
assert json.loads((guard_fit/'initial_shell_audit.json').read_text())['pass_shell']
def load_guard_adapter(path):
 text=path.read_text();old='code=soft_base.read_text()';assert text.count(old)==1
 return text.replace(old,"code=soft_base.read_text().replace('rest_fit_v4','rest_guard_fit_v5')")
def check_guard_ownership():
 wanted={'R14 unified collision '+ob.name for ob in protected if len(references[ob.name][0]) and ob.name!='Lord_Helmet_Cylinder.001'}|{'R14 thin helmet guard'}
 assert len(colliders)==27 and {ob.name for ob in colliders}==wanted
 assert [ob.name for ob in colliders if ob.collision.use_normal]==['R14 thin helmet guard']
 assert not any(m.type=='COLLISION' for m in helmet_actual.modifiers)
 assert any(m.type=='COLLISION' for m in helmet_guard.modifiers) and helmet_guard in list(c.collection.objects)
 for ob in colliders:
  original=bpy.data.objects['Lord_Helmet_Cylinder.001' if ob==helmet_guard else ob.name.removeprefix('R14 unified collision ')]
  assert original.collision is None or original.collision.as_pointer()!=ob.collision.as_pointer()
 assert c.use_collision and c.use_self_collision and not c.vertex_group_self_collisions and not c.vertex_group_object_collisions
def setup_guard_only():
 global check_outward_scene
 assert not any(m.type=='COLLISION' for m in helmet_guard.modifiers)
 for modifier in list(helmet_actual.modifiers):
  if modifier.type=='COLLISION':helmet_actual.modifiers.remove(modifier)
 helmet_guard.modifiers.new('R14 sole outward helmet-wall response','COLLISION')
 helmet_guard.collision.thickness_outer=.002;helmet_guard.collision.thickness_inner=.001;helmet_guard.collision.cloth_friction=.05
 helmet_guard.collision.use_normal=True;helmet_guard.collision.use_culling=False
 colliders.remove(helmet_actual);colliders.append(helmet_guard)
 check_outward_scene=check_guard_ownership;check_guard_ownership()
 print('## Sole thicker helmet proxy; original rendered helmet remains fully audited',flush=True)
code=guard_parent.read_text()
old="code=base.read_text();marker='edits=['";assert code.count(old)==1
code=code.replace(old,"code=load_guard_adapter(base);marker='edits=['")
old="print('## Private head/helmet outer3mm; approved input margin6.5mm',flush=True)";assert code.count(old)==1
code=code.replace(old,old+'; setup_guard_only()')
exec(compile(code,str(guard_parent),'exec'),globals())
check_guard_ownership()
report.update(helmet_collision_response=dict(actual_helmet_collider_active=False,added_wall_active=True,proxy_normal=True,all_other_actual_normals=False,pre_solve_and_every_frame_checked=True),
              source_parent_adapter_sha256=hashlib.sha256(guard_parent.read_bytes()).hexdigest(),guard_input_margin_receipt_sha256=hashlib.sha256(guard_gate_path.read_bytes()).hexdigest(),
              selected_starting_fit='rest_guard_fit_v5',
              scope='Complete connected native cloak from body/gear/proxy-clear initial3D rest;120 elastic .999 nominal goals,48 steps,head3mm/other2mm margins. Sole thicker2mm helmet-wall proxy replaces the private thin-helmet collider; visible helmet/body/source assets/actions remain unchanged and all actual rendered contacts are audited. Physical attachment drift is not exact pins. No exclusions, raw/display projection, wind/noise, sprites or install; full saved and visual gates remain.')
(out/'report.json').write_text(json.dumps(report,indent=2))
