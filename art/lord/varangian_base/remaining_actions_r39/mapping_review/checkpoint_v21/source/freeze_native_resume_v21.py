"""Seal a reviewed key/save-only resume without accepting G45's refused process."""
from pathlib import Path
import hashlib,json

OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
DURABLE=WORK/'native_overhead_preview_v20_popen_r1/output'

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):
    assert not p.exists();p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')

def main():
    receipt=read(WORK/'resume_regression_v21/RESULT.json')
    assert receipt['builder_sha256']==sha(OWN/'resume_overhead_preview_v21.py')
    assert receipt['dispatcher_sha256']==sha(OWN/'dispatch_overhead_resume_v21_popen.py')
    assert len(receipt['resume_output_negative_cases'])==6
    native=read(OWN/'OVERHEAD_V20_FREEZE.json')
    native['status']='FROZEN UNLAUNCHED V21 key/save-only UNACCEPTED draft; new exclusive root lease required'
    for p in (OWN/'resume_overhead_preview_v21.py',OWN/'prepare_native_resume_v21.py',OWN/'freeze_native_resume_v21.py',OWN/'test_resume_overhead_v21.py',
              WORK/'resume_regression_v21/RESULT.json',WORK/'native_overhead_preview_v20_popen_r1/COMPLETE_PREKEY_VERIFIED.json',
              WORK/'native_overhead_preview_v20_popen_r1/PROCESS.json'):
        native['sha256'][p.as_posix()]=sha(p)
    for name in ('PREKEY.json','ACTUAL_PREKEY_SURFACES.npz','ACTUAL_PREKEY_MATRICES.json','ORIGINAL_STATIC_SIGNATURE.json',
                 'ORIGINAL_ARM_BASES_REST_CONSTRAINTS.json','NATIVE_CHANGED_FINGER_NEGATIVE.json',
                 'ORIGINAL_NATIVE_NGON_POLYGONS.json','source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz'):
        p=DURABLE/name;native['sha256'][p.as_posix()]=sha(p)
    native['output_contract']='Fresh private key/save resume; original source unchanged. G45 overall REFUSED; exact complete181 pre-key observations reused only after hash/source/domain checks. Fresh actual181 keyed geometry/native pose equality and a clean new resource result required. Separate UNACCEPTED draft only; no cloth/export/promotion.'
    native['coverage']='Exact G45 durable original-source/V19-plan/body/fists/wrists/human-bounds/finite shaft/cup-rays/full equipped physical domain181, not its process result. Fresh current source signature/canary/guard capture; fresh source body action and native arm/axial-slide keying; all181 keyed complete actual geometry/equipment/pose/raw bases equal the measured domain exactly before collision/ray facts are reused.'
    native['changes_from_v20']='Skip only repeated pre-key BVH scans after exact complete-domain hash/source/model verification. Existing canonical signature digest resolves live tuple versus JSON list representation. No model/control/path/anatomy/precision/contact/resource threshold change.'
    native['independent_review']={'reviewer':'lord_remaining_review_r38/v11_polygon_review','verdict':'One tuple/list source-signature blocker fixed with existing canonical digest; no other concrete source/output/lifecycle blockers found.','scope':'Read-only source review; controlled regression receipt is separate, no new native run.'}
    native['actual_G45_status']='Owned PID39008 wall-refused after600.280s; complete181 pre-key observations durable, no keyed/RESULT/scene. Minimum available2.687GiB. Source unchanged. No overall native acceptance.'
    write(OWN/'OVERHEAD_V21_FREEZE.json',native)
    package=read(OWN/'OVERHEAD_V20_POPEN_FREEZE.json')
    package['status']='FROZEN AND UNLAUNCHED V21 key/save resume; exclusive root grant required'
    inputs=package['inputs']
    for old in ('dispatch_overhead_preview_v20_popen.py','build_overhead_preview_v20.py'):
        inputs.pop((OWN/old).as_posix())
    for p in (OWN/'dispatch_overhead_resume_v21_popen.py',OWN/'resume_overhead_preview_v21.py',OWN/'OVERHEAD_V21_FREEZE.json',
              OWN/'freeze_native_resume_v21.py',OWN/'test_resume_overhead_v21.py',WORK/'resume_regression_v21/RESULT.json'):
        inputs[p.as_posix()]=sha(p)
    package['native_output']='Verified complete original-source181 pre-key reference plus fresh actual181 keyed exact geometry/native identity and separately saved/hash UNACCEPTED actor. G45 resource failure retained; original quality/armor RED retained. No cloth/export/acceptance.'
    package['independent_review']=native['independent_review']
    package['controlled_tests']='Actual G45 shape-key tuple/list regression with real geometry/material mutation negatives; six controlled resume-output predicate negatives. No native/OS certification.'
    package['actual_reference']=native['actual_G45_status']
    package['forecast']='Existing native source preparation~240s plus fresh keying/all181 actual mesh-identity readback/save; avoids359s full BVH capture. Actual total still unknown, original600s cap mandatory.'
    package['exact_cli']='py -3 -B art/lord/varangian_base/remaining_actions_r39/mapping_review/dispatch_overhead_resume_v21_popen.py --resource-grant <NEW_EXCLUSIVE_ROOT_GRANT>'
    write(OWN/'OVERHEAD_V21_POPEN_FREEZE.json',package)
    for mapping in (native['sha256'],package['inputs']):
        for p,value in mapping.items():assert sha(p)==value,('Frozen input changed',p)
    print(json.dumps(dict(status='FROZEN UNLAUNCHED, all input hashes verified',builder_sha256=sha(OWN/'resume_overhead_preview_v21.py'),dispatcher_sha256=sha(OWN/'dispatch_overhead_resume_v21_popen.py'),native_freeze_sha256=sha(OWN/'OVERHEAD_V21_FREEZE.json'),package_sha256=sha(OWN/'OVERHEAD_V21_POPEN_FREEZE.json')),indent=2))

if __name__=='__main__':main()
