import json,hashlib,subprocess,sys
repo=r'C:/Users/danjo/source/repos/shcde-byzantine-mod'
d=json.load(open(repo+'/runtime/preview/out/spear_audio_r4/validation.json',encoding='utf-8'))
cs=d['candidateSources']
for commit in sys.argv[1:]:
    same=diff=missing=0; dl=[]
    for name,h in cs.items():
        try:
            b=subprocess.run(['git','-C',repo,'show',f'{commit}:runtime/preview/src/{name}'],capture_output=True,check=True).stdout
        except subprocess.CalledProcessError:
            missing+=1; dl.append('MISSING '+name); continue
        # try both raw and crlf normalised
        hs={hashlib.sha256(b).hexdigest().upper(), hashlib.sha256(b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')).hexdigest().upper(), hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest().upper()}
        if h.upper() in hs: same+=1
        else: diff+=1; dl.append('DIFF '+name)
    # files in commit not in candidate
    ls=subprocess.run(['git','-C',repo,'ls-tree','--name-only',f'{commit}:runtime/preview/src/'],capture_output=True,text=True).stdout.split()
    extra=[x for x in ls if x not in cs]
    print(commit,'same',same,'diff',diff,'missing',missing,'extra_in_commit',extra, dl[:10])
