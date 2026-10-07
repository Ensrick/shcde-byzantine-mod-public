"""Pin all protected appearances, selected sources, recipes and evaluated exports."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;REPO=HERE.parents[2]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    inputs={}
    for name,record in read(UNIT/'review/axe_varangian_r69/review_inputs.json')['inputs'].items():
        path=Path(name);path=path if path.is_absolute() else REPO/path
        assert sha(path)==record['sha256'],('Protected input changed',name)
        inputs[name]=record
    paths=[*HERE.glob('*.py'),*HERE.glob('*.ps1'),HERE/'README.md',HERE/'fitted.json',HERE/'playback_contract.json',
        UNIT/'review/axe_varangian_r69/approval.json',UNIT/'review/alert_elbow_open_r39/alert_base.json',
        Path(read(HERE/'fitted.json')['candidate']),root/'review_receipt.json',root/'in_game_review_authorization.json',
        root/'join_audit_chop_to_sweep.json',root/'join_audit_sweep_to_chop.json',root/'variants_review.json']
    for name in ('UnitSprites.cs','SentinelSlots.cs','SentinelMeleeAnimation.cs','UnitsPlugin.cs'):paths.append(REPO/'runtime/units/src'/name)
    for name in ('ByzantineUnits.csproj','info.json','build_sentinel_r70.ps1','install_sentinel_r70.ps1','common.ps1'):
        paths.append(REPO/'runtime/units'/name)
    for folder in ('sentinel-melee-checks','sentinel-r70-release-check','checks'):
        paths.extend(p for p in (REPO/'runtime/units'/folder).rglob('*') if p.is_file() and not {'bin','obj','__pycache__'}.intersection(p.parts))
    paths.extend(REPO/'tools'/n for n in ('check_animation_playback.py','test_animation_playback.py'))
    contract=read(HERE/'playback_contract.json')
    for pattern in range(1,8):
        for action in contract['actions']:
            paths.extend((root/f'pattern_{pattern}/raw/{action}/poses.json',root/f'pattern_{pattern}/raw/{action}/frames.json',root/f'pattern_{pattern}/finished/{action}/frames.json'))
    for p in paths:
        assert p.exists(),p
        name=p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
        inputs[name]=dict(sha256=sha(p))
    result=dict(state='frozen_for_author_requested_in_game_review',inputs=inputs,installed=False,live_acceptance='pending author')
    (root/'review_inputs.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('Frozen',len(inputs),'protected sources, recipes and complete export manifests')
if __name__=='__main__':main()
