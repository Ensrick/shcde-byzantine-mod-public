import runpy
from pathlib import Path
O = Path(__file__).resolve().parent
for ident in ('standing_aim_3', 'standing_aim_4'):
    assert (O / ('build_' + ident + '_C.json')).exists()
    runpy.run_path(str(O / ('render_' + ident + '_C.py')), run_name='__main__')
