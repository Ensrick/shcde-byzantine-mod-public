"""Freeze inspected three-bank output for committed, hash-guarded deployment."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);args=ap.parse_args()
    out=args.out.resolve();render=json.loads((HERE/'RENDER_CHECKS.json').read_text())
    assert render['totalFrames']==3712
    banks={}
    for unit in ('IconBearer','IconBearerAttacks','IconBearerVictory'):
        root=out/'bundle'/unit/'body_bedouin_healer';man=json.loads((root/'manifest.json').read_text())
        names=['manifest.json','frames.tsv']+[n for p in man['pages'] for n in (p['name'],p['mask'])]
        banks[unit]=dict(frames=man['frames'],files={n:sha(root/n) for n in names},sourcesSha256=sha(root.parent/'sources.json'))
    names=['FINAL.json','asset.json','approved_r3_prop_meshes.blend','prepare_asset.py','export_all.py','review_exports.py',
           'make_final.py','install_bundle.py','assert_closed.ps1','commit_receipts.py','verify_compiled_identity.ps1',
           'test_receipt_commit.py','receipt_commit_checks.json','compiled_identity.json','RENDER_CHECKS.json','INSTALL_REVIEW.md',
           'inspect_death_cache.py','death_cache_audit.json']
    inputs=[(HERE/n).relative_to(REPO).as_posix() for n in names]
    inputs+=['runtime/preview/tools/icon_bearer_spathion.py','runtime/preview/tools/unit_icon_bearer_final.py',
             'runtime/preview/tools/unit_icon_bearer_attacks.py','runtime/preview/tools/unit_icon_bearer_victory.py',
             'runtime/icon-bearer/src/Plugin.cs','runtime/icon-bearer/IconBearerController.csproj',
             'runtime/icon-bearer/info.json','runtime/icon-bearer/CHANGELOG.md','art/icon_bearer/review/spathion_fit_r1/APPROVAL.json']
    compiled=json.loads((HERE/'compiled_identity.json').read_text())
    final=dict(state='FINAL/RENDERED',release='IconBearer0.1.7-spathion-r3',
        approvedGeometrySha256='fe55a37b749c3b716c58f981bceaa99165f54244251cfe3bf55419b8e4e9b425',
        geometryFreezeCommit='07c2d65c74',exportRecipeCommit='df38d95268',controllerBuildCommit='00ce76afa6',
        controllerSha256=compiled['candidateSha256'],committedInputs=inputs,renderInputs=render['renderInputs'],banks=banks,
        behavior='Original object transforms, keys, drops, native cloth, clocks, stats, sounds and identity retained',
        visualReview=render.get('agentVisualReview','pending'),liveAcceptance='pending; user tests; no game launch')
    (HERE/'FINAL.json').write_text(json.dumps(final,indent=2)+'\n',encoding='utf-8')
    print('FINAL DEPLOYMENT PROOF:',sum(b['frames'] for b in banks.values()),'frames; controller',final['controllerSha256'])

if __name__=='__main__':
    main()
