"""Freeze the installed failure and approved scene inputs; never write to the game."""
import argparse, csv, hashlib, json, shutil, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
write = lambda p, value: Path(p).write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out', required=True, type=Path); args=ap.parse_args()
    root=args.out.resolve(); root.mkdir(parents=True, exist_ok=False)
    receipt=read(REPO/'runtime/units/installed.json'); game=Path(receipt['game'])
    plugin=game/'BepInEx/plugins/ByzantineUnits'; evidence=root/'failed_baseline'; evidence.mkdir()
    log=game/'BepInEx/LogOutput.log'; before=(log.stat().st_size, log.stat().st_mtime_ns)
    shutil.copy2(log,evidence/'LogOutput.log')
    for name in ('ByzantineUnits.dll','info.json'): shutil.copy2(plugin/name,evidence/name)
    shutil.copy2(REPO/'runtime/units/installed.json',evidence/'installed.json')
    shutil.copytree(plugin/'units/Vanguard',evidence/'Vanguard')
    after=(log.stat().st_size, log.stat().st_mtime_ns)
    snapshot=Path(receipt['buildFolder'])
    # Preserve all reproducible source inputs without build products or third-party binaries.
    source=root/'baseline_source'
    shutil.copytree(snapshot, source, ignore=shutil.ignore_patterns('bin','obj','*.tar'))
    source_inventory=[{'path':p.relative_to(source).as_posix(),'sha256':sha(p)}
                      for p in sorted(source.rglob('*')) if p.is_file()]
    write(root/'baseline_source_inventory.json',source_inventory)
    inventory={p.relative_to(evidence).as_posix():sha(p) for p in evidence.rglob('*') if p.is_file()}
    write(root/'failed_evidence.json',{'at':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'author_report':"Ok, well last test I didn't see your model in-game. It was the old one.",
        'installed_version':receipt['version'],'source_commit':receipt['sourceCommit'],
        'log_stable_during_collection':before==after,'files':inventory,
        'session_limit':'Latest available log preserved; exact session meant by author not asserted.'})
    specs=[
        ('walk_javelin','javelin_carry_r106/manifest_walk.json',0,'movement'),
        ('walk_sword','walk_r90/manifest.json',128,'movement'),
        ('sprint_javelin','javelin_carry_r106/manifest_sprint.json',256,'movement'),
        ('sprint_sword','sprint_guard_r92/manifest.json',384,'movement'),
        ('alert_javelin','javelin_attentive_r108/manifest.json',3552,'idle'),
        ('rest_javelin','javelin_palm_r105/manifest.json',3808,'idle'),
        ('alert_sword','sword_attentive_r121/manifest.json',4064,'idle'),
        ('rest_sword','rest_idle_r37/manifest.json',4320,'idle')]
    groups=[]
    for name, rel, first, kind in specs:
        m=read(REPO/'art/vanguard/animation_review'/rel)
        if kind=='movement': frames=m['frames']
        else: frames=[1,157]
        scene=m.get('scene'); digest=m.get('sha256')
        if name=='rest_sword':
            scene=str(REPO/'art/vanguard/animation_review/rest_idle_r37/vanguard_rest_idle_r37.blend')
            digest=m['candidate_sha256']
        assert sha(scene).lower()==digest,(name,'approved scene changed')
        samples=[frames[0]+(frames[1]-frames[0])*i/32 for i in range(32)]
        groups.append({'name':name,'scene':scene,'sha256':digest,'action':m['action'],
                       'first':first,'samples':samples,'kind':kind,'authority':rel})
    manifest=read(plugin/'units/Vanguard/body_skirmisher/manifest.json')
    write(root/'plan.json',{'output':str(root),'baseline_version':receipt['version'],
        'baseline_dll_sha256':sha(plugin/'ByzantineUnits.dll'),
        'baseline_receipt_sha256':sha(REPO/'runtime/units/installed.json'),
        'baseline_atlas_sha256':sha(plugin/'units/Vanguard/body_skirmisher/manifest.json'),
        'baseline_source':str(source),'source_inventory':str(root/'baseline_source_inventory.json'),
        'groups':groups,'max_slot':4575,'idle_updates':260,
        'scope':'Approved current-model walking, sprinting and alert/rest idles in both native kits. Preserve R122 attacks/Cheer and other unit art. Dig/climb/throw/deaths remain separately open.'})
    print('Frozen baseline',receipt['version'],'and',len(groups),'approved groups; log stable:',before==after,flush=True)

if __name__=='__main__': main()
