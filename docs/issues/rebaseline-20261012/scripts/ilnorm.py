import re,sys
src=open(sys.argv[1],encoding='utf-8',errors='replace').read().splitlines()
out=[]
for l in src:
    s=l.rstrip()
    st=s.strip()
    if st.startswith('//'): continue
    s=re.sub(r'IL_[0-9a-f]+: ','',s)
    s=re.sub(r'\bldc\.i4\.m1\b','ldc.i4 -1',s)
    s=re.sub(r'\bldc\.i4\.([0-8])\b',r'ldc.i4 \1',s)
    s=re.sub(r'\bldc\.i4\.s\b','ldc.i4',s)
    s=re.sub(r'\b(ldarg|ldarga|starg)(\.s)?(\.\d| \S+)$',r'\1 ARG',s)
    s=re.sub(r'\b(ldloc|stloc|ldloca)\.s\b',r'\1',s)
    s=re.sub(r'\b(ldloc|stloc)\.(\d)\b',r'\1 \2',s)
    s=re.sub(r'\b(br|brtrue|brfalse|beq|bne\.un|bge|bge\.un|bgt|bgt\.un|ble|ble\.un|blt|blt\.un|leave)\.s\b',r'\1',s)
    s=re.sub(r'IL_[0-9a-f]+','L',s)
    out.append(s)
open(sys.argv[2],'w',encoding='utf-8').write('\n'.join(out))
