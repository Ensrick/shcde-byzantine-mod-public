"""Two tiny owned Python children; actual Windows retained-handle exit queries."""
import ctypes, hashlib, importlib.util, json, os, subprocess, sys, time
from pathlib import Path
OWN=Path(__file__).resolve().parent
HELPER=OWN.parent/'owned_exit_v1/owned_process.py'
def sha(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
assert os.name=='nt' and sha(HELPER)=='a78840b8320a0c9d7f440261f03bd32e87dce81955f20b1d76a87457693483af'
spec=importlib.util.spec_from_file_location('_actual_exit_os',HELPER);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
api=m.Windows();rows=[];started=time.monotonic()
for requested in [0,7]:
 child=None
 try:
  before=api.now()
  child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import sys; sys.stdin.readline(); sys.exit('+str(requested)+')'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  handle=child._handle;identity=api.identity(handle)
  assert identity.pid==child.pid and Path(identity.exe).resolve()==Path(sys.executable).resolve() and before<=identity.creation_filetime<=api.now()
  assert api.priority(handle)==0x4000
  assert api.exited_code(handle) is None  # actual WAIT_TIMEOUT on retained handle
  time.sleep(.1)
  live=api.memory(handle);assert live['private_bytes']<30_000_000 and live['peak_working_set_bytes']<30_000_000
  child.communicate(b'exit\n',timeout=2)
  actual=api.exited_code(handle);waited=child.wait(timeout=2)
  assert actual==waited==requested and handle==child._handle
  rows.append(dict(pid=child.pid,initial_identity=m.asdict(identity),same_original_handle=True,alive_wait_timeout=True,actual_exit_code=actual,retained_wait_exit_code=waited,live_memory_bytes=live,owned_closed=True))
 finally:
  if child is not None:
   if child.poll() is None:child.kill()
   child.wait(timeout=2)
assert time.monotonic()-started<10
result=dict(status='PASS ACTUAL WINDOWS ORIGINAL-HANDLE EXIT QUERY INTEGRATION',native_blender_launches=0,owned_tiny_python_children=2,elapsed_seconds=time.monotonic()-started,helper_sha256=sha(HELPER),python_sha256=sha(sys.executable),rows=rows,limitations=['Actual WaitForSingleObject/GetExitCodeProcess/Popen identity/wait layer only; no injected native image-name shutdown error or Blender retry. Original helper/G46 unchanged/refused.'])
with (OWN/'RESULT.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2);stream.write('\n')
print(json.dumps(result))
