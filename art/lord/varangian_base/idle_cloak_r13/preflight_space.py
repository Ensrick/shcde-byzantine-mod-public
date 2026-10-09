"""Read-only free-space gate before native/render/review output writes.

Python args: OUTPUT_ROOT. Needs2GiB reserve; follows nearest existing parent.
"""
import json, shutil, sys
from pathlib import Path

target = Path(sys.argv[-1]).resolve()
parent = target
while not parent.exists():
    assert parent != parent.parent, 'No output filesystem found.'
    parent = parent.parent
free = shutil.disk_usage(parent).free
result = dict(output_root=str(target), free_bytes=free, required_free_bytes=2*1024**3,
              pass_space=free >= 2*1024**3,
              scope='Free-space prerequisite only; not write permission, scene integrity or successful artifact creation.')
print(json.dumps(result, indent=2))
raise SystemExit(0 if result['pass_space'] else 2)
