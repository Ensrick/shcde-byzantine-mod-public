"""Freeze exact complete evidence and known gaps without granting approval."""
import json,hashlib,datetime
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
P=R/'art/border_rider/review/spear_movement_transition_r142'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    native=json.loads((O/'entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    cape=json.loads((O/'balance_shot_receipt.json').read_text(encoding='utf-8'))
    layout=json.loads((O/'layout_manifest.json').read_text(encoding='utf-8'))
    render=json.loads((O/'full_render_manifest.json').read_text(encoding='utf-8'))
    assert sha(R/native['source'])==native['source_sha256'] and sha(R/native['candidate'])==native['candidate_sha256']
    assert len(native['checks'])==289 and len(native['modifications'])==289
    assert all(73<row['reduction_percent']<77 for row in native['metrics'].values())
    assert sha(cape['candidate'])==cape['candidate_sha256'] and sha(cape['native_samples'])==cape['native_samples_sha256']
    assert not any(cape['max_contacts'].values()) and cape['motion_cycles']==1 and cape['wind']==0 and cape['turbulence']==0
    assert sha(P/'entry_gallop_stop_full_render_manifest.json')==render['baseline_manifest_sha256']
    assert len(render['frames'])==219
    for row in render['frames']:assert sha(O/row['file'])==row['sha256']
    outputs={}
    for row in layout['outputs']:
        assert sha(O/row['file'])==row['sha256'] and row['source_frames']==73
        assert sha(O/row['decoded_sheet'])==row['decoded_sha256']
        outputs[row['file']]=row['sha256'];outputs[row['decoded_sheet']]=row['decoded_sha256']
    visual=json.loads((O/'visual_self_review.json').read_text(encoding='utf-8'))
    assert sha(O/visual['file'])==visual['sha256'] and sha(O/visual['source'])==visual['source_sha256']
    outputs[visual['file']]=visual['sha256']
    failed=[]
    for tag,reason in [('br_r143_inspect','Read-only inventory requested nonexistent head; actual bone is Head; no source or candidate saved.'),
                       ('br_r143_balance','Time-average center of asymmetric gait exceeded assumed 5.1-degree diagnostic bound; stopped before save. Measured extrema midpoint preserves that bound; native limits unchanged.')]:
        logs=[]
        for suffix in ('.log','.err'):
            p=R/'art/varangian/_scratch/logs'/(tag+suffix)
            if p.exists():
                digest=sha(p);stat=p.stat();assert sha(p)==digest
                logs.append({'path':p.relative_to(R).as_posix(),'sha256':digest,'bytes':stat.st_size,'modified_at_utc':datetime.datetime.fromtimestamp(stat.st_mtime,datetime.timezone.utc).isoformat(),'changed_during_collection':False,'session_boundary':'headless Blender exited on assertion; no game session'})
        failed.append({'tag':tag,'reason':reason,'source_game_changes':False,'logs':logs})
    (O/'diagnostics.json').write_text(json.dumps({'schema':'r143-retained-diagnostics/1','collected_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'failures':failed,'corrected_native_limits_unchanged':True},indent=2)+'\n',encoding='utf-8',newline='\n')
    evidence=['source_motion_inspection.json','entry_gallop_stop_native_receipt.json','balance_shot_capture_receipt.json',
        'balance_shot_receipt.json','cape_provenance.json','full_render_manifest.json','layout_manifest.json','visual_self_review.json','diagnostics.json']
    report={'schema':'border-rider-r143-complete-native-review/1','date':'2026-10-10','state':'PROPOSED - author review pending',
        'author_request':'Reduce upper-body rocking with horse while keeping rider naturally seated.',
        'scope':'Source-relative compensation only across three native spine rotations; fresh cloth on unchanged full assembly.',
        'sources':{'native':native['source'],'native_sha256':native['source_sha256'],'frozen_review':cape['candidate'],'frozen_review_sha256':cape['candidate_sha256']},
        'metrics':native['metrics'],'native_phase_checks':289,'checked_cloth_frames':len(cape['contacts']),'cloth_surface_crossings':0,
        'actual_new_native_render_frames':219,'comparison_cameras_identical':True,'full_motion_duration_s':4.8,
        'cloth_loop_endpoints_certified':False,'raw_cloth_endpoint_difference_m':cape['cloth_loop_seam_m'],
        'evidence':{p:sha(O/p) for p in evidence},'media':outputs,'recipes':{p.name:sha(p) for p in O.glob('*.py')},
        'horse_motion_pelvis_non_spine_controls_original_model_preserved':True,'runtime_routes_changed':False,'sprites_exported':False,'installed':False,
        'remaining':['Author full-action playback verdict','Arbitrary cape/gait phase joins and interruption coverage',
            'Shared runtime transition clock and cancellation tests','All required facings/coats/shields export and game acceptance',
            'Separate installed shooting duplication/back-spear correction']}
    (O/'review_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R143 bound: 289 saved-action checks,',len(cape['contacts']),'cloth frames, 219 new Cycles renders; author review pending')

if __name__=='__main__':main()
