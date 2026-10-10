"""Actual file transaction, with only game-process/ABI/currency/tool guards stubbed."""
import argparse, importlib.util, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('transaction',Path(__file__).with_name('transaction.py'))
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
class Guard:
    def game_closed(self): pass
    def no_other_installer(self): pass
class Lock:
    def acquire(self,*a): return 'fixture-token'
    def release(self,*a): return True
    def journal(self,*a): pass
class Tests(unittest.TestCase):
    def fixture(self,root):
        game=root/'game'; stage=root/'stage';stage.mkdir(); rows={}
        for n,rel in enumerate(sorted(t.OWNED)):
            p=game/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(('old'+str(n)).encode())
            row={'before':t.sha(p),'operation':'archive' if rel in t.ARCHIVES else 'config' if rel==t.CONFIG else 'upgrade','after':None}
            if rel not in t.ARCHIVES:
                candidate=stage/('ByzantineCombatAudio.cfg' if rel==t.CONFIG else Path(rel).name)
                candidate.write_bytes(('new'+str(n)).encode());row['after']=t.sha(candidate)
            rows[rel]=row
        voice=game/'BepInEx/plugins/ByzantineUnits/SentinelVoices.dat';voice.write_bytes(b'protected dialogue')
        before=t.inventory(game);plan={'sourceCommit':'fixture','files':rows,'protected':{voice.relative_to(game).as_posix():t.sha(voice)},'sourceFiles':{},'baselineLogSHA256':'fixture','candidateABI':'PASS: fixture ABI boundary','dependencyCurrency':{'installedSha256':'same'}}
        (stage/'plan.json').write_text(json.dumps(plan))
        for name in t.UPGRADES.values():(stage/(name+'-scope.json')).write_text('{}')
        args=argparse.Namespace(plan=str(stage/'plan.json'),receipt=str(root/'receipt.json'),dry_run=False)
        return game,stage,args,before
    def guards(self):
        return (patch.object(t,'require_tools'),patch.object(t,'modules',return_value=(Guard(),Lock())),patch.object(t,'verify_artifacts'),patch.object(t,'currency',return_value={'installedSha256':'same'}),patch.object(t,'abi',return_value='PASS: fixture ABI boundary'))
    def test_actual_seven_file_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game,stage,args,before=self.fixture(root)
            with self.guards()[0],self.guards()[1],self.guards()[2],self.guards()[3],self.guards()[4]:t.install(args,root,game)
            after=t.inventory(game)
            self.assertEqual({k:v for k,v in before.items() if k not in t.OWNED},{k:v for k,v in after.items() if k not in t.OWNED})
            self.assertTrue(all(not (game/rel).exists() for rel in t.ARCHIVES))
            receipt=json.loads(Path(args.receipt).read_text());self.assertEqual(receipt['hurtPercent'],10)
            args.dry_run=True
            with self.guards()[0],self.guards()[1]:t.rollback(args,root,game)
    def test_failed_replacement_restores_originals(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game,stage,args,before=self.fixture(root);original=t.shutil.copy2
            def fail(src,dst,*a,**kw):
                if Path(src)==stage/'ByzantineCombatAudio.cfg':
                    Path(dst).write_bytes(b'partial write')
                    raise OSError('injected config write failure')
                return original(src,dst,*a,**kw)
            with self.guards()[0],self.guards()[1],self.guards()[2],self.guards()[3],self.guards()[4],patch.object(t.shutil,'copy2',side_effect=fail):
                with self.assertRaisesRegex(OSError,'injected'):t.install(args,root,game)
            self.assertEqual(before,t.inventory(game))
    def test_running_game_refuses_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);game,stage,args,before=self.fixture(root)
            guard=Guard();guard.game_closed=lambda:(_ for _ in ()).throw(RuntimeError('running game'))
            with patch.object(t,'require_tools'),patch.object(t,'modules',return_value=(guard,Lock())):
                with self.assertRaisesRegex(RuntimeError,'running game'):t.install(args,root,game)
            self.assertEqual(before,t.inventory(game))
    def test_config_preserves_hurt_and_other_bytes(self):
        raw=b'[Audio]\r\nBowCustomRotation = true\r\nSwordImpactCustomPercent = 50\r\nNonfatalMeleeHurtPercent = 10\r\nUnrelated = value\r\n'
        result=t.config_bytes(raw)
        self.assertEqual(result,raw.replace(b'Rotation = true',b'Rotation = false').replace(b'Percent = 50',b'Percent = 0'))
        with self.assertRaises(RuntimeError):t.config_bytes(raw.replace(b'HurtPercent = 10',b'HurtPercent = 25'))
    def test_traversal_refuses(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):t.within(Path(d),'../outside')
    def test_committed_text_and_archive_eol_are_bound_separately(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.cs';p.write_bytes(b'line1\r\nline2\r\n')
            with patch.object(t.subprocess,'check_output',return_value=b'line1\nline2\n'):
                result=t.source_binding(Path(d),'ref','fixture.cs',p)
                self.assertNotEqual(result['blobSHA256'],result['exportSHA256'])
                p.write_bytes(b'line1\r\nforeign change\r\n')
                with self.assertRaisesRegex(RuntimeError,'differs'):t.source_binding(Path(d),'ref','fixture.cs',p)
if __name__=='__main__':unittest.main()
