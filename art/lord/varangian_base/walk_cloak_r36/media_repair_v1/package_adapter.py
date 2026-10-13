"""Run unchanged pinned GPU v2 packagers with the explicitly authorized new destination."""
from pathlib import Path
import argparse
import sys

OWN = Path(__file__).resolve().parent
FROZEN = OWN.parent / 'media_gpu_v2'
sys.path.insert(0, str(FROZEN))
import media_common as mc
from merge_bank import BANK, verify_bank

REVIEWED = mc.OUT.with_name('Lord_Cloak_Walk_R36_Reviewed')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('videos', 'overview'))
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    mc.check_executables()
    mc.check_package_runtime()
    merge = verify_bank()
    mc.require(mc.OUT.name == 'Lord_Cloak_Walk_R36', 'Original authorized destination changed')
    mc.require(REVIEWED.parent == mc.OUT.parent and REVIEWED.name == 'Lord_Cloak_Walk_R36_Reviewed', 'Wrong repair destination')
    # Scoped process-local adapter only: frozen module files and original receipts stay unchanged.
    mc.OUT = REVIEWED
    if args.stage == 'videos':
        import package_video
        sys.argv = [str(FROZEN / 'package_video.py'), '--bank', BANK.name, '--out', str(REVIEWED)]
        if args.resume:
            sys.argv.append('--resume')
        package_video.main()
    else:
        import compose_overview
        sys.argv = [str(FROZEN / 'compose_overview.py'), '--out', str(REVIEWED)]
        compose_overview.main()
    verify_bank()
    provenance = {'schema': 'R36 repaired historical WIP package overlay v1', 'merge': str(BANK / 'MERGE.json'),
                  'merge_sha256': mc.sha(BANK / 'MERGE.json'), 'merge_intent_sha256': merge['merge_intent_sha256'],
                  'repair': merge['repair'], 'counts': merge['counts'], 'original_recipes': mc.recipe_hashes(),
                  'adapter': str(Path(__file__)), 'adapter_sha256': mc.sha(Path(__file__)),
                  'destination': str(REVIEWED), 'native_saves': 0, 'raster_edits': 0,
                  'limits': merge['limits']}
    path = REVIEWED / 'MERGE_PROVENANCE.json'
    if path.exists():
        mc.require(mc.read_json(path) == provenance, 'Prior merge provenance differs')
    else:
        mc.write_new_json(path, provenance)
    print('## Frozen packager stage complete:', args.stage, REVIEWED, flush=True)


if __name__ == '__main__':
    main()
