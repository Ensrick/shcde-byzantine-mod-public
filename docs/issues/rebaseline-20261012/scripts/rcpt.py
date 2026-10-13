import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
flt=sys.argv[2] if len(sys.argv)>2 else ''
def show(o,p=''):
    if isinstance(o,dict):
        for k,v in o.items(): show(v,p+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): show(v,p+'[%d]'%i)
    else:
        s=str(o)
        if not flt or flt.lower() in (p+s).lower(): print(p,':',s[:400])
show(d)
