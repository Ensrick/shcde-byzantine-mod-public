"""Immutable hardlink bank: 239 original images, one actual native rerender, five stills."""
from pathlib import Path
import argparse
import json
import os
import sys
from datetime import datetime, timezone
import numpy as np
from PIL import Image

OWN = Path(__file__).resolve().parent
FROZEN = OWN.parent / 'media_gpu_v2'
sys.path.insert(0, str(FROZEN))
import media_common as mc

ORIGINAL = mc.ROOT / 'media_gpu_v2'
REPAIR = mc.ROOT / 'repair_frame354_v2'
BANK = mc.ROOT / 'media_repaired_v1'
REJECTED = '6ebb15a8261cfa2cab0ed6141401d47689772c9a21278d65add2fa6ae13c2a2e'
REPLACEMENT = '115d68c4f582ae80fd4dec0d577b708c71bf4c4b985ace2fcf8f75f41b38fc9c'


def pixels(path):
    with Image.open(path) as image:
        array = np.asarray(image.convert('RGB'))
    return {'mean_rgb': float(array.mean()), 'minimum_rgb': int(array.min()), 'maximum_rgb': int(array.max())}


def immutable_json(path, value):
    if path.exists():
        mc.require(mc.read_json(path) == value, 'Existing immutable JSON differs: ' + str(path))
    else:
        mc.write_new_json(path, value)


def link(source, destination, digest):
    mc.require(not source.is_symlink() and mc.sha(source) == digest, 'Source changed: ' + str(source))
    if destination.exists():
        mc.require(os.path.samefile(source, destination), 'Existing destination is not the declared hardlink')
    else:
        os.link(source, destination)
    mc.require(mc.sha(destination) == digest and mc.sha(source) == digest, 'Hardlinked bytes differ')


def verify_bank():
    merge = mc.read_json(BANK / 'MERGE.json')
    mc.require(merge['merge_intent_sha256'] == mc.sha(BANK / 'MERGE_INTENT.json'), 'Merge intent changed')
    intent = mc.read_json(BANK / 'MERGE_INTENT.json')
    mc.require(intent['recipes'] == mc.recipe_hashes(), 'Frozen recipes changed')
    for name, digest in intent['overlay_recipes'].items():
        mc.require(mc.sha(OWN / name) == digest, 'Merge/adapter recipe changed')
    for path, digest in intent['authority_files'].items():
        mc.require(mc.sha(path) == digest, 'Original/repair authority changed: ' + path)
    for row in merge['hardlinks']:
        source, destination = Path(row['source']), Path(row['destination'])
        mc.require(os.path.samefile(source, destination), 'Hardlink relationship changed')
        mc.require(mc.sha(source) == mc.sha(destination) == row['sha256'], 'Reused bytes changed')
    for view, digest in merge['merged_render_manifests'].items():
        mc.require(mc.sha(BANK / ('review__' + view) / 'render.json') == digest, 'Merged manifest changed')
    mc.require(mc.sha(ORIGINAL / 'review__rear/rear_walk/057.png') == REJECTED, 'Failed original changed')
    mc.require(mc.sha(REPAIR / '057.png') == REPLACEMENT, 'Native replacement changed')
    return merge


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    mc.check_executables()
    mc.check_package_runtime()
    mc.check_dependencies()
    repair = mc.read_json(REPAIR / 'receipt.json')
    inputs = mc.candidate_inputs(Path(repair['source']))
    for key, value in inputs.items():
        mc.require(repair[key] == value, 'Repair native authority differs: ' + key)
    mc.require(repair['original_recipes'] == mc.recipe_hashes(), 'Repair inherited recipes differ')
    mc.require(repair['native_saves'] == repair['raster_edits'] == 0, 'Repair is not a native rerender')
    mc.require(repair['frame'] == 354 and repair['video_index'] == 57, 'Wrong replacement phase')
    mc.require(repair['rejected_image_sha256'] == REJECTED and repair['image']['sha256'] == REPLACEMENT, 'Wrong repaired/rejected images')
    mc.require(mc.sha(OWN.parent / 'repair_frame354_v2.py') == repair['renderer_sha256'], 'Repair recipe changed')
    mc.require(mc.validate_png(REPAIR / '057.png', inputs['source'], 'rear', 354, mc.SIZE, 8) == repair['image'], 'Replacement PNG differs')
    rejected_pixels = pixels(ORIGINAL / 'review__rear/rear_walk/057.png')
    mc.require(rejected_pixels['mean_rgb'] < 1 and rejected_pixels['maximum_rgb'] <= 1, 'Failed baseline is no longer reproduced')
    rows, manifests, metrics, authority = [], {}, {}, {}
    for view in mc.VIEWS:
        folder = ORIGINAL / ('review__' + view)
        original_manifest = folder / 'render.json'
        record = mc.read_json(original_manifest)
        mc.validate_manifest(record, view)
        manifests[view] = record
        authority[str(original_manifest)] = mc.sha(original_manifest)
        authority[str(folder / 'intent.json')] = mc.sha(folder / 'intent.json')
        expected = set(mc.frame_names())
        mc.require({p.name for p in (folder / (view + '_walk')).iterdir()} == expected, 'Unexpected original frames')
        metrics[view] = []
        for index, name in enumerate(mc.frame_names()):
            source = folder / (view + '_walk') / name
            digest = record['frames'][name]
            mc.require(mc.sha(source) == digest, 'Original image changed')
            mc.validate_png(source, inputs['source'], view, mc.FRAMES[index], mc.SIZE, record['cycles_samples'])
            receipt_path = folder / 'image_receipts' / f'frame_{index:03d}.json'
            receipt_hash = record['image_receipts'][f'frame_{index:03d}']
            mc.require(mc.sha(receipt_path) == receipt_hash and mc.read_json(receipt_path)['sha256'] == digest, 'Original frame receipt changed')
            authority[str(receipt_path)] = receipt_hash
            is_repair = view == 'rear' and index == 57
            actual = REPAIR / '057.png' if is_repair else source
            actual_digest = REPLACEMENT if is_repair else digest
            stat = pixels(actual)
            mc.require(stat['mean_rgb'] > 10 and stat['maximum_rgb'] > 128, 'Black/invalid merged frame: ' + str(actual))
            metrics[view].append(dict(stat, video_index=index, native_frame=mc.FRAMES[index], sha256=actual_digest))
            rows.append({'kind': 'repair_frame' if is_repair else 'reused_frame', 'source': str(actual), 'relative': f'review__{view}/{view}_walk/{name}', 'sha256': actual_digest})
            if not is_repair:
                rows.append({'kind': 'reused_frame_receipt', 'source': str(receipt_path), 'relative': f'review__{view}/image_receipts/{receipt_path.name}', 'sha256': receipt_hash})
        for name, digest in record['images'].items():
            source = folder / name
            mc.require(mc.sha(source) == digest, 'Original still changed')
            mc.validate_png(source, inputs['source'], view, 240, mc.STILL_SIZE, record['still_cycles_samples'])
            rows.append({'kind': 'reused_still', 'source': str(source), 'relative': f'review__{view}/{name}', 'sha256': digest})
        for identifier, digest in record['image_receipts'].items():
            if identifier.startswith('still_'):
                path = folder / 'image_receipts' / (identifier + '.json')
                mc.require(mc.sha(path) == digest, 'Original still receipt changed')
                rows.append({'kind': 'reused_still_receipt', 'source': str(path), 'relative': f'review__{view}/image_receipts/{path.name}', 'sha256': digest})
    original_rear = ORIGINAL / 'review__rear'
    mc.require(mc.sha(original_rear / 'render.json') == repair['original_manifest_sha256'], 'Repair names another original manifest')
    mc.require(mc.sha(original_rear / 'intent.json') == repair['inherited_render_intent_sha256'], 'Repair names another render intent')
    authority[str(REPAIR / 'receipt.json')] = mc.sha(REPAIR / 'receipt.json')
    authority[str(OWN.parent / 'repair_frame354_v2.py')] = repair['renderer_sha256']
    authority[str(ORIGINAL / 'review__rear/rear_walk/057.png')] = REJECTED
    intent = {'schema': 'R36 immutable native-frame repair merge v1', 'bank': str(BANK), 'original_bank': str(ORIGINAL), 'native_inputs': inputs,
              'recipes': mc.recipe_hashes(), 'overlay_recipes': {name: mc.sha(OWN / name) for name in ('merge_bank.py', 'package_adapter.py')},
              'authority_files': authority, 'hardlink_plan': rows, 'pixel_metrics': metrics, 'regression': {'failed_original': rejected_pixels, 'merged_frames_checked': 240, 'nonblack_merged_frames': 240},
              'repair': {'view': 'rear', 'video_index': 57, 'native_frame': 354, 'original_rejected_sha256': REJECTED, 'replacement_sha256': REPLACEMENT, 'repair_receipt': str(REPAIR / 'receipt.json'), 'repair_receipt_sha256': mc.sha(REPAIR / 'receipt.json'), 'repair_renderer_sha256': repair['renderer_sha256'], 'native_rerender': True, 'raster_edits': 0},
              'counts': {'reused_original_frames': 239, 'actual_native_repair_frames': 1, 'unchanged_original_stills': 5},
              'limits': 'Historical WIP preview only. Cloth contact remains RED/unaccepted; actual native seam remains OPEN at 34.1369906 mm. This merge was not generated by a new full render; no original artifacts or recipes are overwritten.'}
    if BANK.exists():
        mc.require(args.resume and not BANK.is_symlink(), 'Existing merge requires --resume')
    else:
        BANK.mkdir()
    immutable_json(BANK / 'MERGE_INTENT.json', intent)
    hardlinks = []
    for row in rows:
        destination = BANK / row['relative']
        destination.parent.mkdir(parents=True, exist_ok=True)
        link(Path(row['source']), destination, row['sha256'])
        hardlinks.append(dict(row, destination=str(destination)))
    merge_intent_hash = mc.sha(BANK / 'MERGE_INTENT.json')
    replacement_receipt = dict(repair['image'], origin='Actual native frame354 rerender; not an original bank image',
                               merge_intent_sha256=merge_intent_hash, repair_receipt=str(REPAIR / 'receipt.json'),
                               repair_receipt_sha256=mc.sha(REPAIR / 'receipt.json'), rejected_original_sha256=REJECTED,
                               native_saves=0, raster_edits=0)
    repaired_receipt_path = BANK / 'review__rear/image_receipts/frame_057.json'
    immutable_json(repaired_receipt_path, replacement_receipt)
    merged_hashes = {}
    for view, original in manifests.items():
        record = json.loads(json.dumps(original))
        record['media_origin'] = 'Immutable hardlink merge of original native render bank plus explicit one-frame native repair overlay; not a new full render'
        record['repair_overlay'] = {'merge_intent': str(BANK / 'MERGE_INTENT.json'), 'merge_intent_sha256': merge_intent_hash,
                                  'original_render_manifest': str(ORIGINAL / ('review__' + view) / 'render.json'),
                                  'original_render_manifest_sha256': authority[str(ORIGINAL / ('review__' + view) / 'render.json')],
                                  'repaired_video_indices': [57] if view == 'rear' else [], 'repair_receipt_sha256': mc.sha(REPAIR / 'receipt.json')}
        if view == 'rear':
            record['frames']['057.png'] = REPLACEMENT
            record['image_receipts']['frame_057'] = mc.sha(repaired_receipt_path)
        path = BANK / ('review__' + view) / 'render.json'
        immutable_json(path, record)
        mc.validate_manifest(record, view)
        merged_hashes[view] = mc.sha(path)
    merge = {'schema': intent['schema'], 'merge_intent': str(BANK / 'MERGE_INTENT.json'), 'merge_intent_sha256': merge_intent_hash,
             'merged_render_manifests': merged_hashes, 'hardlinks': hardlinks, 'repair': intent['repair'], 'counts': intent['counts'],
             'nonblack_native_frames_checked': 240, 'limits': intent['limits']}
    immutable_json(BANK / 'MERGE.json', merge)
    verify_bank()
    print('## Immutable repaired bank verified: 239 original frames + native354 repair + five stills', BANK, flush=True)


if __name__ == '__main__':
    main()
