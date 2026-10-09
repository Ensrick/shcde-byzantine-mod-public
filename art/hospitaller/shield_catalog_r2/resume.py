"""Create a fresh job subset; never overwrite a failed render directory."""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--jobs', type=Path, required=True)
p.add_argument('--ids', required=True)
p.add_argument('--out', type=Path, required=True)
args = p.parse_args()
assert not args.out.exists()
selected = args.ids.split(',')
jobs = [job for job in json.loads(args.jobs.read_text()) if job['id'] in selected]
assert {job['id'] for job in jobs} == set(selected)
args.out.write_text(json.dumps(jobs, indent=2) + '\n')
