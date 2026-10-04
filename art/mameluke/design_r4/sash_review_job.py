"""Single headless process avoids repeated driver-startup delays."""
import runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
for script in ('build_sash.py','audit_sash.py','render_sash.py'):
    print('## stage',script,flush=True)
    if script=='render_sash.py' and (HERE/'review/sash_media_receipt.json').exists():sys.argv.append('--after-only')
    runpy.run_path(str(HERE/script),run_name='__main__')
