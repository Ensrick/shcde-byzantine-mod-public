"""Verify exact native function/table inputs underlying recovery pacing; no game launch."""
from pathlib import Path
import struct,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
raw=(game/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
pe=struct.unpack_from('<I',raw,0x3c)[0];count=struct.unpack_from('<H',raw,pe+6)[0];opt=struct.unpack_from('<H',raw,pe+20)[0]
sections=[struct.unpack_from('<IIII',raw,pe+24+opt+i*40+8) for i in range(count)]
def at(rva,length):
 s=next(s for s in sections if s[1]<=rva<s[1]+max(s[0],s[2]));o=s[3]+rva-s[1];return raw[o:o+length]
function=at(0x145030,0x1a3a);assert hashlib.sha256(function).hexdigest()=='faaeb8b48cb776673d10327fb60363d296a53eaf3a0faebef60776d3b17fbef8'
tables={hex(rva):list(struct.unpack('16b',at(rva,16))) for rva in (0x32e2c8,0x32e310)}
assert all(rows[14]>0 and rows[15]<=0 for rows in tables.values())
source=ROOT.parent/'ranger-sprite-prototype/runtime-research/native-decomp-182b00.txt'
loop=source.read_text();assert '0x1a6] + 1' in loop and '0x242] + 1' in loop
decl=ROOT.parent/'ranger-sprite-prototype/vendor/runtime-research/Serpens66/_inspect/CrusaderDE-Native-Baseline/FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2/exports/decompiled-functions.c'
body=decl.read_text(encoding='utf-8',errors='replace').split('/* FUNCTION FUN_180145030 ',1)[1].split('/* FUNCTION ',1)[0]
assert 'void FUN_180145030(void)' in body and 'DAT_1809302c4' in body and '== 3' in body
report={'status':'pinned native function/table checks pass','native_dll_sha256':hashlib.sha256(raw).hexdigest(),'pikeman_update_rva':'0x145030','length':len(function),'sha256':hashlib.sha256(function).hexdigest(),'prologue_32':function[:32].hex(),'active_unit_index_rva':'0x9302c4','long_tables':tables,'interpretation':'Both long tables end at index15; index14 is valid noncontact recovery. Forwarding index14 during an eight-update terminal tail delays the next pair; counter3 damage amount/hit code stays native. Per cycle148 instead of132 updates: repeated native damage opportunities about10.8% slower.','sources':{str(source):hashlib.sha256(source.read_bytes()).hexdigest(),str(decl):hashlib.sha256(decl.read_bytes()).hexdigest()},'live_hook_observed':False}
(HERE/'native_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('Verified native PikemanUpdate signature/hash, active-unit index and both terminal tables; live QA pending')
