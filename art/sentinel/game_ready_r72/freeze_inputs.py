"""Pin protected preview, actual native pixels, recipes and scoped runtime inputs."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;REPO=HERE.parents[2]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    inputs=read(UNIT/'review/axe_acceleration_r71/review_inputs.json')['inputs'].copy()
    for name,record in inputs.items():
        p=Path(name);p=p if p.is_absolute() else REPO/p
        assert sha(p)==record['sha256'],('Protected R71 input changed',name)
    paths=[*HERE.glob('*.py'),*HERE.glob('*.ps1'),HERE/'README.md',HERE/'fitted.json',HERE/'playback_contract.json',
        UNIT/'review/axe_acceleration_r71/approval.json',
        Path('D:/CodexArtReviews/sentinel_game_ready_r70/Sentinel_Varangian_Original_Fingers_R70.blend'),
        root/'review_receipt.json',root/'in_game_review_authorization.json',root/'variants_review.json',root/'reuse_receipt.json',
        root/'installed_baseline/manifest.json',root/'installed_baseline/ByzantineUnits.dll',root/'installed_baseline/evidence.json',root/'pixel_audit.json',
        UNIT/'game_ready_r70/render.py',UNIT/'game_ready_r70/fitted.json',
        UNIT/'game_ready_r66/render.py',UNIT/'game_ready_r66/sprite_config.json',
        REPO/'art/hoplite/sprites/finish_sprites.py',REPO/'runtime/preview/tools/build_preview_assets.py']
    for name in ('src/SentinelMeleeAnimation.cs','build_sentinel_r72.ps1','install_sentinel_r72.ps1','common.ps1'):
        paths.append(REPO/'runtime/units'/name)
    for name in ('sentinel-r72-melee-checks','sentinel-r72-release-check'):
        paths.extend(p for p in (REPO/'runtime/units'/name).rglob('*') if p.is_file() and not {'bin','obj'}.intersection(p.parts))
    paths.append(REPO/'tools/check_animation_playback.py')
    for bank in range(1,8):
        for action in read(HERE/'playback_contract.json')['actions']:
            raw=root/f'pattern_{bank}/raw/{action}';finished=root/f'pattern_{bank}/finished/{action}'
            paths.extend([raw/'frames.json',raw/'poses.json',finished/'frames.json'])
            for row in read(finished/'frames.json')['frames']:
                paths.extend(finished/row[field] for field in ('image','mask'))
    paths.extend(root/r['file'] for r in read(root/'review_receipt.json')['outputs'])
    paths.extend(root/r['file'] for r in read(root/'variants_review.json')['outputs'])
    for p in set(paths):
        assert p.exists(),p
        name=p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
        inputs[name]={'sha256':sha(p)}
    result={'state':'frozen_for_author_requested_in_game_review','inputs':inputs,'installed':False,'live_acceptance':'pending author'}
    (root/'review_inputs.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('Frozen',len(inputs),'protected inputs, complete native pixels and scoped sources.')
if __name__=='__main__':main()
