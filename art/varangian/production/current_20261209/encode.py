"""Build a checked native DDS atlas from one verified Varangian PNG atlas."""
import argparse
from shutil import copyfile
import sys

import numpy as np
from PIL import Image

from sources import ROOT, WORK, Path, read, sha, write

CODEC = ROOT / 'runtime/troop-dds-20261012/conversion'
sys.path.insert(0, str(CODEC))
from pipeline import convert_one, decode_dds_top_down, page_reports, validate_frames
from mask_policy import require_encoding, shader_policy


def encode(source, output, encoder, proof):
    for directory in (source, output):
        if not directory.is_relative_to(WORK):
            raise ValueError(f'Atlas must be within the owned work directory: {directory}')
    pin = read(CODEC / 'encoder-pin.json')
    if sha(encoder) != pin['sha256']:
        raise ValueError('Encoder SHA-256 does not match the project pin')
    mask_policy = shader_policy(proof)
    manifest = read(source / 'manifest.json')
    table = source / 'frames.tsv'
    if (manifest['file'] != 'body_swordsman' or not manifest['unit'].startswith('Varangian/')
            or sha(table) != manifest['framesSha256'].lower()):
        raise ValueError('Incorrect carrier or changed frame table')
    pages = {i: (page['width'], page['height']) for i, page in enumerate(manifest['pages'])}
    frames = validate_frames(table, pages)
    if len(frames) != manifest['frames']:
        raise ValueError('Manifest and frame table count disagree')
    output.mkdir(parents=True, exist_ok=False)
    reports = []
    for index, page in enumerate(manifest['pages']):
        decoded = []
        original = []
        for key, digest_key, role in (('name', 'sha256', 'colour'), ('mask', 'maskSha256', 'mask')):
            suffix = '_m' if role == 'mask' else ''
            if page[key] != f'page{index}{suffix}.png':
                raise ValueError('Unexpected PNG page name')
            row = dict(source=page[key], oldSHA256=page[digest_key].lower(), role=role,
                       width=page['width'], height=page['height'])
            scratch = output / 'conversion' / Path(row['source']).stem
            result = convert_one(source, scratch, encoder, row, 'gpu', mask_policy=mask_policy)
            if (result['width'], result['height']) != pages[index]:
                raise ValueError('DDS page dimensions changed')
            if role == 'mask':
                require_encoding(result, mask_policy)
            target = scratch / 'encoder' / result['target']
            with Image.open(source / row['source']) as image:
                original.append(np.asarray(image.convert('RGBA')))
            decoded.append(decode_dds_top_down(target))
            write(scratch / 'receipt.json', result)
            page[key], page[digest_key] = target.name, result['newSHA256']
            target.rename(output / target.name)
        page_frames = [row for row in frames if row['page'] == index]
        reports.extend(page_reports(original[0], decoded[0], original[1], decoded[1], page_frames, page['height']))

    failures = [{key: row[key] for key in ('slot', 'alternate', 'page', 'failures')}
                for row in reports if not row['passed']]
    write(output / 'quality.json', dict(frames=len(reports), failures=failures,
          coverage='Independent Pillow DDS decode and CPU shader comparisons', native_render_tested=False,
          rgba_alpha_max=max(row['alpha']['max'] for row in reports),
          team_mask_p99_max=max(row['maskVisibleWeighted']['redTeamTint']['p99'] for row in reports)))
    if failures:
        raise ValueError(f'{len(failures)} frame(s) failed DDS fidelity checks. See {output / "quality.json"}.')
    copyfile(table, output / table.name)
    write(output / 'manifest.json', manifest)
    for page in manifest['pages']:
        for key in ('name', 'mask'):
            (output / 'conversion' / Path(page[key]).stem / 'padded-input'
             / Path(page[key]).with_suffix('.png')).unlink()
    print(f'Checked {len(frames)} frames on {len(pages)} DDS page pairs at {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for option in ('source', 'output', 'encoder', 'shader-proof'):
        parser.add_argument(f'--{option}', required=True, type=Path)
    args = parser.parse_args()
    encode(args.source.resolve(), args.output.resolve(), args.encoder.resolve(), args.shader_proof.resolve())
