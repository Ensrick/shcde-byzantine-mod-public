"""One active actual helmet collision, archived inactive added wall.

Version1 failed Python adapter compilation before creating a setup/physics.
This version injects into the adapter's edit list, outside string literals.
No rendered assets, original action, targets or physics parameters change.
"""
from pathlib import Path
import hashlib,json
lord_single_base=Path(__file__).with_name('native_anatomical_collar.py')
assert hashlib.sha256(lord_single_base.read_bytes()).hexdigest()=='0876667af0c473b61ce654101c33a5e6a49577d381aa847d761383854e0d77e7'
lord_single_code=lord_single_base.read_text()
lord_single_marker='lord_collar_code=lord_collar_builder.read_text()'
lord_single_old='helmet_guard,helmet_guard_scale=add_solid_guard(coll)'
lord_single_new=lord_single_old+'''
for modifier in list(helmet_guard.modifiers):
 if modifier.type=='COLLISION':helmet_guard.modifiers.remove(modifier)
assert not any(m.type=='COLLISION' for m in helmet_guard.modifiers)
helmet_actual=[o for o in coll.objects if o.name=='R14 unified collision Lord_Helmet_Cylinder.001']
assert len(helmet_actual)==1 and any(m.type=='COLLISION' for m in helmet_actual[0].modifiers)
assert not helmet_actual[0].collision.use_normal
print('## Single actual helmet collider; extra wall archived inactive',flush=True)
'''
assert lord_single_code.count(lord_single_marker)==1
lord_single_code=lord_single_code.replace(lord_single_marker,f'ANATOMICAL_EDITS.append(({lord_single_old!r},{lord_single_new!r}))\n'+lord_single_marker)
compile(lord_single_code,str(lord_single_base),'exec')
exec(compile(lord_single_code,str(lord_single_base),'exec'),globals())
report.update(helmet_collision_experiment='Actual original helmet collision only; private added guard geometry archived with no collision modifier. Normal response remains baseline False.')
(out/'report.json').write_text(json.dumps(report,indent=2))
