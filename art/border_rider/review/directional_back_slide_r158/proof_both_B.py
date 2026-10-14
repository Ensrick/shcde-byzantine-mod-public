import runpy
from pathlib import Path
O = Path(__file__).resolve().parent
for ident in ('standing_aim_3', 'standing_aim_4'):
    assert (O / ('build_' + ident + '_B.json')).exists()
    runpy.run_path(str(O / ('proof_' + ident + '_B.py')), run_name='__main__')
