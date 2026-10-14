"""Reuse reviewed R3 ownership/resource policy; change pending output transaction only."""
from pathlib import Path
import ast,hashlib
OWN=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    original=OWN/'dispatch_overhead_resume_v21_popen_r3.py'
    assert sha(original)=='fc28a9168a83ceac6a9864d7fa6db663adbd63bed04e1a10f9070b39b3654bb9'
    text=original.read_text()
    text=text.replace('OVERHEAD_V21_POPEN_R3_FREEZE.json','OVERHEAD_V22_POPEN_FREEZE.json')
    text=text.replace('OVERHEAD_V21_FREEZE.json','OVERHEAD_V22_FREEZE.json')
    text=text.replace('resume_overhead_preview_v21.py','stage_overhead_pending_v22.py')
    text=text.replace('native_overhead_preview_v21_resume_r3','native_overhead_pending_v22_r1')
    text=text.replace("from owned_process import Windows,monitor_owned","from owned_process import Windows,monitor_owned\nsys.path.insert(0,str(OWN))\nfrom pending_contract_v22 import validate_pending")
    start=text.index("    result=read(out/'RESULT.json');keyed=read(out/'KEYED_ACTUAL_READBACK.json')")
    end=text.index('\ndef main():',start)
    replacement='''    stage=validate_pending(out,SOURCE_SHA,prekey['plan_sha256'],sha(OWN/'stage_overhead_pending_v22.py'),sha(OWN/'OVERHEAD_V22_FREEZE.json'))
    completed=read(out/'INPROCESS_COMPLETE.json');keyed=read(out/'KEYED_ACTUAL_READBACK.json')
    require(exit_code==0 and completed['status'].startswith('PENDING-AUDIT only;') and
        completed['prekey_samples']==completed['keyed_samples']==181 and completed['review_eligible'] is False and
        completed['saved_reopen_complete181'] is False,'Incomplete or mislabelled inprocess pending-stage result')
    require(completed['source_sha256']==SOURCE_SHA and completed['plan_sha256']==prekey['plan_sha256'] and
        Path(completed['pending']).resolve()==(out/'PENDING.json').resolve() and
        sha(completed['pending'])==completed['pending_sha256'],'Wrong inprocess pending/source/plan binding')
    require(Path(completed['keyed_readback']).resolve()==(out/'KEYED_ACTUAL_READBACK.json').resolve() and
        sha(completed['keyed_readback'])==completed['keyed_readback_sha256'],'Changed inprocess keyed proof')
    require(keyed['source_sha256']==SOURCE_SHA and keyed['status'].startswith('PENDING-AUDIT;') and
        len(keyed['rows'])==len(keyed['matrices'])==181,'Incomplete or mislabelled keyed proof')
    require(all(r['frame']==240+i and r['source_phase']==i*.5 and r.get('keyed_actual_geometry_identity')
        for i,r in enumerate(keyed['rows'])),'Missing keyed actual geometry phase')
    require(all(r['frame']==240+i and r['source_phase']==i*.5 for i,r in enumerate(keyed['matrices'])),
        'Missing keyed actual matrix phase')
    def critical(v):
        return v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (
            v['kind']=='unclassified_arm_body_contact' and v['object'].startswith('Lord_R30_Original_Closed_Hands/'))
    require(not any(critical(v) for v in prekey['violations']+keyed['quality_RED']),'Hard physical safety violation')
    return 'PRIVATE PENDING-AUDIT STAGE; COMPLETE181 INPROCESS CHECKS ONLY; INDEPENDENT SAVED181 AUDIT REQUIRED; NO REVIEW/MOVIE'
'''
    text=text[:start]+replacement+text[end:]
    text=text.replace("record['complete181_observed']=True","record['complete181_inprocess_observed']=True;record['review_eligible']=False;record['movie_ready']=False")
    text=text.replace('complete181_observed=False','complete181_inprocess_observed=False,review_eligible=False,movie_ready=False')
    anchor="        failure_path=job/'output/FAILURE.json'"
    extra='''        # A resource refusal may preserve a private stage; never a run/audit pass.
        if (job/'output/PENDING.json').exists():
            try:
                validate_package()
                record['durable_private_pending_stage']=validate_pending(job/'output',SOURCE_SHA,
                    '46f0db2bf9905daccf79d36d15ce0c654faa805c9ddfeaa3edaad40a41cf5c02',
                    sha(OWN/'stage_overhead_pending_v22.py'),sha(OWN/'OVERHEAD_V22_FREEZE.json'))
            except BaseException as stage_error:record['private_pending_stage_invalid']=repr(stage_error)
'''
    assert text.count(anchor)==1;text=text.replace(anchor,extra+anchor)
    target=OWN/'dispatch_overhead_pending_v22_popen.py';assert not target.exists()
    ast.parse(text);target.write_text(text,encoding='utf-8');print(target.name,sha(target))
if __name__=='__main__':main()
