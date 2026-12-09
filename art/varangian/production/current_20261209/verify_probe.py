"""Check the small native export before scheduling full banks."""
from sources import *

CASES = ('danish_axe_deathA','danish_axe_deathC','sword_shield_idle','one_hand_axe_climb')


def main(directory):
    results = {}
    for name in CASES:
        folder = directory/'finished'/name
        manifest = read(folder/'frames.json')
        rows = manifest['frames']
        assert read(folder/'clipping.json')==[] and len(rows)==3
        assert all(r['team_pixels']>0 and r['team_on_shadow_only']==0 for r in rows)
        assert all(r['raw_mask_alpha_max_diff']==0 for r in rows)
        if name.endswith('_climb'):
            assert all(r['shadow_alpha_max']==0 for r in rows)
        if name.endswith('_deathA'):
            assert manifest['blood_objects']==[]
        if name.endswith('_deathC'):
            assert len(manifest['blood_objects'])==5
        results[name] = dict(manifest_sha256=sha(folder/'frames.json'),frames=len(rows),
                pattern=manifest['appearance']['pattern'],finish=manifest['appearance']['finish'],
                team_pixels=[r['team_pixels'] for r in rows],
                shadow_alpha=[r['shadow_alpha_max'] for r in rows],
                source_frames=[r['source_frame'] for r in rows])
    write(directory/'checks.json',dict(results=results,
          limits='Twelve render/finish samples with color and mask alpha checks. Full action, variant routes and live art are separate.'))


if __name__=='__main__':
    import sys

    main(Path(sys.argv[1]).resolve())
