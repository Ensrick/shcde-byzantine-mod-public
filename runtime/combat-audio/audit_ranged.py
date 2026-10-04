"""Run pinned native projectile-pain instructions offline in Unicorn, without starting the game.

Dependencies: capstone and unicorn (local audit-only Python packages).
This verifies the existing native audio tail and BPL skip branch, not live detour installation.
"""
from pathlib import Path
import hashlib
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'.deps/combat-audio-audit'))
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

GAME = Path(r'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
raw = (GAME/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll').read_bytes()
source = (ROOT/'src/RangedHurtRoute.cs').read_text()
assert hashlib.sha256(raw).hexdigest() == 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
pe = struct.unpack_from('<I',raw,0x3c)[0]
count = struct.unpack_from('<H',raw,pe+6)[0]
opt = struct.unpack_from('<H',raw,pe+20)[0]
sections = [struct.unpack_from('<IIII',raw,pe+24+opt+i*40+8) for i in range(count)]
def at(rva,length):
    size,va,rs,offset = next(s for s in sections if s[1]<=rva<s[1]+max(s[0],s[2]))
    return raw[offset+rva-va:offset+rva-va+length]
for label,rva,length in [('FunctionHash',0x192750,256),('SiteHash',0x19376c,39)]:
    assert hashlib.sha256(at(rva,length)).hexdigest() == re.search(label+r' = "([a-f0-9]+)"',source)[1]
md = Cs(CS_ARCH_X86,CS_MODE_64)
instructions = list(md.disasm(at(0x19376c,39),0x19376c))
assert [(i.mnemonic,i.op_str) for i in instructions[:2]] == [('test','bpl, bpl'),('jne','0x193981')]
branch = list(md.disasm(at(0x1932dd,15),0x1932dd))
assert branch[0].op_str == 'dword ptr [rsi + r9 + 0xa20], 0' and branch[1].op_str == '0x19376c'

BASE,MANAGER,STACK,ID = 0x180000000,0x30000000,0x40000000,1
uc = Uc(UC_ARCH_X86,UC_MODE_64)
uc.mem_map(BASE,0x10000)
uc.mem_write(BASE+0x2960,b'\xc3') # observe sound bank; the only replaced callee
uc.mem_map(BASE+0x190000,0x10000)
uc.mem_write(BASE+0x190000,at(0x190000,0x10000))
uc.mem_map(MANAGER,0x10000);uc.mem_map(STACK,0x10000)
calls,visited = [],[]
def observe(uc,address,size,data):
    visited.append(address-BASE)
    if address == BASE+0x2960:
        calls.append(dict(bank=uc.reg_read(UC_X86_REG_R9),x=uc.reg_read(UC_X86_REG_RDX),y=uc.reg_read(UC_X86_REG_R8)))
    if address == BASE+0x1929d2: uc.emu_stop() # before original epilogue, whose saved stack is outside this tail
uc.hook_add(UC_HOOK_CODE,observe)
def run(type,voice,bpl=0,special=0,crew=1,health=100,start=0x19376c):
    calls.clear();visited.clear()
    uc.mem_write(MANAGER,bytes(0x10000));uc.mem_write(STACK,bytes(0x10000))
    offset=ID*0x490
    for field,fmt,value in [(0x6e6,'h',type),(0x9dc,'I',voice),(0x984,'B',special),
                            (0xa0c,'h',crew),(0xa20,'I',health),(0x71c,'h',17),(0x71e,'h',23)]:
        uc.mem_write(MANAGER+offset+field,struct.pack('<'+fmt,value))
    rsp=STACK+0x8000
    uc.mem_write(rsp+0x28,struct.pack('<Q',ID))
    sentinel=0x0123456789abcd00|bpl
    for reg,value in [(UC_X86_REG_RSI,offset),(UC_X86_REG_R9,MANAGER),(UC_X86_REG_R15,BASE),
                      (UC_X86_REG_RBP,sentinel),(UC_X86_REG_RSP,rsp),(UC_X86_REG_RDI,1),
                      (UC_X86_REG_RDX,2),(UC_X86_REG_RBX,0)]:uc.reg_write(reg,value)
    before=bytes(uc.mem_read(MANAGER,0x10000))
    uc.emu_start(BASE+start,BASE+0x193988,count=500)
    assert visited[-1]==0x1929d2, f'Native tail failed to return: {visited[-1]:x}'
    assert bytes(uc.mem_read(MANAGER,0x10000))==before, 'Audio tail wrote game state'
    assert uc.reg_read(UC_X86_REG_RBP)==sentinel, 'Upper RBP bits changed'
    return list(calls)

expected=[120,155,156,157,246,247,248,249]
results=[]
wood={39,40,41,58,59,61,77}
for type in range(1,91):
    for voice in range(8):
        native=run(type,voice)
        assert [c['bank'] for c in native]==([] if type==55 else [115 if type in wood else 155 if type==60 else expected[voice]]), (type,voice,native)
        if native: assert native[0]['x']==17 and native[0]['y']==23
        filtered=run(type,voice,bpl=0 if type in wood or type==55 else 1)
        assert (filtered==native if type in wood or type==55 else filtered==[]), (type,voice,filtered)
        results.append(dict(type=type,voice=voice,native_banks=[c['bank'] for c in native],suppressed=type not in wood and type!=55))
assert run(60,0,crew=0)==[]
assert run(60,0,crew=-1)==[]
assert run(27,0,health=100,start=0x1932dd)[0]['bank']==120 # actual HP>0 branch into pain tail
assert 0x1932dd in visited and 0x19376c in visited
# The special-hit flag uses a different native reaction and is excluded by the production policy.
assert run(27,0,special=1)[0]['bank'] not in expected
# A pre-existing BPL skip must remain silent, regardless of the private rate.
assert run(27,0,bpl=1)==[]
out=ROOT/'out/ranged_native_audit.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(dict(native_sha256=hashlib.sha256(raw).hexdigest(),
    native_start='0x19376c',cases=len(results),results=results,
    proof='Executed native instructions; observed SFX calls, target coordinates, BPL skip, no unit-state writes, preserved upper RBP; live attachment/listening pending.'),indent=2)+'\n')
print(f'PASS: {len(results)} actual native projectile audio cases; all eight hurt banks; siege impacts retained; BPL skips pain only; no game-state writes.')
