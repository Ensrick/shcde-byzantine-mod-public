"""Verify actual R127 review deliverables, source receipts and preserved baselines."""
import hashlib,json
from pathlib import Path

R=Path(__file__).resolve().parents[4]
O=R/'art/border_rider/review/shoulder_draw_r127'
C=R/'art/border_rider/review/cape_shoulder_draw_r127'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())

def main():
    b=read(O/'build_receipt.json');a=read(O/'saved_motion_audit.json')
    equip=read(O/'shoulder_draw_r127_receipt.json');contact=read(O/'shoulder_draw_r127_contacts.json')
    frames=read(O/'native_frames.json');media=read(O/'media_receipt.json')
    cloth=read(C/'rear_loop_receipt.json')
    assert sha(R/b['candidate'])==b['candidate_sha256']==a['candidate_sha256']
    assert sha(R/equip['candidate'])==equip['candidate_sha256']==contact['candidate_sha256']==frames['candidate_sha256']
    assert a['sampled_native_contact_poses']==121 and a['sampled_shaft_poses']==121
    assert a['original_meshes_preserved']==50 and a['original_shader_networks_preserved']==65
    assert a['added_rear_draw_m']>.075 and a['stroke_m']>.78
    assert a['hip_rock_max_deg']<6.01 and a['attached_leg_max_shift_m']<.025
    assert a['max_fist_error_m']<1e-5 and a['max_shaft_angle_deg']<.4
    assert not a['requested30cm_goal_reached'] and not a['installed']
    assert contact['tested_frames']==76 and contact['tested_new_parts'] and contact['tested_visible_targets']
    assert not contact['maximum_crossing_triangle_pairs']
    assert frames['samples']==75 and len(frames['frames'])==225 and frames['source_unchanged']
    for rel,digest in frames['frames'].items():assert sha(O/rel)==digest,rel
    assert sha(O/'native_frames.json')==media['native_frames_sha256']
    for rel,digest in media['media'].items():assert sha(O/rel)==digest,rel
    for rel,digest in b['recipe_sha256'].items():assert sha(R/rel)==digest,rel
    baselines=read(R/'art/border_rider/CURRENT_ART.json')['current_melee_review_baseline']['actions']
    for row in baselines:assert sha(R/row['candidate'])==row['candidate_sha256'],row['action']
    for name in ('rear_shot','rear_loop'):
        audit=read(C/f'{name}_saved_audit.json')
        assert audit['exact_saved_native_vertices'] and audit['source_uvs_and_material_datablocks_preserved']
        assert len(audit['protected_display_meshes'])==21 and audit['enabled_collision_objects']==13
        assert audit['wind']==audit['turbulence']==0
        assert sha(R/audit['candidate'])==audit['candidate_sha256']
    assert all(cloth['max_contacts'][k]==0 for k in ('arms','horse','spear','quiver','shield'))
    assert cloth['cloth_loop_seam_m']==0 and cloth['pin_error_m']==0
    visual=read(O/'visual_review.json')
    receipts={p.relative_to(R).as_posix():sha(p) for p in [*O.glob('*.json'),*C.glob('*.json')] if p.name!='review_manifest.json'}
    recipes={p.relative_to(R).as_posix():sha(p) for p in (R/'art/border_rider/candidates/shared_mount').glob('*r127.*') if p.suffix in ('.py','.ps1')}
    result=dict(state='PROPOSED complete medium review; original depth goal remains open',
        author_review='pending',installed=False,sprite_exported=False,receipts=receipts,recipes=recipes,
        native_scene=b['candidate'],native_sha256=b['candidate_sha256'],equipped_scene=equip['candidate'],
        equipped_sha256=equip['candidate_sha256'],unchanged_r122_baselines=baselines,
        actual_motion=dict(added_rear_draw_m=a['added_rear_draw_m'],stroke_m=a['stroke_m'],seconds=2.5,
            original30cm_marker_reached=False),
        cape=dict(raw_native_frames=541,display_keys=76,loop_cycle=cloth['loop_cycle'],
            maximum_display_fit_m=cloth['maximum_loop_fit_m'],contacts=cloth['max_contacts'],
            method=cloth['loop_method'],armor_clearance_open=True),
        visual_review=visual,
        coverage='121 native half-frame arm/grip/shaft samples, saved original meshes/shaders and connected seat/legs;76 equipped case surface poses; fresh raw/fitted cloth with13 colliders;225 complete native render frames,225 video frames per output fully decoded. Not continuous collision, clinical anatomy, all attack heights/variants/transitions, sprite routing or live game QA.')
    (O/'review_manifest.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
    print('PASS R127 complete native review, protected sources, recipes/media/receipts; author approval pending')

if __name__=='__main__':main()
