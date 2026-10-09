"""Curated private-artifact evidence, without personal filesystem paths."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def validate_audit(audit):
    assert audit['contacts']['shield_helmet']==audit['contacts']['shield_body']==0
    assert min(audit['contacts']['front_and_game_oblique_high_shield_gaps'])>.08
    assert audit['sword_lowest_z']>.06
    assert len(audit['actual_entire_sword_scale_ratios'])==4
    assert all(abs(v-1.10)<1e-5 for values in audit['actual_entire_sword_scale_ratios'].values() for v in values)
    assert set(audit['garment_surfaces'])=={'mantle','cloak'}
    assert all(row['vertices']>0 and row['triangles']>0 and row['shield_crossings']==0
               and not row['live_cloth'] for row in audit['garment_surfaces'].values())
    assert set(audit['forearm_torso_selectors'])=={'Left','Right'}
    assert all(row['vertices']>0 and row['triangles']>0 and row['torso_triangles']>0
               and row['forearm_torso_crossings']==0 for row in audit['forearm_torso_selectors'].values())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--audit',type=Path,required=True)
    parser.add_argument('--views',type=Path,required=True)
    parser.add_argument('--diagnostic',type=Path,required=True)
    parser.add_argument('--compose',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    fit=json.loads((args.candidate.parent/'fit.json').read_text())
    audit=json.loads((args.audit/'audit.json').read_text())
    views=json.loads((args.views/'render.json').read_text())
    diagnostic=json.loads((args.diagnostic/'render.json').read_text())
    published=json.loads((args.compose/'checks.json').read_text())
    validate_audit(audit)
    assert sha(args.candidate)==fit['candidate_sha256']==audit['candidate_sha256']==views['source_sha256']==diagnostic['source_sha256']
    result=dict(status='PROPOSED static rest pose; author review pending; X-ORDERS-03 OPEN',
        date='2026-10-09',private_trial=args.candidate.parent.name,file=args.candidate.name,
        candidate_sha256=sha(args.candidate),source_sha256=fit['source_sha256'],reference=fit['reference'],
        workbench=dict(doctor='PASS tool/source discovery only',unit_routes='No registered hospitaller route',
                       current_source='Resolved from exact R5 receipt and latest author correction'),
        whole_sword_factor_from_r5=1.10,whole_sword_factor_from_r4=1.375,
        copied_gear=len(fit['gear']),shield_pose=fit['shield_pose_search'],ground_fit=fit['ground_fit'],
        static_cloth=fit.get('static_cloth'),audit=audit,production_views=views,diagnostic_views=diagnostic,
        publication=published,visual_review='Self-inspected all equipped angles and unobstructed arm views; author pending',
        install_changed=False,game_launched=False,desktop_control=False,sprite_export=False,
        complete_animation=False,source_model_mesh_material_uv_edits=False,
        limits=['First heater and one static pose only.','Intentional wooden grip/glove compression is reported separately.',
                'Cloth solver is not a proof of absent garment intersections; final surface counts are retained.',
                'No animation transitions, full actions, other shield variants or live-game acceptance.',
                'Downloaded sword/heater redistribution rights remain unresolved.'])
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(candidate_sha256=result['candidate_sha256'],media=[m['name'] for m in published['published']])),flush=True)


if __name__=='__main__':
    main()
