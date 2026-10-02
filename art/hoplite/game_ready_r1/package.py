"""Finish and pack every frozen appearance using existing sprite pipeline code."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,argparse
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;REPO=HOP.parents[1]
PYTHON=sys.executable
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--pattern');ap.add_argument('--beard');ap.add_argument('--finalize',action='store_true');ap.add_argument('--runtime-root',type=Path,default=REPO);a=ap.parse_args()
frozen=read(HERE/'inputs.json');out=HERE/'out';package=out/'package';unit=package/'units/Hoplite';unit.mkdir(parents=True,exist_ok=True)
all_groups=list(read(HERE/'sprite_config.json')['blocks'])
for pattern in ([] if a.finalize and not a.pattern else [a.pattern] if a.pattern else frozen['patterns']):
 for beard in ([a.beard] if a.beard else frozen['beards']):
    work=out/pattern/beard; raw=work/'raw'
    for group in all_groups:
        d=read(raw/group/'frames.json');assert d['base_sha256']==frozen['patterns'][pattern]['sha256']
        expected=frozen['tracks']['body_pikeman_'+group.split('_')[0]] if group.endswith('_private') else None
        if expected:assert len(d['frames'])==expected,(pattern,beard,group,len(d['frames']))
        for r in d['frames']:
            rel='art/hoplite/actions/'+r['source']['source'];actual=(REPO/rel).resolve().relative_to(REPO).as_posix()
            assert sha(REPO/actual)==frozen['inputs'][actual]==r['source']['sha256']
            if group in ('dig','dig_private'):assert r['source'].get('dig_colour_recipe')=='r1-dimmer-shovel-and-soil'
            if group.startswith('melee_'):
                assert r['source']['reach_recipe']=='B3-with-B4-phase4-only'
                reach=r['source']['reach_source'];rel='art/hoplite/actions/'+reach['source']
                assert sha(REPO/rel)==frozen['inputs'][rel]==reach['sha256']
    unfinished=[]
    for group in all_groups:
        old=work/'frames'/group/'frames.json';current=read(raw/group/'frames.json')
        done=read(old) if old.exists() else {}
        complete=done.get('fingerprint')==current['fingerprint'] and len(done.get('frames',[]))==len(current['frames']) and done.get('finish',{}).get('body_finish') is False
        if complete:
            complete=all((old.parent/r['image']).exists() and (old.parent/r['mask']).exists() for r in done['frames'])
        if not complete:unfinished.append(group)
    if unfinished:
        subprocess.run([PYTHON,str(HERE/'finish.py'),'--raw',str(raw),'--out',str(work/'frames'),'--groups',*unfinished],check=True)
    target=unit/'variants'/f'{pattern}_{beard}';target.parent.mkdir(exist_ok=True)
    subprocess.run([PYTHON,str(REPO/'runtime/preview/tools/build_preview_assets.py'),'--unit','Hoplite','--replace',str(work/'frames'),'--max-slot','1177','--out',str(work/'packed'),'--preserve-team-colour','--sprite-scale','.9'],check=True)
    source=work/'packed/Hoplite'
    assert set(p.name for p in source.iterdir())==set(frozen['tracks'])
    for track,count in frozen['tracks'].items():assert read(source/track/'manifest.json')['frames']==count
    if target.exists():
        assert all((target/p.relative_to(source)).read_bytes()==p.read_bytes() for p in source.rglob('*') if p.is_file()),'Existing packed variant differs; keep it for review rather than replace it.'
    else:shutil.copytree(source,target)
    print('Packed appearance',pattern,beard,flush=True)
if a.finalize:
    expected=[f'{p}_{b}' for p in frozen['patterns'] for b in ('clean','black')]
    assert set(p.name for p in (unit/'variants').iterdir())==set(expected)
    for track in frozen['tracks']:
        source=unit/'variants/plain_clean'/track;target=unit/track
        if not target.exists():shutil.copytree(source,target)
    marker='hoplite_appearances/1\n'+''.join(f'{i}\t{key}\n' for i,key in enumerate(expected))
    (unit/'appearances.txt').write_bytes(marker.encode('utf-8'))
    if not (unit/'button.png').exists():
        subprocess.run([PYTHON,str(REPO/'runtime/preview/tools/make_button_icons.py'),'--units',str(package/'units')],check=True)
    inventory={p.relative_to(unit).as_posix().replace('/','\\'):sha(p) for p in sorted(unit.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
    (unit/'assets.sha256').write_bytes(''.join(f'{h}\t{p}\n' for p,h in inventory.items()).encode('utf-8'))
    runtime_root=a.runtime_root.resolve()
    dll=runtime_root/'runtime/preview/bin/Release/net481/ByzantinePreview.dll';assert dll.exists();shutil.copy2(dll,package/dll.name)
    recipes=[p for p in HERE.iterdir() if p.suffix in ('.py','.ps1','.json')]
    record={'schema':'hoplite_game_ready_receipt/1','input_freeze_sha256':sha(HERE/'inputs.json'),'appearances':14,'frames_per_appearance':sum(frozen['tracks'].values()),'total_frames':14*sum(frozen['tracks'].values()),'tracks':frozen['tracks'],'dll_sha256':sha(package/dll.name),'recipes':{str(p.relative_to(REPO)):sha(p) for p in recipes},'assets':inventory,'status':'Offline complete game-ready candidate; game launch/ladder fit and actual gameplay remain untested.'}
    runtime_sources=list((runtime_root/'runtime/preview/src').glob('*.cs'))+[runtime_root/'runtime/preview/ByzantinePreview.csproj',runtime_root/'runtime/shared/HorseCoatState.cs',runtime_root/'runtime/preview/info.json']
    record['runtime_sources']={p.relative_to(runtime_root).as_posix():sha(p) for p in runtime_sources}
    build=read(HERE/'runtime_build.json')
    assert build['dll_sha256']==sha(dll) and build['sources']==record['runtime_sources'],'Runtime changed after the recorded build; rebuild it before packaging.'
    record['runtime_build_sha256']=sha(HERE/'runtime_build.json')
    log=HERE/'runtime_checks.log';checks=log.read_text(encoding='utf-8') if log.exists() else ''
    complete=checks.rstrip().endswith('ALL CHECKS PASSED') and 'runtime SHA256: '+sha(dll).upper() in checks and 'Hoplite assets SHA256: '+sha(unit/'assets.sha256').upper() in checks and all('Hoplite/'+key+'/'+track+': complete slots and verified assets' in checks for key in expected for track in frozen['tracks'])
    record['runtime_checks']='ALL CHECKS PASSED' if complete else 'PENDING full-package runtime asset validation'
    if log.exists():record['runtime_checks_sha256']=sha(log)
    if (package/'checks.json').exists():
        decoded=read(package/'checks.json')
        assert decoded['assets_sha256']==sha(unit/'assets.sha256') and decoded['frames']==29540 and not decoded['partial'],'Decoded checks do not match this complete inventory.'
        record['decoded_atlas_checks_sha256']=sha(package/'checks.json')
    evidence=package/'evidence';evidence.mkdir(exist_ok=True)
    for name in ('inputs.json','runtime_build.json','runtime_checks.log','motion_preservation.json','shadow_cache_checks.json','installer_checks.json'):
        p=HERE/name
        if p.exists():shutil.copy2(p,evidence/name)
    cross=HOP/'shield_icon_candidate/patterns_round3'
    for name in ('audit.json','layout_checks.json','edit_contract.json'):
        shutil.copy2(cross/name,evidence/('cross_'+name))
    record['evidence']={p.relative_to(package).as_posix():sha(p) for p in evidence.iterdir() if p.is_file()}
    review=package/'review';review.mkdir(exist_ok=True)
    for p in (out/'review').iterdir():
        if p.suffix in ('.png','.gif'):shutil.copy2(p,review/p.name)
    record['review']={p.relative_to(package).as_posix():sha(p) for p in review.iterdir() if p.is_file()}
    shutil.copy2(HERE/'README.md',package/'README.md')
    (package/'receipt.json').write_bytes((json.dumps(record,indent=2)+'\n').encode('utf-8'))
    print('Final package assets:',len(inventory),'frames:',record['total_frames'],flush=True)
