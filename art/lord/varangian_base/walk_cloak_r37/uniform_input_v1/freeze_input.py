"""Record immutable small receipts after the actual static shell gate passes."""
from pathlib import Path
import hashlib
import json

OWN=Path(__file__).resolve().parent
ROOT=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
gate=json.loads((ROOT/'exact_gate.json').read_text())
assert gate['status']=='PASS' and gate['total_contact_pairs']==0
assert gate['actual_shell']['total_contact_pairs']==0 and gate['actual_shell']['surface_count']==34
assert gate['actual_shell']['contact_exemptions']==[]
assert gate['input_sha256']==sha(ROOT/'input.npz')
for original,target in [('exact_gate.json','STATIC_INPUT_GATE.json'),('area_metrics.json','AREA_METRICS.json')]:
    assert not (OWN/target).exists()
    (OWN/target).write_bytes((ROOT/original).read_bytes())
files=['prepare_input.py','fork_helpers.py','contact_gate_uniform.py','fixed_triangle_connectivity.py',
       'check_input.py','test_input_guards.py','INPUT_GUARD_PROBES.json','STATIC_INPUT_GATE.json',
       'AREA_METRICS.json','README.md','freeze_input.py']
artifacts=['input.npz','fit.json','inventory.json','area_metrics.json','exact_gate.json','INPUT_GUARD_PROBES.json','check_input.log']
receipt={'status':'FROZEN INPUT AND STATIC ACTUAL 2 MM SHELL GATE PASS; MOTION UNTESTED',
         'source':gate['actual_source_readback'],'source_sha256':gate['source_sha256'],
         'grid':[88,37],'vertices':3256,'quads':3132,'triangles':6264,
         'original_fitted_knots_exact':1554,'original_per_face_uv_corners_exact':5904,
         'pins':[0,1,17,18,19,20,35,36],'original121_spine_targets':'EXACT',
         'new_solver_aggregate_mass_kg':2.6825,'new_solver_equal_vertex_mass_kg':2.6825/3256,
         'fixed_connectivity':gate['oriented_fixed_connectivity'],
         'static_base_contact_pairs':0,'static_actual2mm_shell_contact_pairs':0,
         'static_actual_surfaces':34,'static_phase':240,
         'actual_shell':[6512,13020],'actual_sheet_triangles':12528,'actual_rim_triangles':492,
         'files':{str(OWN/name):sha(OWN/name) for name in files},
         'artifacts':{str(ROOT/name):sha(ROOT/name) for name in artifacts},
         'native_simulations':0,'native_saves':0,'limits':gate['limits']}
target=OWN/'INPUT_FREEZE.json';assert not target.exists()
target.write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n',encoding='utf-8')
assert not (ROOT/'INPUT_FREEZE.json').exists()
(ROOT/'INPUT_FREEZE.json').write_bytes(target.read_bytes())
print(json.dumps({'status':receipt['status'],'freeze_sha256':sha(target),'files':receipt['files']},indent=2))
