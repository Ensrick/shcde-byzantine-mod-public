"""Bind scoped review receipts without committing private model paths or binaries."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--probe',type=Path,required=True)
    p.add_argument('--shields',type=Path,required=True)
    args = p.parse_args()
    fit = json.loads((args.root/'fit.json').read_text())
    candidate = args.root/'foot_grip_r3.blend'
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == fit['candidate_sha256']
    result = dict(status='PROPOSED hand/guard correction; source author verdict and complete action remain OPEN',
                  private_trial='hospitaller-foot-grip-r3/b',failed_source_commit='d40c34c8eb',
                  fit=fit,audit=json.loads((args.root/'audit.json').read_text()),
                  probe=json.loads((args.probe/'probe.json').read_text()),
                  media=json.loads((args.root/'media.json').read_text()),
                  self_review=['Four full-body native-team views and four close-up production views opened.',
                               'All three before and three after unobstructed diagnostic views opened.',
                               'Both final Downloads composite pages opened; exact phase270 only.'],
                  author_review='PENDING',install_state='NOT EXPORTED OR INSTALLED')
    semantic_path = args.root/'semantic_preservation.json'
    if semantic_path.exists():
        semantic = json.loads(semantic_path.read_text())
        allowed = {'/'+kind+'/'+g['object'] for kind in ('meshes','object_hierarchy') for g in fit['gear']}
        paths = [d['path'] for d in semantic['differences']]
        assert not semantic['summary']['differences_truncated']
        assert set(paths) == allowed, paths
        result['semantic_preservation'] = dict(tool_all_passed=semantic['all_passed'],
            summary=semantic['summary'],category_hashes=semantic['category_hashes'],
            exact_differences=paths,allowed_new_equipment_objects=5,
            original_asset_field_differences=0,input_files_unchanged=semantic['input_files_unchanged'],
            excluded_checks=semantic['exclusions'],limitations=semantic['limitations'],
            note='Generic comparator rejects the ten intended additions; no existing asset field differs.')
    result['recipe_sha256'] = {f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                               for f in sorted(HERE.glob('*.py'))}
    (HERE/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    shield_root = args.shields.parent
    inventory = json.loads((shield_root/'inventory.json').read_text())
    shields = dict(status='LOCAL SOURCE REVIEW ONLY; author shield choice pending',
                   private_review='hospitaller-shield-options-r1/review_d',
                   inventory=inventory,published=json.loads((args.shields/'published.json').read_text()),
                   provenance=dict(H=dict(creator=None,license='UNVERIFIED; no public promotion'),
                       K=dict(creator='mypPi',license='CC BY 4.0',
                              source='https://sketchfab.com/3d-models/kite-shield-bbf1b93fed3549c99ec673cf07578f77'),
                       T=dict(creator='sheffrator',license='CC BY 4.0',
                              source='https://sketchfab.com/3d-models/medieval-mace-shield-and-helmet-c7edeed324fa46c6b9997bbec36e2b03')),
                   primary_api_checked='2026-10-08; exact archive UID association, public Sketchfab model API',
                   inspected='All twelve original-source geometry views and final comparison page opened; source front/back features verified.',
                   recommendation='B has substantial pad/crossed enarmes; inference for fitting, not tested body/strap clearance.',
                   author_choice='PENDING',no_model_or_texture_binaries_committed=True)
    (HERE.parent/'shield_options_r1/manifest.json').write_text(json.dumps(shields,indent=2)+'\n')
    print('Sanitized sword/guard and shield review receipts recorded.')


if __name__ == '__main__':
    main()
