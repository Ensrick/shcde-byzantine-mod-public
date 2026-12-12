"""Offline PE fingerprint and hook signature audit; never writes a game process."""
from pathlib import Path
import struct,json,hashlib,re
HERE=Path(__file__).resolve().parent
binary=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')
data=binary.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0]
count=struct.unpack_from('<H',data,pe+6)[0];opt=struct.unpack_from('<H',data,pe+20)[0]
sections=[]
for i in range(count):
    p=pe+24+opt+40*i
    size,rva,raw_size,raw=struct.unpack_from('<IIII',data,p+8)
    sections.append((data[p:p+8].rstrip(b'\0').decode(),rva,size,raw,raw_size))
def read(rva,length):
    for _,v,size,raw,raw_size in sections:
        if v<=rva<v+max(size,raw_size):return data[raw+rva-v:raw+rva-v+length]
    raise ValueError(hex(rva))
pdata=next(s for s in sections if s[0]=='.pdata')
functions=[struct.unpack_from('<III',data,p) for p in range(pdata[3],pdata[3]+pdata[4]-11,12)]
OUT=HERE/'_native';OUT.mkdir(exist_ok=True)
assert hashlib.sha256(data).hexdigest().upper()=='FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2'
result={'binary':str(binary),'sha256':hashlib.sha256(data).hexdigest(),'functions':{}}
for name,rva in [('armorer_update',0x13cf30),('building_work_control',0xb6240),('output_quantity',0x18d940),('deposit_event',0x19d030),('armory_finder',0xb9aa0),('armory_capacity',0xc6ea0),('armory_free_space',0xc6fc0)]:
    entry=next((f for f in functions if f[0]<=rva<f[1]),None)
    if entry is None:
        result['functions'][name]={'start_rva':hex(rva),'unwind_entry':None,'first_16_bytes':read(rva,16).hex()}
        continue
    result['functions'][name]={'start_rva':hex(entry[0]),'end_rva':hex(entry[1]),
        'sha256':hashlib.sha256(read(entry[0],entry[1]-entry[0])).hexdigest()}
result['speed_table']={'rva':'0x3230c0','armorer_type':20,'armorer_base_speed':struct.unpack('<i',read(0x3230c0+20*4,4))[0],
 'pikeman_control_speed':struct.unpack('<i',read(0x3230c0+25*4,4))[0]}
site=0x13da12
assert read(site,1)==b'\xe8'
target=site+5+struct.unpack('<i',read(site+1,4))[0]
assert target==0xb6100
result['verified_deposit_call']={'call_rva':hex(site),'target_rva':hex(target),'opcode':read(site,5).hex(),
 'later_context_hook_rva':'0x13da1e','later_context_bytes':read(0x13da1e,16).hex()}
signatures={
 'pickup_iron':'48 69 C8 ?? ?? ?? ?? B8 ?? ?? ?? ?? 89 74 24 ?? C7 44 24',
 'dropoff_iron':'48 69 C8 ?? ?? ?? ?? 66 42 89 AC 29 ?? ?? ?? ?? 66 42 89 AC 29',
 'store_produce':'41 BA ?? ?? ?? ?? 48 69 C8 ?? ?? ?? ?? 66 46 89 94 29',
 'produce':'45 8B C7 48 69 C8 ?? ?? ?? ?? 42 0F BF 94 29 ?? ?? ?? ?? 48 8B CB',
 'dropoff_produce':'44 8B C6 48 69 C8 ?? ?? ?? ?? 4A 0F BF 94 29',
 'pickup_produce':'45 33 C0 48 69 C8 ?? ?? ?? ?? 42 0F BF 94 29 ?? ?? ?? ?? 48 8B CB'}
result['extender_context_hooks']={}
for name,sig in signatures.items():
    pattern=b''.join(b'.' if part=='??' else re.escape(bytes([int(part,16)])) for part in sig.split())
    hits=list(re.finditer(pattern,data,re.DOTALL));rvas=[]
    for hit in hits:
        for _,v,size,raw,raw_size in sections:
            if raw<=hit.start()<raw+raw_size:rvas.append(hit.start()-raw+v);break
    assert len(rvas)==1,(name,rvas)
    assert 0x13cf30<=rvas[0]<0x13e0a5
    result['extender_context_hooks'][name]={'signature':sig,'matches':len(rvas),'rva':hex(rvas[0])}
(HERE/'native_code_receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result['speed_table']))
print('Native function evidence written; DLL fingerprint matched.')
