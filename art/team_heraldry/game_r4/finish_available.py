"""Finish completed R4 source groups; at most two CPU workers, no game writes."""
import argparse
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()


def finish(source):
    raw = source.parent.parent
    group = source.parent.name
    hoplite = source.is_relative_to(a.out / 'Hoplite')
    target = raw.parent / ('frames' if hoplite else 'finished')
    expected = hashlib.sha256(source.read_bytes()).hexdigest()
    done = target / group / 'frames.json'
    if done.is_file():
        receipt = json.loads(done.read_bytes())
        assert receipt.get('r4FinishInputSha256') == expected, ('Finished input changed', done)
        return ('reuse', str(done), len(receipt['frames']))
    manifest = json.loads(source.read_bytes())
    assert not manifest.get('geometry_only') and not manifest.get('smoke')
    command = [sys.executable, str(HERE / 'finish_group.py'), '--raw', str(raw),
               '--out', str(target), '--group', group, '--cache-root', str(a.out / 'shadow_cache')]
    if hoplite:
        command.append('--hoplite')
    log = raw.parent / (group + '_finish.log')
    assert not log.exists(), ('Preserve previous failed finish', log)
    with log.open('wb') as output:
        subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    assert done.is_file()
    return ('finished', str(done), len(manifest['frames']))


sources = []
for unit in ('Hoplite', 'Sentinel', 'Vanguard', 'IconBearer'):
    folder = a.out / unit
    if folder.is_dir():
        sources.extend(folder.glob('**/raw/*/frames.json'))
with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(finish, sorted(sources)))
(a.out / 'finish_available.json').write_text(json.dumps(results, indent=2) + '\n')
print('Complete source groups', len(results), 'finished slots', sum(r[2] for r in results), flush=True)
