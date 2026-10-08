"""Verify actual complete high/low review packages, receipts and preserved sources."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/border_rider/review/height_draw_r128'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
def main():
    approval=read(R/'art/border_rider/review/shoulder_draw_r127/approval.json')
    assert approval['verdict']=='3D-APPROVED medium thrust' and sha(R/approval['video'])==approval['video_sha256']
    summaries={};folders=[O]
    for name in ('high','low'):
        out=R/f'art/border_rider/review/height_{name}_r128';c=R/f'art/border_rider/review/cape_height_{name}_r128';folders.extend((out,c))
        build=read(O/f'{name}_timing_receipt.json');a=read(O/f'{name}_saved_motion_audit.json')
        eq=read(out/f'{name}_r128_receipt.json');contacts=read(out/f'{name}_r128_contacts.json')
        frames=read(out/'native_frames.json');media=read(out/'media_receipt.json');cloth=read(c/'rear_loop_receipt.json')
        assert sha(R/build['candidate'])==build['candidate_sha256']==a['candidate_sha256']
        assert sha(R/build['source'])==build['source_sha256']=='2ac53de0d2e249a7b2896b02d38a27f634e5452184d5a283c3ae81105b6eeb6d'
        assert a['fps']==20 and a['native_samples']==a['direction_samples']==121
        assert a['original_meshes_preserved']==50 and a['original_shader_networks_preserved']==65
        assert a['max_protected_bone_error']<4e-6 and a['max_fist_error_m']<1e-5
        assert a['max_shaft_angle_error_deg']<1. and a['max_joint_rotation_speed_deg_s']<700
        assert a['loop_closure_deg']<.05 and not a['native_guard_limits_changed']
        assert a['forward_stroke_m']>.5 and a['prepare_travel_m']>.2
        assert (a['signed_hand_height_change_m']>.06 if name=='high' else a['signed_hand_height_change_m']<-.06)
        assert (min(a['pitch_range_deg'])>12 if name=='high' else max(a['pitch_range_deg'])<-12)
        assert sha(R/eq['candidate'])==eq['candidate_sha256']==contacts['candidate_sha256']==frames['candidate_sha256']
        assert contacts['tested_frames']==91 and contacts['tested_visible_targets'] and contacts['tested_new_parts']
        assert not contacts['maximum_crossing_triangle_pairs']
        assert frames['samples']==90 and len(frames['frames'])==270 and frames['source_unchanged']
        for rel,digest in frames['frames'].items():assert sha(out/rel)==digest,rel
        assert sha(out/'native_frames.json')==media['native_frames_sha256']
        assert media['full_decode'] and media['decoded_video_frames']==270
        for rel,digest in media['media'].items():assert sha(out/rel)==digest,rel
        for mode in ('rear_shot','rear_loop'):
            audit=read(c/f'{mode}_saved_audit.json')
            assert audit['exact_saved_native_vertices'] and audit['source_uvs_and_material_datablocks_preserved']
            assert audit['enabled_collision_objects']==13 and len(audit['protected_display_meshes'])==21
            assert audit['wind']==audit['turbulence']==0
            assert sha(R/audit['candidate'])==audit['candidate_sha256']
        assert all(cloth['max_contacts'][k]==0 for k in ('arms','horse','spear','quiver','shield'))
        assert cloth['cloth_loop_seam_m']==cloth['pin_error_m']==0
        summaries[name]=dict(native=build['candidate'],native_sha256=build['candidate_sha256'],equipped=eq['candidate'],
            equipped_sha256=eq['candidate_sha256'],fps=20,seconds=3.,actual_stroke_m=a['forward_stroke_m'],
            pullback_m=a['prepare_travel_m'],pitch_deg=a['pitch_range_deg'],
            cape_residual_contacts=cloth['max_contacts'],maximum_display_fit_m=cloth['maximum_loop_fit_m'],
            visual_review=read(out/'visual_review.json'))
    archived=O/'archived_high_build_recipe.py'
    assert sha(archived)=='701cd3bfd2bd343dcd297adb3ca3282588ed20f774374ebd7fec19a03ac0ff47'
    live_builder=R/'art/border_rider/candidates/shared_mount/height_draw_r128.py'
    live_verifier=R/'art/border_rider/candidates/shared_mount/verify_height_draw_r128.py'
    assert read(O/'high_build_receipt.json')['recipe_sha256'] in (sha(archived),sha(live_builder))
    assert read(O/'high_saved_motion_audit.json')['verifier_sha256'] in (sha(O/'archived_pre_height_contract_verifier.py'),sha(live_verifier))
    assert sha(live_verifier)==read(O/'low_saved_motion_audit.json')['verifier_sha256']
    assert sha(R/'art/border_rider/candidates/shared_mount/height_draw_r128.py')==read(O/'low_build_receipt.json')['recipe_sha256']
    protected=read(R/'art/border_rider/CURRENT_ART.json')['current_melee_review_baseline']['actions']
    for row in protected:assert sha(R/row['candidate'])==row['candidate_sha256']
    receipts={p.relative_to(R).as_posix():sha(p) for folder in folders for p in folder.glob('*.json') if p.name!='review_manifest.json'}
    recipes={p.relative_to(R).as_posix():sha(p) for p in (R/'art/border_rider/candidates/shared_mount').glob('*r128.*') if p.suffix in ('.py','.ps1')}
    result=dict(state='PROPOSED high/low complete3D review; medium separately approved',author_review='pending',installed=False,sprite_exported=False,
        source_medium_approval=approval,actions=summaries,receipts=receipts,recipes=recipes,high_recipe_snapshot_sha256=sha(archived),
        height_contract=dict(shaft_pitch_minimum_deg=12,hand_rise_or_fall_minimum_m=.06,
            superseded_low_only_descent_m=.14,reason='Old low-only14cm fixture belonged to abandoned22degree target, not author requirement; revised classification disclosed in INCIDENT.md. Original anatomy/grip/speed/shaft-alignment limits unchanged.'),
        protected_r122_sources=protected,
        coverage='Per action:121 native half-frame arm/grip/shaft/contact samples,3965 protected body/hip/leg/left-arm pose comparisons, preserved50 meshes/65 shaders;91 equipped case poses; fresh native cape and enabled13 colliders;270 native frames across3 cameras and270 decoded video frames. Static whole-cycle/critical-frame self-review, not real-time playback or continuous collision, clinical anatomy, all variant/facing/transition export or live game QA.')
    (O/'review_manifest.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print('PASS R128 complete high/low reviews, original medium and stock review baselines preserved')
if __name__=='__main__':main()
