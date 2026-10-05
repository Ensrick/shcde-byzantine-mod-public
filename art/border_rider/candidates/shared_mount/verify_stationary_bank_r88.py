"""Independent frozen output and complete finite native-sample verification."""
import hashlib, json
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parents[2] / 'review/stationary_bank_r88'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    path = OUT / 'review_receipt.json'
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['checks_pass'] and not receipt['installed']
    assert receipt['standing_idle_index'] == 16
    diagnostic = json.loads((OUT / 'diagnosis/native_idle_probe.json').read_text(encoding='utf-8'))
    old_renderer_hash = next(h for p, h in diagnostic['source_sha256'].items()
                             if Path(p).name == 'render_stationary_bank_r88.py')
    assert sha(OUT / 'diagnosis/rejected_rest_renderer.py.txt') == old_renderer_hash
    assert len(receipt['checks']) == 968 and len(receipt['frames']) == 1008
    assert (receipt['native_fps'], receipt['native_output_count'], receipt['duration_seconds']) == (30, 120, 4)
    for p, digest in receipt['source_hashes'].items():
        assert sha(Path(p)) == digest, p
    for p, digest in receipt['frames'].items():
        assert sha(OUT / p) == digest, p
        with Image.open(OUT / p) as im:
            assert im.mode == 'RGBA' and im.size == (512, 512) and im.getchannel('A').getbbox() is not None
    for name, degrees, root in receipt['aims']:
        samples = [x for x in receipt['checks'] if x['aim'] == name]
        assert len(samples) == 121 and [x['index'] for x in samples] == list(range(1, 122))
        source_path = OUT.parent / root / 'review_receipt.json'
        source = json.loads(source_path.read_text(encoding='utf-8'))
        baseline = {x['index']: x for x in source['checks'] if x['horse_offset_s'] == 0}
        for x in samples:
            assert x['relative_aim_degrees'] == degrees and not x['failures']
            assert x['stationary_horse_error'] < 5e-6 and x['stationary_lower_error'] < 5e-6
            for key in ('original_fist_error_m', 'lower_body_error', 'upper_transport_error', 'limb_length_error_m'):
                assert x[key] < 5e-6
            assert x['seat']['evaluated_world_position_error_mm'] < .1
            assert x['seat']['evaluated_world_rotation_error_deg'] < .01
            assert abs(x['forearm']['forearm_axial_roll_deg']) <= 85
            assert abs(x['forearm']['physical_wrist']['twist_deg']) <= 70
            assert abs(x['forearm']['elbow_hinge_error_deg']) < .1
            assert abs(x['forearm']['forearm_off_axis_swing_deg']) < .1
            assert max(x['wrist_bend_deg'].values()) <= 35
            assert max(x['step_deg'].values(), default=0) <= 22
            assert abs(x['bow']['string_error_m']) < 3e-6 and x['bow']['centreline_length_error_m'] < 3e-6
            assert x['bow']['grip_vertex_error_m'] == 0
            for side in 'lr':
                e = x['elbow_contacts'][side]
                assert e['elbow_triangles'] > 20 and e['torso_triangles'] > 100 and e['torso_hull_planes'] > 20
                assert e['elbow_torso_pairs'] == 0 and e['elbow_capsule_clearance_m'] >= 0
            for key in ('bow', 'string', 'arrow', 'horse'):
                assert x['shield_contacts'][key] == 0
            old = baseline[x['index'] if x['index'] <= 120 else 1]
            assert x['moving_baseline_shield_torso_pairs'] == old['shield_contacts']['torso']
            assert x['shield_contacts']['torso'] <= old['shield_contacts']['torso']
            if .82 <= x['time_s'] <= 3.0:
                assert x['shield_contacts']['torso'] == 0
        seam = receipt['seams'][name]
        assert seam['loop_pose_error'] < 5e-6 and seam['loop_weapon_error'] < 5e-6
    media = json.loads((OUT / 'media_receipt.json').read_text(encoding='utf-8'))
    assert media['source_receipt_sha256'] == sha(path) and not media['bitmap_interpolation']
    assert media['composer_sha256'] == sha(Path(__file__).with_name('compose_stationary_bank_r88.py'))
    for p, digest in media['media_sha256'].items():
        assert sha(OUT / p) == digest
    visual_path = OUT / 'visual_review.json'
    if visual_path.exists():
        visual = json.loads(visual_path.read_text(encoding='utf-8'))
        assert len(visual['inspected_sha256']) == 17
        for p, digest in visual['inspected_sha256'].items():
            assert sha(OUT / p) == digest, f'Inspected visual changed: {p}'
    assert media['decode_verified'] and media['video_frames'] == 360 and media['gif_duration_ms'] == 4000
    metrics = dict(equipped_samples=968, primary_samples_per_aim=120, endpoint_samples=8,
        native_rgba_frames=1008, source_hashes_verified=True, media_hashes_verified=True,
        max_stationary_horse_error=max(x['stationary_horse_error'] for x in receipt['checks']),
        max_stationary_lower_error=max(x['stationary_lower_error'] for x in receipt['checks']),
        max_fist_error_m=max(x['original_fist_error_m'] for x in receipt['checks']),
        max_upper_transport_error=max(x['upper_transport_error'] for x in receipt['checks']),
        max_native_step_deg=max(max(x['step_deg'].values(), default=0) for x in receipt['checks']),
        max_seat_position_error_mm=max(x['seat']['evaluated_world_position_error_mm'] for x in receipt['checks']),
        max_loop_pose_error=max(x['loop_pose_error'] for x in receipt['seams'].values()),
        max_loop_weapon_error=max(x['loop_weapon_error'] for x in receipt['seams'].values()),
        max_shield_contacts={k:max(x['shield_contacts'][k] for x in receipt['checks'])
                            for k in receipt['checks'][0]['shield_contacts']},
        shield_torso_baseline_regression_pass=True, author_review='pending', installed=False)
    (OUT / 'verification_metrics.json').write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

if __name__ == '__main__':
    main()
