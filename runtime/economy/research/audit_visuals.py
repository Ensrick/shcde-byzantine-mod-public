"""Offline disassembly of the native resource-visual-only helpers."""
from pathlib import Path
import sys, re, struct, hashlib, json
sys.path.insert(0,'C:/Users/danjo/source/repos/skyrim-tools-builds/native-analysis-python')
import capstone
HERE=Path(__file__).resolve().parent
path=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')
data=path.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0]
assert hashlib.sha256(data).hexdigest()=='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
sections=[]
for i in range(struct.unpack_from('<H',data,pe+6)[0]):
 p=pe+24+struct.unpack_from('<H',data,pe+20)[0]+40*i
 size,rva,rs,raw=struct.unpack_from('<IIII',data,p+8)
 sections.append((data[p:p+8].rstrip(b'\0').decode(),rva,size,raw,rs))
def read(rva,size):
 for _,v,s,r,rs in sections:
  if v<=rva<v+max(s,rs):return data[r+rva-v:r+rva-v+size]
 raise ValueError(hex(rva))
pdata=next(s for s in sections if s[0]=='.pdata')
funcs=[struct.unpack_from('<III',data,p) for p in range(pdata[3],pdata[3]+pdata[4]-11,12)]
cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
receipt={}
for name,sig in [('building_visual','48 63 C2 45 33 DB'),('tile_visual','48 89 5C 24 ?? 55 56 57 41 54 41 55 41 56 41 57 48 83 EC ?? 4C 8D 05')]:
 pattern=b''.join(b'.' if p=='??' else re.escape(bytes([int(p,16)])) for p in sig.split())
 hits=list(re.finditer(pattern,data,re.DOTALL));assert len(hits)==1
 at=hits[0].start();sec=next(s for s in sections if s[3]<=at<s[3]+s[4]);rva=at-sec[3]+sec[1]
 fn=next((f for f in funcs if f[0]<=rva<f[1]),None)
 end=fn[1] if fn else (0xC062F if rva==0xC05B0 else rva+1024)
 code=read(rva,end-rva)
 (HERE/f'{name}.asm').write_text('\n'.join(f'{i.address:08X} {i.mnemonic:<8} {i.op_str}' for i in cs.disasm(code,rva)))
 receipt[name]={'rva':hex(rva),'end':hex(end),'sha256':hashlib.sha256(code).hexdigest(),'first16':code[:16].hex()}
code=read(0xAF210,0x80A)
assert hashlib.sha256(code).hexdigest()=='c86f092a1020560493eaaf20762abc1376536b015e2b2828b52492b19ed6110a'
assert 0xAF22B+0x84A9B9==0x8F9BE4
assert 0xAF232+0x641D97E==0x64CCBB0
receipt['armory_update']={'rva':'0xaf210','end':'0xafa1a','sha256':hashlib.sha256(code).hexdigest(),'dispatch_slot_rva':'0x8f9be4',
 'manager_rva':'0x64ccbb0','record_base_in_manager':'0x5c','rack_image_offsets':['0x5c','0x64','0x7c','0x84'],'display_enabled_offset':'0x34','visible_offset':'0x9e','recent_stock_timer_offset':'0xa4'}
(HERE/'armory_update.asm').write_text('\n'.join(f'{i.address:08X} {i.mnemonic:<8} {i.op_str}' for i in cs.disasm(code,0xAF210)))
(HERE/'visual_functions.json').write_text(json.dumps(receipt,indent=2))
print(receipt)
