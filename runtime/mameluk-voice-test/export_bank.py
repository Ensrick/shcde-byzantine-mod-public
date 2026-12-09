"""Resume the private game sprite export, with one admitted Blender worker at a time."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from pack_sprites import discard_raw, pack, portrait, tracks, verified_track

GIB = 1024 ** 3


def main():
    parser = argparse.ArgumentParser()
    for name in ('repo', 'design', 'preserved', 'blender', 'work'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--only', action='append', metavar='ARMOUR_WEAPON_ACTION')
    args = parser.parse_args()
    work = args.work.resolve(strict=True)
    repo = args.repo.resolve(strict=True)
    if not work.is_relative_to(repo / '_work'):
        parser.error('Use an owned repo _work directory for game intermediates.')
    script = Path(__file__).with_name('run_export.py')
    folder = work / 'art'
    folder.mkdir(exist_ok=True)
    selected = set(args.only or ())
    if selected - {'_'.join(row) for row in tracks()}:
        parser.error('Unknown target track.')

    # The output stays on C:. One action is rendered/packed at a time, transient
    # frames are discarded after readback, and no shared-source files are written.
    for armour, weapon, action in tracks():
        key = '_'.join((armour, weapon, action))
        if selected and key not in selected:
            continue
        output = folder / key
        if (output / 'receipt.json').is_file():
            verified_track(output, armour, weapon, action)
            print(f'{key} verified from checkpoint', flush=True)
            continue
        if shutil.disk_usage(work).free < 106 * GIB:
            raise SystemExit('Game sprite export stopped at the 100 GiB C: reserve plus 6 GiB work allowance.')
        interim = work / ('raw_' + key)
        staged = folder / (key + '.packing')
        if output.exists() or staged.exists():
            raise SystemExit(f'Inspect the partial packed output for {key} before resuming.')
        if not (interim / 'frames.json').is_file():
            resuming = interim.exists()
            if resuming and not (interim / 'export_recipe.json').is_file():
                raise SystemExit(f'The interrupted {key} predates checksummed checkpoints. Preserve its files under a separate name before retrying.')
            attempt = sum(1 for _ in work.glob(key + '.try*.log')) + 1
            command = [sys.executable, '-B', str(script), '--blender', str(args.blender),
                       '--log', str(work / f'{key}.try{attempt}.log'), '--seconds', '2400', '--',
                       '--repo', str(repo), '--design', str(args.design), '--preserved', str(args.preserved),
                       '--output', str(interim), '--armour', armour, '--weapon', weapon, '--action', action,
                       '--persistent-data']
            if resuming:
                command.append('--resume')
            logging = {'key': key, 'event': 'worker_start', 'command': command}
            # Keep the actual local input paths in the ignored work area only.
            with (work / 'export_progress.jsonl').open('a', encoding='utf8') as stream:
                stream.write(json.dumps(logging) + '\n')
            subprocess.run(command, check=True)
        if not (interim / 'frames.json').is_file():
            raise SystemExit(f'Inspect the incomplete Blender worker output for {key} before resuming.')
        receipt = pack(repo, interim, staged, pilot=False)
        verified_track(staged, armour, weapon, action)
        if key == 'scale_saber_idle' and not (folder / 'portrait.png').exists():
            portrait(interim, folder / 'portrait.png')
        staged.rename(output)
        discard_raw(interim, receipt)
        with (work / 'export_progress.jsonl').open('a', encoding='utf8') as stream:
            stream.write(json.dumps({'key': key, 'event': 'packed', 'frames': len(receipt['frames'])}) + '\n')
        print(f'{key} packed and read back ({len(receipt["frames"])} frames)', flush=True)


if __name__ == '__main__':
    main()
