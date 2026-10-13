import re,sys,glob,os
pat=re.compile(sys.argv[2])
for f in sorted(glob.glob(sys.argv[1])):
    typ=meth=''; pending=None
    out=[]
    for line in open(f,encoding='utf-8',errors='replace'):
        s=line.strip()
        m=re.match(r'\.class .*?([\w.<>`$-]+)$',s)
        if s.startswith('.class'):
            typ=s.split()[-1]
        if s.startswith('.method'):
            pending=s
            continue
        if pending is not None:
            if '(' in s or s.startswith('{'):
                nm=re.search(r'([\w.<>$`|-]+)\s*\(',pending+' '+s)
                meth=nm.group(1) if nm else pending
                pending=None
        if pat.search(s):
            out.append(f"  {typ}::{meth}  {s}")
    if out:
        print(os.path.basename(f)); print('\n'.join(out))
