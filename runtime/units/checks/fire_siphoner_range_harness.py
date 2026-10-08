"""Pinned native approach caller/ready-range branches in isolated Unicorn memory.

Managed search/ready callbacks and pathfinding outcome are simulated explicitly.
This checks the REAL native caller preserves walking state101 and does not
replace the player's target order, and the hardcoded range comparison accepts
the overridden radius. It does not prove a live hook or map path is traversable.
"""
import argparse,hashlib,json,pathlib,struct
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *

def run(dll,output):
    raw=dll.read_bytes();assert hashlib.sha256(raw).hexdigest()=='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
    pe=struct.unpack_from('<I',raw,60)[0];n=struct.unpack_from('<H',raw,pe+6)[0];opt=struct.unpack_from('<H',raw,pe+20)[0]
    sections=[struct.unpack_from('<III',raw,pe+24+opt+i*40+12) for i in range(n)]
    def at(rva,size):
        for va,length,off in sections:
            if va<=rva<va+length:return raw[off+rva-va:off+rva-va+size]
        raise ValueError(rva)
    base=0x180000000;manager=0x20000000;unit=manager+0x490;rows=[]
    def machine():
        e=Uc(UC_ARCH_X86,UC_MODE_64);e.mem_map(base+0x170000,0x2000);e.mem_write(base+0x170000,at(0x170000,0x2000))
        e.mem_map(base+0x18e000,0x2000);e.mem_write(base+0x18e9a0,b'\xc3')
        e.mem_map(base+0x930000,0x1000);e.mem_write(base+0x9302c4,struct.pack('<I',1))
        e.mem_map(manager,0x10000);e.mem_map(0x40000000,0x10000);e.reg_write(UC_X86_REG_RSP,0x40008000)
        e.reg_write(UC_X86_REG_R12,manager);e.reg_write(UC_X86_REG_RBX,1);e.reg_write(UC_X86_REG_ESI,0)
        e.mem_write(unit+0x9f4,struct.pack('<HHI',4,2,777));e.mem_write(unit+0x918,struct.pack('<H',0))
        return e
    for label,start,end in [('idle',0x170751,0x171b62),('firing',0x171457,0x17154b)]:
        for planned,walking in [(1,True),(0,False)]:
            e=machine()
            def callback(emu,address,size,_):
                if address==base+0x18e9a0:
                    assert emu.reg_read(UC_X86_REG_RCX)==manager and emu.reg_read(UC_X86_REG_EDX)==1
                    if walking:emu.mem_write(unit+0x918,struct.pack('<H',101))
                    emu.reg_write(UC_X86_REG_EAX,planned)
                if address==base+end:emu.emu_stop()
            e.hook_add(UC_HOOK_CODE,callback);e.emu_start(base+start,base+end,count=80)
            state=struct.unpack('<H',e.mem_read(unit+0x918,2))[0]
            assert state==(101 if walking else (8 if label=='idle' else 0)),state
            assert bytes(e.mem_read(unit+0x9f4,8))==struct.pack('<HHI',4,2,777)
            rows.append(dict(case=label,planned=planned,state=state,attack_order_preserved=True))
    for native_radius in [True,False]:
        e=machine();e.reg_write(UC_X86_REG_RDI,0x490);e.reg_write(UC_X86_REG_R10,0)
        e.mem_write(unit+0x71c,struct.pack('<HH',100,100));e.reg_write(UC_X86_REG_R8,108);e.reg_write(UC_X86_REG_EDX,100)
        reached=[]
        def callback(emu,address,size,_):
            if address==base+0x171049 and not native_radius:emu.reg_write(UC_X86_REG_EAX,7)
            if address in [base+0x171066,base+0x171099]:reached.append(address-base);emu.emu_stop()
        e.hook_add(UC_HOOK_CODE,callback);e.emu_start(base+0x17103a,base+0x1710a7,count=40)
        assert reached==[0x171099 if native_radius else 0x171066],reached
        rows.append(dict(case='eight-tile target ready gate',radius=11 if native_radius else 7,accepted=native_radius))
    result=dict(native_sha256=hashlib.sha256(raw).hexdigest(),cases=len(rows),results=rows,
        limits='Managed callbacks/pathfinding success simulated; actual native caller/branch code executed; no process or game input.')
    output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dll',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();run(a.dll,a.output)
