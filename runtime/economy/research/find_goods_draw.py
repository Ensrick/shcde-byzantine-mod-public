from audit_visuals import read,funcs,cs,HERE
import struct
rows=[]
for start,end,_ in funcs:
 if not (0x1000<=start<0x250000) or end-start>200000:continue
 code=read(start,end-start)
 # Building array base is 0x64CCC0C. Leather and metal offsets are 17C/180.
 if b'\x2c\x03\x00\x00' in code and b'\x1c\x00\x00\x00' in code:
  ins=list(cs.disasm(code,start));name=f'goods_ref_{start:06x}.asm'
  (HERE/name).write_text('\n'.join(f'{i.address:08X} {i.mnemonic:<8} {i.op_str}' for i in ins))
  rows.append((hex(start),hex(end),name))
print(rows)
