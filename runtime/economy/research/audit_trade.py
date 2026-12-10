from audit_visuals import data,pe,read,funcs,cs,HERE
import struct,sys
export_rva=struct.unpack_from('<I',data,pe+24+112)[0]
directory=struct.unpack('<IIHHIIIIIII',read(export_rva,40))
nfunc,nnames,addrs,names,ordinals=directory[6:]
for i in range(nnames):
 name_rva=struct.unpack('<I',read(names+i*4,4))[0]
 name=read(name_rva,150).split(b'\0')[0].decode()
 if name=='DLL_GameAction':
  ordinal=struct.unpack('<H',read(ordinals+i*2,2))[0]
  rva=struct.unpack('<I',read(addrs+ordinal*4,4))[0]
  print(name,hex(rva))
  end=next(f[1] for f in funcs if f[0]<=rva<f[1])
  (HERE/'game_action.asm').write_text('\n'.join(f'{i.address:08X} {i.mnemonic:<8} {i.op_str}' for i in cs.disasm(read(rva,end-rva),rva)))
for arg in sys.argv[1:]:
 rva=int(arg,16);end=next((f[1] for f in funcs if f[0]<=rva<f[1]),rva+2048)
 (HERE/f'trade_{rva:x}.asm').write_text('\n'.join(f'{i.address:08X} {i.mnemonic:<8} {i.op_str}' for i in cs.disasm(read(rva,end-rva),rva)))
