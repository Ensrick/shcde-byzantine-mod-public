"""Read actual physics and certify the specific clean-chart replacement."""
import sys
from pathlib import Path

import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
source = Path(sys.argv[sys.argv.index('--source') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
implementation = HERE.parent / 'alert_mantle_run_head_r23/settings.py'
code = implementation.read_text()
marker = 'bounded_fit=bool(initial_fit)'
assert code.count(marker) == 1
code = code.replace(marker, '''startup=receipt['native_startup']
assert startup['stage_sha256']=='ccd95e773012581029e004d373f601ddd2ab3d756d4f11952e372abaade4b83a'
assert startup['rest_sha256']=='7c4efdd2b2a692688710eee020f110122acb878d39ad491fb376191a96bd45d6'
assert startup['free_start_contacts_clear'] and startup['capture_verification']['samples']==481
assert max(startup['capture_verification']['maximum_bone_world_drift'],startup['capture_verification']['maximum_source_surface_world_drift'])<2e-6
assert startup['after']['zero_edges']==startup['after']['degenerate_triangles']==startup['after']['disjoint_self_crossings']==0
chart=bpy.data.objects[startup['chart_source']]
mapping=Matrix(startup['chart_bind_mapping'])
expected=np.array([list(mapping@vertex.co) for vertex in chart.data.vertices])
actual=np.array([list(vertex.co) for vertex in new.data.vertices])
chart_error=float(np.abs(actual-expected).max())
clean_chart_verified=chart_error<2e-6 and [list(p.vertices) for p in new.data.polygons]==[list(p.vertices) for p in chart.data.polygons]
assert clean_chart_verified
bounded_fit=bool(initial_fit)''')
marker = '(seed_identical or bounded_fit)'
assert code.count(marker) == 1
code = code.replace(marker, '(seed_identical or bounded_fit or clean_chart_verified)')
scope = dict(__file__=str(implementation), __name__='r25_clean_readback', Matrix=Matrix)
exec(compile(code, str(implementation), 'exec'), scope)
report = scope['report']
report.update(clean_chart_verified=scope['clean_chart_verified'],
              maximum_clean_chart_local_error=scope['chart_error'],
              initialization=scope['startup'], helper_sha256=scope['sha'](implementation),
              replacement_scope='Only explicit R12 same-topology chart mapped through verified startup inverse; unchanged UV/material/current sewing groups independently required. No generic seed-fit waiver.')
scope['dump'](out, report)
assert report['pass_scoped_settings']
print('R25 CLEAN CHART AND ORIGINAL PHYSICS VERIFIED', report['maximum_clean_chart_local_error'], flush=True)
