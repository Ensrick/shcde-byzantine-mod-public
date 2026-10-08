"""Offline transaction regressions; all writes go to disposable fake game trees.

Process/currency/source/ABI/native-probe gates are explicit test doubles here.
HurtChecks separately executes the actual installed/native filter.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
import configure_hurt as c

class FixtureGates:
    def __init__(self): self.running=False; self.outdated=False; self.fail=None
    def closed(self):
        if self.running: raise RuntimeError('Game running')
    def source(self, commit, directory):
        if self.fail=='source': raise RuntimeError('Dirty committed source')
        return 'f'*40
    def currency(self, game, directory):
        if self.outdated: raise RuntimeError('Outdated SE')
        return {'installedVersion':'fixture', 'passed':True}
    def probe(self, game, directory):
        if self.fail=='probe': raise RuntimeError('Actual hurt hook refused')
        return 'fixture-probe'
    def abi(self, game, directory, label):
        if self.fail==label: raise RuntimeError('Injected ABI failure: '+label)
        return 'PASS: fixture only'

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        self.game=self.root/'game'; self.directory=self.root/'proposal'; self.gates=FixtureGates()
        for p,data in [(c.CONFIG,b'[Audio]\r\nBowCustomRotation = true\r\nSwordImpactCustomPercent = 50\r\nNonfatalMeleeHurtPercent = 100\r\n'),
                       (c.PLUGIN,b'original plugin'),(c.SE,b'original SE'),(c.NATIVE,b'original native')]:
            path=self.game/p; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
        self.original=(self.game/c.CONFIG).read_bytes()
        self.protected=c.protected(self.game)
    def tearDown(self): self.temp.cleanup()
    def plan(self): return c.plan(self.game,self.directory,10,'HEAD',self.gates)
    def apply(self): return c.apply(self.game,self.directory,'fixture',self.gates)
    def unchanged(self):
        self.assertEqual((self.game/c.CONFIG).read_bytes(),self.original)
        self.assertEqual(c.protected(self.game),self.protected)
    def test_exact_value_edit_preserves_bom_newlines_comments_and_other_audio(self):
        for config in [self.original,b'\xef\xbb\xbf'+self.original,self.original.replace(b'\r\n',b'\n')]:
            result,previous=c.change(config,10)
            self.assertEqual(previous,100); self.assertEqual(result,config.replace(b'HurtPercent = 100',b'HurtPercent = 10'))
    def test_bad_ambiguous_or_wrong_section_configs_refuse(self):
        for config in [b'',self.original+self.original,self.original.replace(b'[Audio]',b'[Other]'),self.original.replace(b'= 100',b'= 101')]:
            with self.assertRaises(ValueError): c.change(config,10)
        for percent in [-1,101]:
            with self.assertRaises(ValueError): c.change(self.original,percent)
    def test_plan_while_running_is_read_only(self):
        self.gates.running=True; self.plan(); self.unchanged()
        with self.assertRaisesRegex(RuntimeError,'Game running'): self.apply()
        self.assertFalse((self.game/'BepInEx/byzantine-install.lock').exists())
    def test_outdated_dependency_proposal_cannot_apply(self):
        self.gates.outdated=True; data=self.plan(); self.assertEqual(data['state'],'PROPOSED_BLOCKED')
        with self.assertRaisesRegex(RuntimeError,'not promotable'): self.apply()
        self.unchanged()
    def test_newly_outdated_dependency_blocks_before_write(self):
        self.plan(); self.gates.outdated=True
        with self.assertRaisesRegex(RuntimeError,'Outdated'): self.apply()
        self.unchanged(); self.assertFalse((self.game/'BepInEx/byzantine-install.lock').exists())
    def test_dirty_source_and_failed_probe_leave_config_native(self):
        for failure in ['source','probe']:
            directory=self.root/failure; self.gates.fail=failure
            data=c.plan(self.game,directory,10,'HEAD',self.gates)
            self.assertEqual(data['state'],'PROPOSED_BLOCKED')
            with self.assertRaises(RuntimeError): c.apply(self.game,directory,'fixture',self.gates)
            self.unchanged()
    def test_existing_installer_lock_is_preserved(self):
        self.plan(); lock=self.game/'BepInEx/byzantine-install.lock'
        record={'session':'other fixture','token':'other-token','expires':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()}
        lock.write_text(json.dumps(record))
        with self.assertRaisesRegex(RuntimeError,'Other installer'): self.apply()
        self.assertEqual(json.loads(lock.read_text()),record); self.unchanged()
    def test_stale_config_refuses_without_overwriting_newer_value(self):
        self.plan(); newer=c.change(self.original,25)[0]; (self.game/c.CONFIG).write_bytes(newer)
        with self.assertRaisesRegex(RuntimeError,'inputs changed'): self.apply()
        self.assertEqual((self.game/c.CONFIG).read_bytes(),newer)
    def test_stale_dll_refuses_without_overwriting_newer_binary(self):
        self.plan(); (self.game/c.PLUGIN).write_bytes(b'newer owner binary')
        with self.assertRaisesRegex(RuntimeError,'inputs changed'): self.apply()
        self.assertEqual((self.game/c.CONFIG).read_bytes(),self.original)
        self.assertEqual((self.game/c.PLUGIN).read_bytes(),b'newer owner binary')
    def test_se_update_invalidates_old_plan(self):
        self.plan(); (self.game/c.SE).write_bytes(b'newer SE')
        with self.assertRaisesRegex(RuntimeError,'SE changed'): self.apply()
        self.assertEqual((self.game/c.CONFIG).read_bytes(),self.original)
    def test_modified_candidate_refuses(self):
        self.plan(); (self.directory/'candidate.cfg').write_bytes(b'wrong')
        with self.assertRaisesRegex(RuntimeError,'Candidate changed'): self.apply()
        self.unchanged()
    def test_abi_failure_after_write_restores_exact_config_and_releases_lock(self):
        self.plan(); self.gates.fail='after'
        with self.assertRaisesRegex(RuntimeError,'Injected ABI failure'): self.apply()
        self.unchanged(); self.assertFalse((self.game/'BepInEx/byzantine-install.lock').exists())
        self.assertIn('rolled back',(self.game/'BepInEx/byzantine-install-journal.jsonl').read_text())
    def test_success_changes_only_chance_preserves_backup_and_records_qa(self):
        self.plan(); result=self.apply()
        self.assertEqual((self.game/c.CONFIG).read_bytes(),c.change(self.original,10)[0])
        self.assertEqual(c.protected(self.game),self.protected)
        self.assertEqual((self.directory/'before.cfg').read_bytes(),self.original)
        self.assertIn('pending author',result['state']); self.assertTrue(result['protected_unchanged'])
        self.assertFalse((self.game/'BepInEx/byzantine-install.lock').exists())
        self.assertTrue((self.directory/'install.json').exists())
    def test_plan_inside_game_refuses(self):
        with self.assertRaisesRegex(ValueError,'outside game'): c.plan(self.game,self.game/'plan',10,'HEAD',self.gates)

if __name__=='__main__': unittest.main()
