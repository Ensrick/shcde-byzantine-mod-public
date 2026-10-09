"""Safely extract the newly selected one-handed sword to a fresh private directory."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('equipment_safe_zip', HERE.parent / 'sword_options_r1/extract.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
parser = argparse.ArgumentParser()
parser.add_argument('--archive', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
with args.archive.open('rb') as file:
    digest = hashlib.file_digest(file, 'sha256').hexdigest()
module.unpack(args.archive, args.out)
(args.out / 'intake.json').write_text(json.dumps(dict(source=args.archive.name, sha256=digest,
    license='Unverified source rights; private evaluation only'), indent=2) + '\n')
print('INTAKE', args.archive.name, digest)
