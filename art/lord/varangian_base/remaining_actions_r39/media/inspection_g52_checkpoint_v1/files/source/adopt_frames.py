"""Explicit zero-copy native-order adoption of an identical completed source bank."""
import argparse
from common import sha, read, write_new, require, verify_bank, unique_phases, validate_png, SIZE
import pixel_guard


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--from-bank', required=True)
    p.add_argument('--bank', required=True)
    a = p.parse_args()
    source_bank, original, original_freeze = verify_bank(a.from_bank)
    bank, spec, freeze = verify_bank(a.bank)
    require(spec['purpose'] == 'native_step_order', 'Only an explicit native order may adopt fixed phase pixels')
    require(source_bank != bank and not (bank / 'INTENT.json').exists() and not (bank / 'RENDER.json').exists(), 'Fresh target bank required')
    for key in ('scene', 'source_scene_fps', 'dimensions', 'samples', 'views', 'target', 'ortho_scale',
                'actor_authorities', 'cape_authorities', 'cape_status', 'cape_object', 'check_authorities'):
        require(spec.get(key) == original.get(key), 'Adoption original appearance/actor/cape mismatch: ' + key)
    require(freeze['recipes'] == original_freeze['recipes'] and freeze['binaries'] == original_freeze['binaries'], 'Frozen render recipes/binaries differ')
    captured = read(source_bank / 'RENDER.json')
    require(captured['spec_sha256'] == sha(source_bank / 'SPEC.json') and
            captured['intent_sha256'] == sha(source_bank / 'INTENT.json'), 'Completed source manifest binding drift')
    require(set(captured['views']) == set(spec['views']) and
            captured['unique_phases'] == unique_phases(original), 'Original complete source capture is incomplete')
    phases = unique_phases(spec)
    require(set(phases) <= set(captured['unique_phases']), 'Native phase absent in original source bank')
    source_intent = read(source_bank / 'INTENT.json')
    write_new(bank / 'INTENT.json', {'spec_sha256': sha(bank / 'SPEC.json'), 'freeze_sha256': sha(bank / 'FREEZE.json'),
                                    'adopted_source_bank': str(source_bank), 'source_render_sha256': sha(source_bank / 'RENDER.json'),
                                    'source_intent_sha256': sha(source_bank / 'INTENT.json'),
                                    'original_pbr_framing_authority': source_intent,
                                    'native_saves': 0, 'native_solves': 0,
                                    'scope': 'Unchanged original PNGs, exact source phase/camera/appearance; not a fresh solve through native orders'})
    views = {}
    for view in spec['views']:
        folder = bank / view; folder.mkdir(); (folder / 'receipts').mkdir()
        rows = {}
        for index, phase in enumerate(phases):
            prior = captured['views'][view][str(phase)]
            prior_index = captured['unique_phases'].index(phase)
            prior_receipt = source_bank / view / 'receipts' / f'{prior_index:04d}.json'
            require(sha(prior['path']) == prior['sha256'] and sha(prior_receipt) == prior['receipt_sha256'], 'Original PNG/receipt changed')
            original_row = read(prior_receipt)
            require(original_row['contract']['scene_frame'] == phase and original_row['contract']['view'] == view,
                    'Original actual phase/view contract differs')
            require(original_row['contract']['intent_sha256'] == sha(source_bank / 'INTENT.json') and original_row['pixel_guard']['passed'], 'Original intent/pixel guard differs')
            checked = validate_png(prior['path'], spec, view, phase)
            pixels = pixel_guard.pillow_png(prior['path'], SIZE)
            path = folder / 'receipts' / f'{index:04d}.json'
            row = {'sha256': prior['sha256'], 'contract': {'view': view, 'scene_frame': phase,
                   'intent_sha256': sha(bank / 'INTENT.json'), 'dimensions': list(SIZE), 'samples': spec['samples']},
                   'png': checked, 'pixel_guard': pixels, 'adopted_original_receipt': str(prior_receipt),
                   'adopted_original_receipt_sha256': sha(prior_receipt), 'adopted_original_png': prior['path'],
                   'source_render_sha256': sha(source_bank / 'RENDER.json'), 'native_saves': 0, 'native_solves': 0}
            write_new(path, row)
            rows[str(phase)] = {'path': prior['path'], 'sha256': prior['sha256'], 'receipt_sha256': sha(path)}
        views[view] = rows
    verify_bank(a.from_bank); verify_bank(a.bank)
    write_new(bank / 'RENDER.json', {'status': 'COMPLETE EXACT NATIVE PNG ADOPTION; NOT A NEW RENDER/SOLVE',
                                    'spec_sha256': sha(bank / 'SPEC.json'), 'intent_sha256': sha(bank / 'INTENT.json'),
                                    'source_sha256': spec['scene']['sha256'], 'views': views, 'unique_phases': phases,
                                    'expected_unique_phases_per_view': len(phases), 'expected_output_frames_per_view': len(spec['frames']),
                                    'fps': spec['fps'], 'duration_seconds': spec['duration_seconds'], 'native_saves': 0, 'native_solves': 0,
                                    'limits': spec['limitations']})
    print('R39 exact phase bank adoption complete', bank, 'distinct phases', len(phases))


if __name__ == '__main__':
    main()
