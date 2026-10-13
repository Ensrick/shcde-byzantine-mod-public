import re,sys
def parse(path):
    meths={}; stack=[]; cur=None; body=[]; depth=0; mdepth=None; header=[]
    lines=open(path,encoding='utf-8',errors='replace').read().splitlines()
    i=0
    classes=[]  # stack of (name, depth)
    pending_class=None; pending_method=None
    for raw in lines:
        s=raw.strip()
        if s.startswith('//') or not s: continue
        s=re.sub(r'^IL_[0-9a-f]+: ','',s)
        if s.startswith('.class'):
            pending_class=s; continue
        if pending_class is not None and not s.startswith('{'):
            pending_class+=' '+s; continue
        if s.startswith('.method'):
            pending_method=s; continue
        if pending_method is not None and not s.startswith('{'):
            pending_method+=' '+s; continue
        if s.startswith('{'):
            depth+=1
            if pending_class is not None:
                toks=pending_class.split()
                # class name is the last token before 'extends'
                name=[t for t in toks if t not in ('.class',)]
                nm=pending_class.split(' extends ')[0].split()[-1]
                classes.append((nm,depth)); pending_class=None
            elif pending_method is not None:
                m=re.search(r"([\w.<>$`'|-]+)\s*\(",pending_method)
                mname=m.group(1) if m else pending_method
                sig=re.sub(r'\s+',' ',pending_method)
                key='/'.join(c for c,_ in classes)+'::'+mname+' '+sig[sig.find('('):][:200]
                cur=key; body=[]; mdepth=depth; pending_method=None
            continue
        if s.startswith('}'):
            if cur is not None and depth==mdepth:
                meths[cur]='\n'.join(body); cur=None
            if classes and classes[-1][1]==depth: classes.pop()
            depth-=1; continue
        if cur is not None: body.append(s)
    return meths
a=parse(sys.argv[1]); b=parse(sys.argv[2])
filt=sys.argv[3] if len(sys.argv)>3 else None
ch=[k for k in a if k in b and a[k]!=b[k]]
ad=[k for k in b if k not in a]; rm=[k for k in a if k not in b]
print(f"methods A={len(a)} B={len(b)} changed={len(ch)} added={len(ad)} removed={len(rm)}")
for tag,lst in (('CHANGED',ch),('ADDED',ad),('REMOVED',rm)):
    for k in lst:
        if filt and not re.search(filt,k): continue
        print(tag,k[:220])
