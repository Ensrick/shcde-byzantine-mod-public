"""Actual saved V2 points against held decorated-metal witness planes."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    out=ROOT/'fit_witness_v2';out.mkdir(parents=True,exist_ok=False)
    audit_path=ROOT/'fit_audit_v2/AUDIT.json';motion_path=ROOT/'fit_audit_v2/changed_motion.npz'
    wpath=ROOT/'remaining_overlay_v1/WITNESSES.json';plan_path=ROOT/'local_plan_v4/PLAN.json'
    audit=json.loads(audit_path.read_text());witness=json.loads(wpath.read_text());plan=json.loads(plan_path.read_text())
    assert audit['candidate_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
    assert audit['source_sha256']==plan['source_sha256']=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
    assert audit['protected_world_geometry_and_four_full_rig_poses_exact'] and sha(motion_path)==audit['changed_motion_sha256']
    data=np.load(motion_path,allow_pickle=False);records=[];excluded=[]
    for w in witness['witnesses']:
        name=w['cloth_object'];i=w['native_vertex_id'];fi=int((w['frame']-240)*2)
        if 'Elbow' in name and w['metal_object'].startswith('Lord_R30_Scale_lower_'):
            excluded.append({'object':name,'vertex':i,'frame':w['frame'],'target':w['metal_object'],
                             'reason':'Bent elbow backing opening outside decorated-upper-cover fit'});continue
        n=np.array(w['metal_normal']);Q=np.array(w['metal_world'])
        original=data['source__'+name][fi,i];actual=data['candidate__'+name][fi,i]
        old=float(n@(original-Q));new=float(n@(actual-Q))
        assert new<=-.0015+2e-6,(name,i,w['frame'],new)
        records.append({'frame':w['frame'],'object':name,'vertex':i,'target':w['metal_object'],
                        'target_native_triangle':w['metal_native_triangle_id'],'original_signed_outside_m':old,
                        'v2_signed_outside_m':new,'old_positive_outside':old>0})
    assert records
    report={'status':'PASS ALL DECLARED DECORATED-METAL WITNESS PLANES USING ACTUAL SAVED NATIVE V2 POINTS',
            'candidate_sha256':audit['candidate_sha256'],'source_sha256':audit['source_sha256'],
            'saved_audit_sha256':sha(audit_path),'actual_motion_sha256':sha(motion_path),
            'original_witness_sha256':sha(wpath),'plan_sha256':sha(plan_path),'recipe_sha256':sha(__file__),
            'witness_count':len(records),'original_positive_outside_count':sum(r['old_positive_outside'] for r in records),
            'minimum_achieved_inward_clearance_m':-max(r['v2_signed_outside_m'] for r in records),
            'records':records,'excluded_lower_opening_witnesses':excluded,
            'limits':'Actual saved points, six explicit phases, fixed original target planes because all target world surfaces are protected and unchanged. A plane can extend beyond its finite triangle; remaining face-interior/new-vertex exposure or other moments require actual visual/visibility review. Excluded lower-cover backing is intentional joint cloth scope, not a hidden successful check. No all-contact or solid penetration certificate; author approval pending.'}
    (out/'WITNESS_RESULT.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','witness_count','original_positive_outside_count','minimum_achieved_inward_clearance_m')},indent=2))

if __name__=='__main__':main()
