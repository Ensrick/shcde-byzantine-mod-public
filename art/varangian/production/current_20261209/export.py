"""Render, finish and pack one exact loadout/appearance bank outside the game."""
import argparse
import csv
import subprocess
import sys

from sources import HERE, ROOT, STATES, WORK, read, sha, write

STUDIO = ROOT/'art/hoplite/sprites'
PACKER = ROOT/'runtime/preview/tools/build_preview_assets.py'
COVERAGE = ROOT/'runtime/preview/tools/identity_coverage.py'
PACK_STAGE = ROOT/'runtime/preview/out/varangian_production_20261209'


def command(*parts):
    subprocess.run([sys.executable,'-B','-X','utf8',*map(str,parts)],cwd=ROOT,check=True)


def clear_frames(directory, records, raw):
    assert not directory.is_symlink() and directory.resolve().is_relative_to(WORK.resolve())
    names = {record['image'] for record in records}
    if raw:
        names.update(record['raw_mask'] for record in records)
        names.update(record['shadow'] for record in records)
        names.update(path.name for path in directory.glob('*.topology.npy'))
        if (directory/'no_shadow.npy').exists():
            names.add('no_shadow.npy')
    else:
        names.update(record['mask'] for record in records)
    for name in names:
        path = directory/name
        assert path.resolve().parent==directory.resolve() and not path.is_symlink()
    for name in names:
        (directory/name).unlink(missing_ok=True)


def render_block(args, job, state):
    name = f'{args.loadout}_{state}'
    raw = job/'raw'/name
    processed = job/'finished'/name
    if state=='climb' and (job/'ladder'/name/'frames.json').exists():
        processed = job/'ladder'/name
    if not (raw/'frames.json').exists():
        if args.pack_only:
            raise FileNotFoundError(raw/'frames.json')
        assert not raw.exists(), f'Archive the incomplete export block, then retry: {raw}'
        command(HERE/'launch.py','render','--loadout',args.loadout,'--state',state,
                '--pattern',args.pattern,'--finish',args.finish,'--out',job,'--samples',args.samples)
    if not (processed/'frames.json').exists():
        if args.pack_only:
            raise FileNotFoundError(processed/'frames.json')
        command(STUDIO/'finish_sprites.py','--raw',job/'raw','--out',job/'finished','--groups',name)
    manifest = read(processed/'frames.json')
    assert manifest['appearance']['pattern']==args.pattern and manifest['appearance']['finish']==args.finish
    if args.pattern=='diamond':
        assert manifest['appearance'].get('shield') == {
            'boss': True, 'board_vertices': 851, 'paint_surface': 'Varangian shield paint | annulus',
        }, 'Diamond bank predates the requested boss. Preserve it and render the corrected bank.'
    assert manifest['render']['samples']==args.samples
    assert read(processed/'clipping.json')==[]
    assert all(r['team_on_shadow_only']==0 and r['raw_mask_alpha_max_diff']<=2 for r in manifest['frames'])
    if state=='climb':
        assert len(manifest['frames'])==96
        assert all(r['shadow_alpha_max']==0 for r in manifest['frames'])
    if state in ('deathA','deathC'):
        assert bool(manifest['blood_objects'])==(state=='deathC')
    return manifest


def pack_atlas(args, job, kind, frames, max_slot):
    unit = f'Varangian/{args.loadout}'
    target = job/'atlases'/kind/unit/'body_swordsman'
    staged = PACK_STAGE/args.loadout/args.pattern/args.finish/kind
    packed = target if (target/'manifest.json').is_file() else staged/unit/'body_swordsman'
    if not (packed/'manifest.json').is_file():
        command(PACKER, '--unit', unit, '--replace', frames, '--max-slot', max_slot,
                '--out', staged, '--preserve-team-colour', '--page-size', 2048)
    manifest = read(packed/'manifest.json')
    assert manifest['unit']==unit and manifest['roundTrip']=='every crop read back identical'
    expected = {file.parent.name:sha(file) for file in frames.glob('*/frames.json')}
    recorded = {row['group']:row['framesJsonSha256'].lower() for row in manifest['replacements']}
    if recorded != expected:
        raise ValueError(f'Packed atlas came from different finished frames. Preserve the old atlas at {packed}.')
    assert sha(packed/'frames.tsv')==manifest['framesSha256'].lower()
    for page in manifest['pages']:
        assert sha(packed/page['name'])==page['sha256'].lower()
        assert sha(packed/page['mask'])==page['maskSha256'].lower()
    if packed != target:
        target.parent.mkdir(parents=True,exist_ok=True)
        packed.rename(target)
    return target


def clean_after_pack(job, manifest, state, name):
    clear_frames(job/'raw'/name,manifest['frames'],raw=True)
    finished = job/('ladder' if state=='climb' else 'finished')/name
    clear_frames(finished,manifest['frames'],raw=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('loadout',choices=('danish_axe','sword_shield','one_hand_axe'))
    parser.add_argument('pattern')
    parser.add_argument('finish',choices=('steel','gilded'))
    parser.add_argument('--samples',type=int,default=16)
    parser.add_argument('--blocks',nargs='+',choices=STATES)
    parser.add_argument('--pack-only',action='store_true',help='Require all completed render and finish receipts')
    args = parser.parse_args()
    assert args.samples>0
    state_list = args.blocks or list(STATES)
    if args.pack_only and args.blocks:
        parser.error('--pack-only requires the entire bank')
    assert len(set(state_list))==len(state_list)
    inputs = read(WORK/'inputs.json')
    assert args.pattern in inputs['appearance']['patterns']
    job = WORK/'banks'/args.loadout/args.pattern/args.finish
    if (job/'packed.json').exists():
        receipt = read(job/'packed.json')
        if args.pattern=='diamond':
            assert receipt.get('shield_boss') is True, 'Packed diamond bank predates the requested boss.'
        assert receipt['samples']==args.samples and receipt['source_index_sha256']==sha(WORK/'inputs.json')
        for directory, hashes in receipt['atlases'].items():
            assert all(sha(job/directory/name)==digest for name, digest in hashes.items())
        for state in STATES:
            name = f'{args.loadout}_{state}'
            group = job/('ladder' if state=='climb' else 'finished')/name
            clean_after_pack(job,read(group/'frames.json'),state,name)
        print('Already packed',job)
        return
    manifests = {state:render_block(args,job,state) for state in state_list}
    if args.blocks:
        return
    # Keep the native atlas shape accepted by the current carrier separate
    # from the private ladder block, which has its own runtime contract.
    climb = job/'finished'/f'{args.loadout}_climb'
    ladder = job/'ladder'
    ladder.mkdir(exist_ok=True)
    private = ladder/climb.name
    if not private.exists():
        climb.rename(private)
    carrier = pack_atlas(args,job,'carrier',job/'finished',1087)
    ladder_atlas = pack_atlas(args,job,'ladder',ladder,1183)
    if not (carrier/'coverage.json').is_file():
        command(COVERAGE,carrier)
    assert read(carrier/'coverage.json')['complete']
    assert read(carrier/'coverage.json')['framesSha256']==read(carrier/'manifest.json')['framesSha256']
    with (ladder_atlas/'frames.tsv').open(encoding='utf-8',newline='') as file:
        rows = list(csv.DictReader(file,delimiter='\t'))
    assert len(rows)==96 and all(row['alt']=='0' for row in rows)
    assert {int(row['slot']) for row in rows}==set(range(1088,1184))
    write(job/'packed.json',dict(loadout=args.loadout,pattern=args.pattern,finish=args.finish,
          shield_boss=manifests['walk']['appearance'].get('shield',{}).get('boss'),
          samples=args.samples,source_index_sha256=sha(WORK/'inputs.json'),
          carrier_frames=read(carrier/'manifest.json')['frames'],ladder_frames=len(rows),
          atlases={str(folder.relative_to(job)):{path.name:sha(path) for path in folder.iterdir()
                   if path.is_file()} for folder in (carrier,ladder_atlas)}))
    for state, manifest in manifests.items():
        name = f'{args.loadout}_{state}'
        clean_after_pack(job,manifest,state,name)
    print('Verified carrier and ladder atlases for',args.loadout,args.pattern,args.finish)


if __name__=='__main__':
    main()
