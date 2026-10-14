"""Fresh G49 output only; preserve exact G48 caller/refusal and V21 actor recipe."""
from pathlib import Path
import ast,hashlib,json
OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    source=OWN/'dispatch_overhead_resume_v21_popen.py'
    assert sha(source)=='b0375a66f2024b7dd665ec39885721e96e8ec1b2af2086b3e9e5f81f6adcbf5a'
    old=source.read_text();new=old
    replacements={'OVERHEAD_V21_POPEN_FREEZE.json':'OVERHEAD_V21_POPEN_R2_FREEZE.json',
                  'native_overhead_preview_v21_resume_r1':'native_overhead_preview_v21_resume_r2'}
    for before,after in replacements.items():
        assert new.count(before)>=1;new=new.replace(before,after)
    inverse=new
    for before,after in replacements.items():inverse=inverse.replace(after,before)
    assert inverse==old;ast.parse(new)
    target=OWN/'dispatch_overhead_resume_v21_popen_r2.py';assert not target.exists();target.write_text(new,encoding='utf-8')
    failure=WORK/'native_overhead_preview_v21_resume_r1/PROCESS.json';g48=read(failure)
    assert g48['native_launches']==0 and not g48['complete181_observed'] and g48['source_hash_unchanged']
    package=read(OWN/'OVERHEAD_V21_POPEN_FREEZE.json')
    package['status']='FROZEN fresh output R2 for explicit G49; original frozen V21 actor/guards/monitor unchanged'
    for p in (source,target,OWN/'prepare_v21_resume_output_r2.py',OWN/'OVERHEAD_V21_POPEN_FREEZE.json',failure):
        package['inputs'][p.as_posix()]=sha(p)
    package['derivation']={'changes_only':replacements,'exact_inverse_equals_original':True,'original_dispatcher_sha256':sha(source),'original_native_freeze_sha256':sha(OWN/'OVERHEAD_V21_FREEZE.json'),'G48_zero_child_receipt_sha256':sha(failure)}
    package['exact_cli']='py -3 -B art/lord/varangian_base/remaining_actions_r39/mapping_review/dispatch_overhead_resume_v21_popen_r2.py --resource-grant ROOT_G49_OVERHEAD_KEYSAVE_V21'
    freeze=OWN/'OVERHEAD_V21_POPEN_R2_FREEZE.json';assert not freeze.exists();freeze.write_text(json.dumps(package,indent=2)+'\n',encoding='utf-8')
    for p,value in package['inputs'].items():assert sha(p)==value
    native=read(OWN/'OVERHEAD_V21_FREEZE.json')
    for p,value in native['sha256'].items():assert sha(p)==value
    print(json.dumps(dict(status='FROZEN, exact output/package-name-only derivative, all hashes verified; no native launch',dispatcher_sha256=sha(target),package_sha256=sha(freeze),original_builder_sha256=sha(OWN/'resume_overhead_preview_v21.py')),indent=2))
if __name__=='__main__':main()
