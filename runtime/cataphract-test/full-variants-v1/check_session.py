"""Read-only full-appearance native log gate. Hook readiness is not drawn art."""
from pathlib import Path
import argparse, collections, hashlib, json, re

def assess(text,mode):
    missing=[]
    for name,token in {'load':'[CAT_TEST] loaded version=0.2.0 dependency-contract=accepted','identity hooks':'[CAT_VARIANTS] identity notifications installed; separate-save-key=ByzantineCataphractTest.Appearance.v1','route':'[CAT_TEST] art-route-ready'}.items():
        if token not in text: missing.append(name)
    errors=[line for line in text.splitlines() if ('[CAT_TEST]' in line or '[CAT_VARIANTS]' in line) and any(s in line for s in ['startup refused','presentation disabled','restoration failed','cleanup retained','appearance data rejected','enrollment refused'])]
    if re.search(r'writer=CataphractVariants.*corrupt=True',text): errors.append('Appearance state is corrupt')
    enrolled={int(g):(int(o),c,w,a,f,int(s),int(e),int(n)) for g,o,c,w,a,f,s,e,n in re.findall(r'identity=successful-saved-Add global=(\d+) owner=(\d+) coat=(\w+) weapon=(\w+) armor=(\w+) finish=(\w+) shield=(\d+) epoch=(\d+) sequence=(\d+)',text)}
    profiles={int(g):(look,bank) for g,look,bank in re.findall(r'effective-profile writer=CataphractVariants global=(\d+) palette=\d+ appearance=([^ ]+) bank=(\w+) slot=\d+ composed=true',text)}
    visible={int(g) for g in re.findall(r'observed-outcome writer=CataphractTest global=(\d+) observation=post-camera-assignment match=True composed=True',text)}
    if re.search(r'observed-outcome writer=CataphractTest.*match=False',text): errors.append('Post-camera assignment mismatch')
    if mode!='startup':
        for weapon in ['Mace','Lance']:
            candidates=[g for g,v in enrolled.items() if v[2]==weapon and g in visible and g in profiles and profiles[g][1].startswith(weapon.lower()+'_')]
            if not candidates: missing.append(weapon+' newly enrolled and composed post-camera assignment')
    if mode=='cycle':
        groups=collections.defaultdict(list)
        for global_id,row in enrolled.items(): groups[(row[6],row[0])].append((row[7],global_id,row))
        valid=[]
        for key,rows in groups.items():
            rows.sort();looks=[v[2] for v in rows]
            if len(rows)!=84 or [v[0] for v in rows]!=list(range(1,85)): continue
            coats=collections.Counter(v[1] for v in looks);weapons=collections.Counter(v[2] for v in looks)
            if len(coats)!=6 or set(coats.values())!={14} or weapons!={'Mace':42,'Lance':42} or sum(v[4]=='FireGilded' for v in looks)!=12: continue
            pairs=collections.defaultdict(list)
            for row in looks: pairs[(row[1],row[2])].append(row[4])
            if len(pairs)!=12 or any(v.count('FireGilded')!=1 or v.count('Steel')!=6 for v in pairs.values()): continue
            if any(len({v[1] for v in looks[i:i+6]})!=6 for i in range(0,84,6)): continue
            if any(len({v[2] for v in looks[i:i+2]})!=2 or len({v[3] for v in looks[i:i+2]})!=2 for i in range(0,84,2)): continue
            if any(sum(v[4]=='FireGilded' for v in looks[i:i+7])!=1 for i in range(0,84,7)): continue
            if any(len({v[5] for v in looks[i:i+23]})!=min(23,84-i) for i in range(0,84,23)): continue
            valid.append(key)
        if not valid: missing.append('one actual complete same-owner 84-recruit balanced cycle')
    if mode=='persistence':
        serialized={(count,digest) for count,digest in re.findall(r'appearance-serialize epoch=\d+ count=(\d+) pending=0 sha256=([0-9a-f]{64})',text) if int(count)>0}
        loaded=set(re.findall(r'appearance-load epoch=\d+ count=(\d+) sha256=([0-9a-f]{64})',text))
        if not serialized.intersection(loaded): missing.append('nonempty exact serialized payload loaded back')
    return {'passed':not missing and not errors,'mode':mode,'missing':missing,'errors':errors,'enrolled':len(enrolled),'composed_globals':sorted(profiles),'post_camera_composed_globals':sorted(visible),'limits':'Logs establish only their sampled native paths. No pixel/feel/input/audio acceptance; serialization callback alone is not a successful native save. Ordinary-unit exclusion/owner changes and unsampled actions still need explicit native evidence.'}

def tests():
    base='\n'.join(['[CAT_TEST] loaded version=0.2.0 dependency-contract=accepted','[CAT_VARIANTS] identity notifications installed; separate-save-key=ByzantineCataphractTest.Appearance.v1','[CAT_TEST] art-route-ready'])
    assert assess(base,'startup')['passed']
    assert not assess(base.replace('0.2.0','0.1.0'),'startup')['passed']
    assert not assess(base,'placements')['passed']
    text=base
    for n,weapon in enumerate(['Mace','Lance'],1):
        text+=f'\n[BZSTAT] profile writer=CataphractVariants identity=successful-saved-Add global={n} owner=1 coat=Black weapon={weapon} armor=Scale finish=Steel shield=10 epoch=1 sequence={n}\n[BZSTAT] effective-profile writer=CataphractVariants global={n} palette=1 appearance=1/1/0/10/1 bank={weapon.lower()}_rest slot=0 composed=true\n[BZSTAT] observed-outcome writer=CataphractTest global={n} observation=post-camera-assignment match=True composed=True'
    assert assess(text,'placements')['passed']
    assert not assess(text.replace('composed=True','composed=False'),'placements')['passed']
    assert not assess(text+'\n[CAT_VARIANTS] enrollment refused','placements')['passed']
    assert not assess(text,'cycle')['passed']
    assert not assess(text,'persistence')['passed']
    signed=text+'\n[CAT_VARIANTS] appearance-serialize epoch=1 count=2 pending=0 sha256='+'a'*64+'\n[CAT_VARIANTS] appearance-load epoch=2 count=2 sha256='+'a'*64
    assert assess(signed,'persistence')['passed']
    assert not assess(signed.replace('pending=0','pending=1'),'persistence')['passed']
    print('PASS10 finite synthetic log-gate controls; no native success inferred.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--log');p.add_argument('--out');p.add_argument('--require',choices=['startup','placements','cycle','persistence'],default='placements');p.add_argument('--test',action='store_true');a=p.parse_args()
    if a.test: tests()
    else:
        if not a.log or not a.out: p.error('--log and --out required')
        source=Path(a.log);result=assess(source.read_text(encoding='utf8',errors='replace'),a.require);result.update(log=str(source.resolve()),log_sha256=hashlib.sha256(source.read_bytes()).hexdigest());Path(a.out).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
