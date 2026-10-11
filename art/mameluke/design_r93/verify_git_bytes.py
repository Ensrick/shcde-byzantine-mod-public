"""Prove staged frozen inputs retain their recorded bytes on Windows."""
from pathlib import Path
import hashlib
import json
import subprocess

here = Path(__file__).resolve().parent
repo = here.parents[2]
manifest = json.loads((here / 'pose_audit/collar_audit/review_manifest.json').read_text(encoding='utf-8'))
paths = [Path(row['path']) for row in manifest['owned_frozen_files']]
paths += [here / name for name in [
    'pose_audit/collar_audit/review_manifest.json',
    'scene_receipt.json', 'render_receipt.json', 'review_receipt.json',
    'review_audit/SAVED_NATIVE_REVIEW.json', 'build.py', 'preservation.py',
]]
for path in paths:
    staged = subprocess.check_output(['git', 'show', ':' + path.relative_to(repo).as_posix()], cwd=repo)
    assert hashlib.sha256(staged).digest() == hashlib.sha256(path.read_bytes()).digest(), path
print(f'PASS: {len(paths)} frozen input/receipt files retain exact working bytes in the Git index.')
