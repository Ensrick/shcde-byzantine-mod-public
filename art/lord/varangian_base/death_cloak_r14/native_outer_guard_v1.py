"""Remove only the redundant nested private collision surface; audit full action."""
from pathlib import Path
import sys,json,hashlib
outer_here=Path(__file__).parent
sys.path.insert(0,str(outer_here))
from outer_guard_envelope import keep_outer_guard
outer_parent=outer_here/'native_guard_only_v1.py'
outer_gate=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/guard_only_v1/outer_guard_preflight.json')
assert json.loads(outer_gate.read_text())['pass_targets']
def setup_single_envelope():
 global outer_geometry_receipt
 outer_geometry_receipt=keep_outer_guard(helmet_guard,bpy.data.objects['Lord_Helmet_Cylinder.001'],gk)
 bpy.context.view_layer.update()
 assert outer_geometry_receipt['vertices']==810 and outer_geometry_receipt['faces']==1616
 print('## Exact outer helmet envelope retained; redundant nested surface removed',flush=True)
outer_code=outer_parent.read_text()
outer_marker='check_outward_scene=check_guard_ownership;check_guard_ownership()'
assert outer_code.count(outer_marker)==1
outer_code=outer_code.replace(outer_marker,'setup_single_envelope();'+outer_marker)
exec(compile(outer_code,str(outer_parent),'exec'),globals())
report.update(outer_guard_geometry=outer_geometry_receipt,
 outer_guard_preflight_sha256=hashlib.sha256(outer_gate.read_bytes()).hexdigest(),
 outer_guard_parent_sha256=hashlib.sha256(outer_parent.read_bytes()).hexdigest(),
 outer_guard_helper_sha256=hashlib.sha256((outer_here/'outer_guard_envelope.py').read_bytes()).hexdigest(),
 scope=report['scope']+' Only the redundant enclosed private helmet surface was removed; retained envelope coordinates are exact. Complete saved/review gates remain mandatory.')
(out/'report.json').write_text(json.dumps(report,indent=2))
