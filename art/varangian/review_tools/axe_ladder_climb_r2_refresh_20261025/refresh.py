"""Refresh disposable R2 media only; never save or revise the frozen scene."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
BASE = R / 'art/varangian/review_tools/axe_ladder_climb_r2'
ORIGINAL = R / '_work/varangian/axe_ladder_climb_r2'
S = R / '_work/varangian/axe_ladder_climb_r2_refresh_20261025'
M = Path('C:/CodexArtReviews/byzantine-varangian-axe-climb-r2-refresh-20261025')
EXPECTED = '483eb7a8f4e3034db9e5160a9aa0e9ac7d6cc5e772b19612e685bfc488c64671'

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def initialize():
    receipt = json.loads((BASE / 'REVIEW_RECEIPT.json').read_text())
    assert receipt['candidate_sha256'] == EXPECTED == sha(receipt['candidate'])
    for path, digest in receipt['current_helpers'].items():
        assert sha(R / path) == digest, path
    for name in ['manifest.json', 'native_checks.json', 'asset_checks.json']:
        p = ORIGINAL / name
        assert sha(p) == receipt['files'][str(p)], name
    rendering = json.loads((ORIGINAL / 'selected_render_receipt.json').read_text())
    assert sha(R / 'art/varangian/composite_review/render.py') == rendering['production_renderer_sha256']
    S.mkdir(parents=True, exist_ok=True)
    manifest = ORIGINAL / 'manifest.json'
    target = S / manifest.name
    if target.exists():
        assert target.read_bytes() == manifest.read_bytes()
    else:
        target.write_bytes(manifest.read_bytes())
    return receipt

def dispatch(stage):
    initialize()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(BASE))
    import common
    common.S = S
    common.M = M
    common.H = H
    if stage == 'proof':
        sys.argv = [str(BASE / 'render.py'), 'proof']
        target = BASE / 'render.py'
    else:
        assert stage in ['render', 'prepare_media', 'encode']
        sys.argv = [str(BASE / (stage + '.py'))]
        target = BASE / (stage + '.py')
    runpy.run_path(str(target), run_name='__main__')

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    assert len(args) == 1
    dispatch(args[0])
