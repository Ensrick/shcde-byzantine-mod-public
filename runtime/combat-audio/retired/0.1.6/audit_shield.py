"""Preserve read-only shield evidence; no game launch or audible playback."""
from pathlib import Path
import hashlib
import json
import os
import re
import struct

ROOT = Path(__file__).resolve().parent
GAME = Path(os.environ.get('SHCDE_GAME_DIR', r'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'))
receipt = json.loads((ROOT/'installed.json').read_text(encoding='utf-8-sig'))
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(Path(receipt['dll']).read_bytes()) == receipt['dllSha256']
bank = (GAME/'BepInEx/plugins/ByzantineCombatAudio/ShieldHits.dat').read_bytes()
assert sha(bank) == receipt['shield']['sha256'] and bank[:8] == b'SHLDSFX1'
offset = 12
hashes = []
for _ in range(struct.unpack_from('<I', bank, 8)[0]):
    rate, frames, length = struct.unpack_from('<III', bank, offset)
    offset += 12
    assert rate == 48000 and length == frames * 2
    hashes.append(sha(bank[offset:offset+length]))
    offset += length
assert offset == len(bank) and len(hashes) == len(set(hashes)) == 7
log = (GAME/'BepInEx/LogOutput.log').read_bytes()
text = log.decode('utf-8-sig', errors='replace')
rows = re.findall(r'Sword/shield submitted: (\d+); per-clip=([\d,]+); eligible nonfatal hits=(\d+)', text)
assert rows, 'No shield submission observations in log'
submitted, counts, eligible = rows[-1]
counts = [int(v) for v in counts.split(',')]
assert int(submitted) == sum(counts)
final = re.findall(r'Audio FINAL dispatch: clip=Byzantine sword shield hit (\d+); count=(\d+); pcm=([0-9a-f]+)', text)
observed = {}
for variant, count, fingerprint in final:
    assert hashes[int(variant)-1] == fingerprint
    observed[variant] = dict(count=int(count), pcm_sha256=fingerprint)
report = dict(installed_version=receipt['version'], source_commit=receipt['sourceCommit'], log_sha256=sha(log),
    last_submission_checkpoint=dict(submitted=int(submitted), per_clip=counts, eligible=int(eligible)),
    legacy_final_observations=observed,
    shield_final_checkpoints=re.findall(r'Shield FINAL dispatch .*', text),
    decisions=re.findall(r'Shield contact decisions .*', text),
    native_weapon_observations=re.findall(r'Native weapon FINAL dispatch:.*', text),
    limits='Submission checkpoints are not complete final dispatch counts or perceived variety. Older logs omit native weapon clips. No speaker-output claim.')
out = ROOT/'out/shield_audit'/sha(log)[:12]
out.mkdir(parents=True, exist_ok=True)
(out/'LogOutput-observed.log').write_bytes(log)
(out/'evidence.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, indent=2))
