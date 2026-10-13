import json,hashlib,sys,subprocess,os
recpt=sys.argv[1]; key=sys.argv[2]
d=json.load(open(recpt,encoding='utf-8'))
repo=r'C:\Users\danjo\source\repos\shcde-byzantine-mod'
for e in d[key]:
    p=e['path']
    try: h=hashlib.sha256(open(p,'rb').read()).hexdigest()
    except Exception as ex: h='MISSING'
    rel=p.split('shcde-byzantine-mod'+os.sep)[-1].replace(os.sep,'/')
    # head blob
    try:
        b=subprocess.run(['git','-C',repo,'show','HEAD:'+rel],capture_output=True).stdout
        hh=hashlib.sha256(b).hexdigest() if b else 'NOT-IN-HEAD'
    except Exception: hh='?'
    print(e['sha256'][:12],'wt',h[:12],'MATCH' if h==e['sha256'] else 'DIFF','head',hh[:12],'MATCH' if hh==e['sha256'] else 'DIFF',rel)
