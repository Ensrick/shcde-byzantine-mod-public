"""Read-only native/table/installed PCM audit. Does not launch the game or claim listening acceptance."""
from pathlib import Path
import hashlib, json, re, struct

ROOT = Path(__file__).resolve().parents[2]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
native = GAME / 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
data = native.read_bytes()
assert hashlib.sha256(data).hexdigest() == 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
pe = struct.unpack_from('<I', data, 0x3c)[0]
count, opt = struct.unpack_from('<H', data, pe + 6)[0], struct.unpack_from('<H', data, pe + 20)[0]
sections = [struct.unpack_from('<IIII', data, pe+24+opt+i*40+8) for i in range(count)]
section = next(s for s in sections if s[1] <= 0x2960 < s[1]+max(s[0], s[2]))
offset = section[3]+0x2960-section[1]
assert hashlib.sha256(data[offset:offset+48]).hexdigest() == '704036f91d6edd6661276b74215efe831f90a8c822473f4894340d3adeb5cf81'
table = ROOT.parent/'ranger-sprite-prototype/vendor/runtime-research/Serpens66/_inspect/AssemblyCSharp/SFXManager.cs'
body = table.read_text().split('stronghold_main_list =', 1)[1].split('\n\t};', 1)[0]
rows = [re.findall(r'"([^\"]*)"', line) for line in body.splitlines() if '{ "' in line]
assert len(rows) == 329
for sound, prefix in [(118, 'speardth_0'), (153, 'speardth_'), (240, 'axedeath_'), (241, 'axedeath_'), (186, 'pikebasic_'), (187, 'spearbasic_'), (242, 'axehit')]:
    clips = [c for c in rows[sound] if c != 'Null']
    assert all(prefix in c for c in clips), (sound, clips)
assert len(set(c for sound in [118,153] for c in rows[sound] if c != 'Null')) == 16
local = ROOT/'runtime/preview/out/audio/SpearImpacts.dat'
installed = GAME/'BepInEx/plugins/ByzantinePreview/SpearAudio/SpearImpacts.dat'
assert local.read_bytes() == installed.read_bytes(), 'Installed custom bank differs'
manifest = json.loads(local.with_suffix('.json').read_text())
pack = local.read_bytes(); assert pack[:8] == b'SPRSFX01'
assert len(manifest['clips']) == struct.unpack_from('<I',pack,8)[0] == 16
assert hashlib.sha256(pack).hexdigest() == manifest['pack_sha256']
offset=12; hashes=[]
for row in manifest['clips']:
    rate, frames, length = struct.unpack_from('<III',pack,offset); offset+=12
    pcm=pack[offset:offset+length]; offset+=length
    assert rate == 48000 and frames*2 == length and 2400 <= frames <= 30000
    h=hashlib.sha256(pcm).hexdigest(); hashes.append(h); assert h == row['pcm_sha256']
assert offset == len(pack) and len(set(hashes)) == 16
assert len(set(c['source'] for c in manifest['clips'])) == 6
print('PASS: pinned native positional audio entry; exact native spear/axe bank IDs; 16 native spear death clips; installed custom bank has all 16 distinct crops from six sources.')
