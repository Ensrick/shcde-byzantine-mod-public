"""Execute the pinned native selected-unit function to test packed tile-link/flag semantics offline."""
from pathlib import Path
import hashlib
import os
import struct
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'.deps/combat-audio-audit'))
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
GAME=Path(os.environ.get('SHCDE_GAME_DIR',r'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'))
raw=(GAME/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
BASE,MANAGER,STACK,STOP=0x180000000,0x30000000,0x40000000,0x50000000
uc=Uc(UC_ARCH_X86,UC_MODE_64)
for p,size in [(BASE+0x18d000,0x1000),(BASE+0x1a6000,0x1000),(BASE+0x338000,0x1000),
               (BASE+0x930000,0x1000),(BASE+0x88e3000,0x1000),(MANAGER,0x10000),(STACK,0x10000),(STOP,0x1000)]:uc.mem_map(p,size)
uc.mem_write(BASE+0x18d000,raw[0x18d000-0xc00:0x18d000-0xc00+0x1000])
uc.mem_write(BASE+0x1a64d0,b'\xc3') # only security-cookie helper; no unit-selection logic replaced
uc.mem_write(BASE+0x88e3d70,struct.pack('<I',1))
def observe(uc,address,size,data):
    if address==STOP:uc.emu_stop()
uc.hook_add(UC_HOOK_CODE,observe)
def run(link,flag,hover,owner):
    uc.mem_write(MANAGER,bytes(0x10000));uc.mem_write(STACK,bytes(0x10000))
    uc.mem_write(MANAGER,struct.pack('<I',2))
    for offset,fmt,value in [(0x6e4,'H',2),(0x6e6,'H',27),(0x6ee,'H',owner),
                             (0x68c,'H',hover),(0x8f8,'I',(link<<16)|flag)]:
        uc.mem_write(MANAGER+0x490+offset,struct.pack('<'+fmt,value))
    before=bytes(uc.mem_read(MANAGER,0x10000));rsp=STACK+0x8008
    uc.mem_write(rsp,struct.pack('<Q',STOP))
    for reg,value in [(UC_X86_REG_RCX,MANAGER),(UC_X86_REG_RDX,1),(UC_X86_REG_RSP,rsp)]:uc.reg_write(reg,value)
    uc.emu_start(BASE+0x18d460,STOP+1,count=500)
    assert uc.reg_read(UC_X86_REG_RIP)==STOP
    result=uc.reg_read(UC_X86_REG_RAX)&0xffffffff
    assert bytes(uc.mem_read(MANAGER,0x10000))==before
    return result
cases=0
for link in [0,1,17,99,65535]:
    for flag in [0,1,65535]:
        for hover in [0,1]:
            for owner in [1,2]:
                expected=1 if flag==0 and hover!=0 and owner==1 else 0xffffffff
                assert run(link,flag,hover,owner)==expected,(link,flag,hover,owner)
                cases+=1
print(f'PASS: {cases} actual native selector cases; high-word tile links do not invalidate selection; low-word flags, hover and ownership do; no unit-state writes.')
