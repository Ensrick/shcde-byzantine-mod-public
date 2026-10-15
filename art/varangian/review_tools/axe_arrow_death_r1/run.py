"""One owned hidden below-normal Blender stage; never overwrite a prior run."""
import datetime, json, os, subprocess, sys
from pathlib import Path
from common import R, H, O
stage = sys.argv[1]
assert stage.isidentifier() and (H / (stage + '.py')).is_file()
receipt = O / (stage + '_worker.json')
assert not receipt.exists()
command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe',
           '--background', '--factory-startup', '--threads', '4',
           '--python-exit-code', '1', '--python', str(H / (stage + '.py'))]
item = {'stage': stage, 'runner_pid': os.getpid(), 'command': command,
        'state': 'RUNNING', 'start_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
with (O / (stage + '.log')).open('xb') as log, (O / (stage + '.err')).open('xb') as err:
    child = subprocess.Popen(command, cwd=R, stdout=log, stderr=err,
                             creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    item['child_pid'] = child.pid
    receipt.write_text(json.dumps(item, indent=2))
    code = child.wait()
item.update(state='COMPLETE' if code == 0 else 'FAILED', exit_code=code,
            end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
receipt.write_text(json.dumps(item, indent=2))
raise SystemExit(code)
