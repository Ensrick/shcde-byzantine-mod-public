"""Native-pose mechanical, contact, ready-seam and export/source equality gates."""
import hashlib,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
REVIEW=Path('D:/CodexArtReviews/sentinel_chained_shots_r76')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    reports=[];ready=[]
    for height in ('level','up','down'):
        contacts=[];boots=[];samples=[]
        for kind in ('draw','release'):
            block=kind+'_'+height
            if height=='level':
                c=read(REVIEW/f'audit_{kind}'/(block+'_contact.json'));b=read(REVIEW/f'inspect_{kind}'/(block+'_inspection.json'));motion=read(REVIEW/'final/pattern_1'/(block+'_motion.json'))
            else:
                folder=ROOT/'source_audit'/block;c=read(folder/(block+'_contact.json'));b=read(folder/(block+'_inspection.json'));motion=read(folder/(block+'_motion.json'))
            contacts+=c['records'];boots+=b['records'];samples+=motion['samples']
            assert c['source_unchanged']
            exported=read(ROOT/'pattern_1'/(block+'_motion.json'))['samples']
            assert len(exported)==len(motion['samples'])
            for original,actual in zip(motion['samples'],exported):
                for bone in original['basis']:assert np.max(np.abs(np.array(original['basis'][bone])-actual['basis'][bone]))<2e-5,(block,bone,'export differs')
                for prop in ('bow','nock','arrow'):
                    if original['frame'][prop] is None:assert actual['frame'][prop] is None
                    else:assert np.max(np.abs(np.array(original['frame'][prop])-actual['frame'][prop]))<2e-5,(block,prop)
        assert len(contacts)==len(boots)==len(samples)==126
        drift=max(float(np.linalg.norm(np.array(r['feet'][s])-boots[0]['feet'][s])) for r in boots for s in 'lr');assert drift<2e-5
        assert all(min(r['sole_vertices'].values())>20 for r in boots),'Empty sole selection'
        minimum=min(r['sole_min_z_m'][s] for r in boots for s in 'lr');maximum=max(r['sole_min_z_m'][s] for r in boots for s in 'lr')
        assert minimum>=-.0001 and maximum<.001,(height,minimum,maximum)
        assert not any(r['arm_surface_pairs'] or r['contained_arm_points'] for r in contacts)
        string=max(abs(side['string_length_error_m']) for r in contacts for side in r['bow'].values());assert string<1e-6
        loaded=[r['arrow'] for r in boots if r['arrow'] and 7<=r['arrow']['source_phase']<=21];assert len(loaded)>20
        palm=max(a['palm_to_shaft_axis_m'] for a in loaded);passed=max(a['bow_pass_to_shaft_axis_m'] for a in loaded)
        assert palm<.001 and passed<.001 and max(a['basis_scale_error'] for a in loaded)<2e-5
        first,last=samples[0],samples[-1];ready.append(first)
        seam=max(float(np.max(np.abs(np.array(first['basis'][n])-last['basis'][n]))) for n in first['basis']);assert seam<2e-5
        prop_seam=max(float(np.max(np.abs(np.array(first['frame'][n])-last['frame'][n]))) for n in ('bow','nock'));assert prop_seam<2e-5
        assert first['frame']['arrow'] is None and last['frame']['arrow'] is None and all(r['frame']['arrow'] is None for r in samples[102:])
        fingers=[n for n in first['basis'] if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))];assert len(fingers)==40
        digit=max(float(np.max(np.abs(np.array(r['basis'][n])-first['basis'][n]))) for r in samples for n in fingers);assert digit<2e-5
        reports.append({'height':height,'native_poses':126,'feet_drift_m':drift,'actual_sole_min_z_m':minimum,'actual_sole_max_z_m':maximum,'arm_body_crossings':0,'loaded_arrow_samples':len(loaded),'palm_to_shaft_m':palm,'bow_pass_to_shaft_m':passed,'fixed_string_error_m':string,'ready_to_next_draw_bone_error':seam,'ready_to_next_draw_prop_error':prop_seam,'original_fingers':40,'original_digit_error':digit,'exported_source_pose_equality':True,'release_event_update':45})
    lower=('pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r')
    cross_height=max(float(np.max(np.abs(np.array(ready[0]['basis'][n])-row['basis'][n]))) for row in ready[1:] for n in lower)
    report={'all_sampled_gates_passed':True,'native_poses':378,'heights':reports,'cross_height_ready_lower_local_error':cross_height,'continuous_anatomy_checked':False,'live_Unity_execution':False,'self_audit':'Sol','author_acceptance':'pending'}
    (ROOT/'source_regression.json').write_text(json.dumps(report,indent=2)+'\n');(HERE/'source_regression.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
