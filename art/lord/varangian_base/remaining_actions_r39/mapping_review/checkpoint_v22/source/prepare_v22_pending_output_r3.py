"""Unused output-only R3 after observed external capacity recovery; never launch."""
from pathlib import Path
import hashlib,json
OWN=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,value):
    assert not path.exists();path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def main():
    original=OWN/'dispatch_overhead_pending_v22_popen_r2.py'
    assert sha(original)=='5392d00923be7b4eeb7594e05e7da7771c2cb06d8b58de13055299f0b50fcce7'
    swaps=[(b'native_overhead_pending_v22_r2',b'native_overhead_pending_v22_r3'),
           (b'OVERHEAD_V22_POPEN_R2_FREEZE.json',b'OVERHEAD_V22_POPEN_R3_FREEZE.json')]
    raw=original.read_bytes();fresh=raw
    for old,new in swaps:assert fresh.count(old)>0;fresh=fresh.replace(old,new)
    inverse=fresh
    for old,new in reversed(swaps):inverse=inverse.replace(new,old)
    assert inverse==raw
    caller=OWN/'dispatch_overhead_pending_v22_popen_r3.py';assert not caller.exists();caller.write_bytes(fresh)
    native=OWN/'OVERHEAD_V22_FREEZE.json';assert sha(native)=='461c603c16b4e12a0d8584b7e2ad4693e491a4b24b07d1a9473224432d31bfe1'
    delta=OWN/'PENDING_V22_R3_DELTA.json';write(delta,dict(status='PREPARED UNLAUNCHED unused-output R3 only; peer/new token required',
        original_sha256=sha(original),caller_sha256=sha(caller),original_bytes=len(raw),inverse_raw_bytes_exact=True,
        replacements=[(a.decode(),b.decode()) for a,b in swaps],native_sha256=sha(OWN/'stage_overhead_pending_v22.py'),
        native_freeze_sha256=sha(native),source_schema_guard_policy_unchanged=True,native_launches=0))
    package=read(OWN/'OVERHEAD_V22_POPEN_R2_FREEZE.json')
    package['status']='FROZEN UNLAUNCHED V22 R3 unused output only; explicit new root lease required'
    for path in (caller,Path(__file__),delta):package['inputs'][path.as_posix()]=sha(path)
    package['fresh_output']='native_overhead_pending_v22_r3; G53/G54 used outputs and refusals preserved'
    package['exact_cli']='py -3 -B art/lord/varangian_base/remaining_actions_r39/mapping_review/dispatch_overhead_pending_v22_popen_r3.py --resource-grant <NEW_EXCLUSIVE_ROOT_GRANT>'
    target=OWN/'OVERHEAD_V22_POPEN_R3_FREEZE.json';write(target,package)
    for path,digest in package['inputs'].items():assert sha(path)==digest,path
    print(json.dumps(dict(caller_sha256=sha(caller),package_sha256=sha(target),delta_sha256=sha(delta),native_launches=0)))
if __name__=='__main__':main()
