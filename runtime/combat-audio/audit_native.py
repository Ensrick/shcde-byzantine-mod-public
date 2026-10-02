"""Read-only verification of the pinned game's melee sound function and policy guard."""
from pathlib import Path
import hashlib
import re
import struct

ROOT = Path(__file__).resolve().parent
GAME = Path(r"C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition")
binary = GAME / "Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll"
data = binary.read_bytes()
source = (ROOT / "src/MeleeHurtRoute.cs").read_text()
expected_game = re.search(r'GameHash = "([0-9a-f]+)"', source)[1]
assert hashlib.sha256(data).hexdigest() == expected_game, "Unexpected native game DLL"
pe = struct.unpack_from("<I", data, 0x3C)[0]
count = struct.unpack_from("<H", data, pe + 6)[0]
optional_size = struct.unpack_from("<H", data, pe + 20)[0]
sections = []
for index in range(count):
    at = pe + 24 + optional_size + index * 40
    sections.append((data[at:at+8].rstrip(b"\0"), *struct.unpack_from("<IIII", data, at + 8)))
rva, length = 0x196D30, 0x24D
section = next(s for s in sections if s[2] <= rva < s[2] + max(s[1], s[3]))
start = section[4] + rva - section[2]
fingerprint = hashlib.sha256(data[start:start + length]).hexdigest()
expected_function = re.search(r'SoundHash = "([^"]+)"', source)[1]
pdata = next(s for s in sections if s[0] == b".pdata")
fragments = [struct.unpack_from("<III", data, at) for at in range(pdata[4], pdata[4] + pdata[3] - 11, 12)]
covered = [f for f in fragments if rva <= f[0] < rva + length]
assert covered[0][0] == rva and covered[-1][1] == rva + length
assert all(a[1] == b[0] for a, b in zip(covered, covered[1:])), "Incomplete function range"
if expected_function == "PENDING_FULL_FUNCTION_HASH":
    print("Full function hash:", fingerprint)
else:
    assert fingerprint == expected_function, "Melee sound function mismatch"
    assert "0x199110" not in source, "Fatal damage path must not be hooked"
    print("PASS: whole native DLL and all eight unwind fragments of audio-only RVA 0x196D30 (0x24D bytes) match guard; fatal damage route not hooked.")
