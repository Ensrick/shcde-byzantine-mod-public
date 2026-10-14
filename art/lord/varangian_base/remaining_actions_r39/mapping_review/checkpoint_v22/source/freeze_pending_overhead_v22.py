"""Seal only the narrow private-stage transaction; native grant remains separate."""
from pathlib import Path
import hashlib,json
OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write(path,value):
    assert not path.exists();path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def main():
    regression=WORK/'pending_regression_v22_r2/RESULT.json';tested=read(regression)
    for path,digest in tested['inputs'].items():assert sha(path)==digest
    assert len(tested['negative_cases'])==15 and tested['pending_only_positive']['review_eligible'] is False
    review=OWN/'PENDING_V22_PEER_REVIEW.json';peer=read(review)
    assert peer['verdict']=='PASS narrow source/transaction review only; native scene/audit untested'
    for path,digest in peer['inputs'].items():assert sha(path)==digest
    native=read(OWN/'OVERHEAD_V21_FREEZE.json')
    native['status']='FROZEN UNLAUNCHED V22 private PENDING-AUDIT stage; separate exclusive root native grant required'
    paths=[OWN/name for name in ('pending_stage_v22.py','pending_contract_v22.py','stage_overhead_pending_v22.py',
        'prepare_native_pending_v22.py','prepare_pending_dispatch_v22.py','dispatch_overhead_pending_v22_popen.py',
        'test_pending_overhead_v22.py','freeze_pending_overhead_v22.py','PENDING_V22_PEER_REVIEW.json')]+[regression]
    for path in paths:native['sha256'][path.as_posix()]=sha(path)
    native['changes_from_v21']='Actual original nullable action/slot/NLA/rig/mount context captured before edits; after unchanged fullkeys/static protection plus extra exact keyed frame0, save private pending scene and atomic receipt before unchanged full181 post-key loop. Producer publishes no RESULT/review eligibility.'
    native['output_contract']='Private PENDING-AUDIT artifact only. PENDING/frame0/context receipts may survive a failed resource run without conferring process/audit/review/movie success. Independent actual saved181 source/model/action/pose/geometry/fists/wrists/limits/grasp/critical safety audit required before review. Original precision/armor RED remain disclosed.'
    native['independent_review']=peer
    write(OWN/'OVERHEAD_V22_FREEZE.json',native)
    package=read(OWN/'OVERHEAD_V21_POPEN_R3_FREEZE.json')
    package['status']='FROZEN UNLAUNCHED V22 private PENDING-AUDIT transaction; original resource/owned process policy unchanged'
    for path in paths+[OWN/'OVERHEAD_V22_FREEZE.json']:
        package['inputs'][path.as_posix()]=sha(path)
    package['native_output']=native['output_contract']
    package['independent_review']=peer
    package['controlled_tests']='15 pending lineage/coverage/missing/false-eligibility negatives; exact original actual_phase, key/static/entry/recovery block, original post-key181 hard loop, command/stable_gate/resource_clean preservation proofs. No native or scene certification.'
    package['exact_cli']='py -3 -B art/lord/varangian_base/remaining_actions_r39/mapping_review/dispatch_overhead_pending_v22_popen.py --resource-grant <NEW_EXCLUSIVE_ROOT_GRANT>'
    write(OWN/'OVERHEAD_V22_POPEN_FREEZE.json',package)
    for mapping in (native['sha256'],package['inputs']):
        for path,digest in mapping.items():assert sha(path)==digest,('Frozen dependency changed',path)
    print(json.dumps(dict(status='FROZEN UNLAUNCHED private PENDING-AUDIT; all input hashes verified',
        native_sha256=sha(OWN/'stage_overhead_pending_v22.py'),caller_sha256=sha(OWN/'dispatch_overhead_pending_v22_popen.py'),
        native_freeze_sha256=sha(OWN/'OVERHEAD_V22_FREEZE.json'),package_sha256=sha(OWN/'OVERHEAD_V22_POPEN_FREEZE.json')),indent=2))
if __name__=='__main__':main()
