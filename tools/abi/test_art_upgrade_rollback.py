"""Real installer/rollback filesystem regression; only external process/build/ABI boundaries stubbed.
No live game writes. The real whole-install ABI must separately pass at deployment.
"""
import contextlib,io,json,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import install_abi_migration as inst
import rollback_abi_migration as rb

def setup(root):
    game=root/'game';backup=game/'BepInEx/plugins_archive/fixture';bundle=root/'bundle';bundle.mkdir()
    old={'BepInEx/plugins/A/art.png':b'old art','BepInEx/plugins/A/A.dll':b'old assembly'}
    new={**{k:b'new '+v for k,v in old.items()},'BepInEx/plugins/A/extra.png':b'new extra'}
    entries=[]
    for rel,value in new.items():
        target=game/rel;target.parent.mkdir(parents=True,exist_ok=True)
        if rel in old:target.write_bytes(old[rel])
        src=bundle/target.name;src.write_bytes(value)
        row={'target':rel,'sha256':inst.sha(src),'sourceCommit':'fixture','version':'1.1'}
        if rel in old:row['replaces']=inst.sha(target)
        entries.append({'source':src,'target':target,'row':row})
    config=game/'BepInEx/config/protected.cfg';config.parent.mkdir(parents=True);config.write_bytes(b'keep')
    dependency=game/'BepInEx/plugins/000shcdese/SHCDESE.dll';dependency.parent.mkdir();dependency.write_bytes(b'fixture dependency hash boundary')
    plan=[{'target':e['row']['target'],'version':{'after':'1.1'}} for e in entries]
    return game,backup,entries,plan,old,new,config

for m in (inst,rb):
    m.game_closed=lambda:None;m.no_other_installer=lambda:None
    m.run=lambda *a,**k:SimpleNamespace(returncode=0,stdout='PASS fixture ABI boundary',stderr='')
    m.broken_set=lambda *a,**k:set()
rb.tools_commit=lambda:'fixture';rb.built=lambda tool:Path('fixture-AbiCheck.dll')
passed=[]
with tempfile.TemporaryDirectory(prefix='art-upgrade-rollback-') as folder:
    for case in ('roundtrip','abi_refusal','final_abi_refusal','changed_target','bad_backup','legacy_unhashed','dry_run','lock_refusal','late_install_drift'):
        root=Path(folder)/case;root.mkdir();game,backup,entries,plan,old,new,config=setup(root)
        a=SimpleNamespace(receipt_dir=str(root/'receipts'))
        if case=='late_install_drift':
            real_inventory=inst.inventory
            def inject(g,skip):
                result=real_inventory(g,skip);entries[0]['target'].write_bytes(b'external replacement');return result
            inst.inventory=inject
            try:
                with contextlib.redirect_stdout(io.StringIO()):inst.install(a,game,[],entries,plan,'fixture',backup,'fixture',Path('abi'))
            except SystemExit as e:assert 'changed before write' in str(e)
            else:raise AssertionError('late drift not refused')
            finally:inst.inventory=real_inventory
            assert entries[0]['target'].read_bytes()==b'external replacement'
            assert entries[1]['target'].read_bytes()==old[entries[1]['row']['target']]
            assert not entries[2]['target'].exists();passed.append(case);continue
        with contextlib.redirect_stdout(io.StringIO()):inst.install(a,game,[],entries,plan,'fixture',backup,'fixture',Path('abi'))
        receipt=root/'receipts/fixture.json';rec=json.loads(receipt.read_text())
        for entry in rec['newFiles']:assert entry['inputSha256']==next(e['row'].get('replaces') for e in entries if e['row']['target']==entry['target'])
        assert config.read_bytes()==b'keep'
        if case=='changed_target':entries[0]['target'].write_bytes(b'external replacement')
        if case=='bad_backup':(backup/entries[0]['row']['target']).write_bytes(b'bad backup')
        if case=='legacy_unhashed':
            for entry in rec['newFiles']:entry.pop('inputSha256')
            receipt.write_text(json.dumps(rec))
        if case=='abi_refusal':rb.broken_set=lambda *a,**k:{'fixture incompatible plugin'}
        if case=='final_abi_refusal':rb.run=lambda *a,**k:SimpleNamespace(returncode=2,stdout='FAIL fixture',stderr='')
        token=None
        if case=='lock_refusal':token=rb.install_lock.acquire(str(game),'fixture owner','hold')
        sys.argv=['rollback','--receipt',str(receipt)]+(['--dry-run'] if case=='dry_run' else [])
        refused=case in ('abi_refusal','final_abi_refusal','changed_target','bad_backup','legacy_unhashed','lock_refusal')
        try:
            with contextlib.redirect_stdout(io.StringIO()):rb.main()
        except SystemExit:
            assert refused,case
        else:assert not refused,case
        finally:
            if token:rb.install_lock.release(str(game),token)
            rb.broken_set=lambda *a,**k:set();rb.run=lambda *a,**k:SimpleNamespace(returncode=0,stdout='PASS fixture ABI boundary',stderr='')
        if case=='roundtrip':
            for rel,data in old.items():assert (game/rel).read_bytes()==data
            assert not entries[2]['target'].exists()
        else:
            for rel,data in new.items():
                expected=b'external replacement' if case=='changed_target' and rel==entries[0]['row']['target'] else data
                assert (game/rel).read_bytes()==expected,(case,rel)
        assert config.read_bytes()==b'keep';passed.append(case)
result={'passed':len(passed),'cases':passed,'boundary':'Actual production install() and rollback main(), filesystem copies, hashes, receipts, protected inventory and shared lock. Running-game/other-installer queries, committed-tool/build and native ABI external processes explicitly stubbed; no live-game writes or live ABI claim.'}
print(json.dumps(result,indent=2))
