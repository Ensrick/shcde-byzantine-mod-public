"""Supported native garment with a preflighted invisible helmet wall.

The donor helmet, original action and all visible body assets are unchanged.
"""
from pathlib import Path
import hashlib,json
lord_here=Path(__file__).parent
lord_base=lord_here/'native_unified_clasp.py'
assert hashlib.sha256(lord_base.read_bytes()).hexdigest()=='33d97ea8c8e776d1b84ca06ac6707e86204eab4c45e6a9669fe8028dba1c7b6e'
lord_helper=lord_here/'solid_helmet_guard.py'
assert hashlib.sha256(lord_helper.read_bytes()).hexdigest()=='c8228d3ac22c108434dd6a1a918d6d4be9a35033e361212e6d179c8900497959'
lord_preflight=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/unified_clasp_v2/solid_guard_preflight.json')
assert hashlib.sha256(lord_preflight.read_bytes()).hexdigest()=='346a74a50f119d4f7564d354c6f9086207fe72977d06433c928df5193b010252'
lord_gate=json.loads(lord_preflight.read_text())
assert lord_gate['pass_guard'] and lord_gate['samples']==649 and lord_gate['pins']==39 and not lord_gate['unsafe']
assert lord_gate['minimum_distance']>=.005
exec(compile(lord_helper.read_text(),str(lord_helper),'exec'),globals())
lord_outer=lord_base.read_text();lord_marker='EFFECTIVE_RECIPE=code\n';assert lord_outer.count(lord_marker)==1
lord_edits=[('ob.collision.thickness_outer=.010','ob.collision.thickness_outer=.002'),
 ('floor.collision.thickness_outer=.004','floor.collision.thickness_outer=.002'),
 ('c.distance_min=.005','c.distance_min=.002'),
 ('if f==lo:','if f>=lo and (f%10==0 or f==hi):'),
 ("checkpoint=out/'preview_120.npz'","checkpoint=out/f'preview_{f:03d}.npz'"),
 ("(out/'preview_120.json')","(out/f'preview_{f:03d}.json')"),
 ('Early raw native standing snapshot only; incomplete action, no quality approval','Raw native phase snapshot only; incomplete action, no quality approval'),
 ("cl=cloth.modifiers.new('R14 complete cloak native Cloth','CLOTH');s=cl.settings",
  "helmet_guard,helmet_guard_scale=add_solid_guard(coll)\ncl=cloth.modifiers.new('R14 complete cloak native Cloth','CLOTH');s=cl.settings")]
lord_injection=f"for old,new in {lord_edits!r}:\n assert code.count(old)==1,old\n code=code.replace(old,new)\n"
lord_outer=lord_outer.replace(lord_marker,lord_injection+lord_marker)
exec(compile(lord_outer,str(lord_base),'exec'),globals())
report.update(physics_padding=dict(body_outer=.002,cloth_distance=.002,floor_outer=.002,display_shell=.002),
 helmet_guard_helper_sha256=sha(Path(__file__).with_name('solid_helmet_guard.py')),
 helmet_guard_preflight_sha256=sha(lord_preflight),
 helmet_guard=dict(vertices=len(helmet_guard.data.vertices),faces=len(helmet_guard.data.polygons),parent_bone=helmet_guard.parent_bone,maximum_wall_thickness_m=.002),
 scope=report['scope']+' Private closed2mm helmet surface walls preserve the neck opening; original rendered helmet and collider remain. No numerical gate relaxation.')
(out/'report.json').write_text(json.dumps(report,indent=2))
