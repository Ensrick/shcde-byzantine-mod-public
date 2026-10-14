"""Fresh unused output only; preserve original V22 native transaction and G53 failure."""
from pathlib import Path
import hashlib,json
OWN=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,value):
    assert not path.exists();path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def main():
    original=OWN/'dispatch_overhead_pending_v22_popen.py'
    assert sha(original)=='aef3ba55796d06a7020c508f987322ffce2045f1127dfe446e6da6a46e99aa3e'
    replacements=[(b'native_overhead_pending_v22_r1',b'native_overhead_pending_v22_r2'),
        (b'OVERHEAD_V22_POPEN_FREEZE.json',b'OVERHEAD_V22_POPEN_R2_FREEZE.json')]
    source=original.read_bytes();fresh=source
    for old,new in replacements:
        assert fresh.count(old)>0;fresh=fresh.replace(old,new)
    inverse=fresh
    for old,new in reversed(replacements):inverse=inverse.replace(new,old)
    assert inverse==source
    caller=OWN/'dispatch_overhead_pending_v22_popen_r2.py';assert not caller.exists();caller.write_bytes(fresh)
    native=OWN/'OVERHEAD_V22_FREEZE.json';assert sha(native)=='461c603c16b4e12a0d8584b7e2ad4693e491a4b24b07d1a9473224432d31bfe1'
    delta=OWN/'PENDING_V22_R2_DELTA.json'
    write(delta,dict(status='PREPARED UNLAUNCHED output/package-only derivative; peer review and new root token still required',
        original_sha256=sha(original),caller_sha256=sha(caller),original_bytes=len(source),
        reverse_replacements_exact_original_bytes=True,allowed_replacements=[(a.decode(),b.decode()) for a,b in replacements],
        native_sha256=sha(OWN/'stage_overhead_pending_v22.py'),native_freeze_sha256=sha(native),
        schema_and_allguards_unchanged=True,native_launches=0))
    package=read(OWN/'OVERHEAD_V22_POPEN_FREEZE.json')
    package['status']='FROZEN UNLAUNCHED V22 R2 unused output only; new exclusive root token required'
    for path in (caller,Path(__file__),delta):package['inputs'][path.as_posix()]=sha(path)
    package['exact_cli']='py -3 -B art/lord/varangian_base/remaining_actions_r39/mapping_review/dispatch_overhead_pending_v22_popen_r2.py --resource-grant <NEW_EXCLUSIVE_ROOT_GRANT>'
    package['fresh_output']='native_overhead_pending_v22_r2; original G53 r1 zero-child gate refusal preserved'
    target=OWN/'OVERHEAD_V22_POPEN_R2_FREEZE.json';write(target,package)
    for path,digest in package['inputs'].items():assert sha(path)==digest,path
    print(json.dumps(dict(caller_sha256=sha(caller),package_sha256=sha(target),delta_sha256=sha(delta),native_launches=0)))
if __name__=='__main__':main()
