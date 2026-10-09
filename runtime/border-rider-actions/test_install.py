"""Production installer with named fake process/currency/ABI/git command boundaries.

Real temporary files, hash checks, atomic directory publication, protected files,
receipt and lock/journal are exercised; never points at the installed game.
"""
import tempfile,unittest,json,sys,hashlib
from pathlib import Path
from unittest.mock import patch
import install as production
from stage import sha
class InstallCases(unittest.TestCase):
 def fixture(self,root):
  game=root/'fake-game';stage=root/'stage';cand=stage/'candidate';cand.mkdir(parents=True)
  for rel in ['BepInEx/plugins/000shcdese/SHCDESE.dll','BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll','BepInEx/plugins/protected/protected.dll','BepInEx/config/author.cfg']:
   p=game/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(rel.encode())
  (cand/'ByzantineBorderRiderActions.dll').write_bytes(b'test-only assembly boundary')
  (cand/'art').mkdir();(cand/'art/proof.png').write_bytes(b'pixel hash boundary')
  plan=dict(schema='border_rider_art_install/1',version='0.1.0',source_commit='1'*40,game=str(game),preview_sha256=sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'),se_sha256=sha(game/'BepInEx/plugins/000shcdese/SHCDESE.dll'),reference_hashes={'BepInEx/plugins/000shcdese/SHCDESE.dll':sha(game/'BepInEx/plugins/000shcdese/SHCDESE.dll')},files={p.relative_to(cand).as_posix():sha(p) for p in cand.rglob('*') if p.is_file()})
  (stage/'plan.json').write_text(json.dumps(plan));return game,stage,plan
 def execute(self,stage,plan,fail_after=False,running=False):
  def run(cmd,out=None):
   command=list(map(str,cmd));output='PASS named test command boundary'
   if 'status' in command:output=''
   if '-OutputPath' in command:Path(command[command.index('-OutputPath')+1]).write_text(json.dumps({'passed':True,'installedSha256':plan['se_sha256']}))
   if '--json' in command:
    report=Path(command[command.index('--json')+1]);report.write_text(json.dumps({'Summary':{'Broken':0,'Errors':0,'Warnings':0,'Targets':1}}))
    if fail_after and report.name=='whole-after.json':raise RuntimeError('injected ABI rejection after publication')
   if out:Path(out).write_text(output)
   return output
  def closed():
   if running:raise SystemExit('simulated game running')
  with patch.object(sys,'argv',['install.py','--stage',str(stage)]),patch.object(production,'run',run),patch.object(production.guards,'game_closed',closed),patch.object(production.guards,'no_other_installer',lambda:None):production.main()
 def test_publication_preserves_other_files_and_receipt(self):
  with tempfile.TemporaryDirectory() as d:
   game,stage,plan=self.fixture(Path(d));before=production.guards.inventory(game,set());self.execute(stage,plan)
   self.assertEqual(sha(game/'BepInEx/plugins/ByzantineBorderRiderActions/ByzantineBorderRiderActions.dll'),plan['files']['ByzantineBorderRiderActions.dll'])
   after=production.guards.inventory(game,{f'BepInEx/plugins/ByzantineBorderRiderActions/{p}' for p in plan['files']});self.assertEqual(before,after)
   r=json.loads((stage/'installed.json').read_bytes());self.assertEqual(r['schema'],'border_rider_art_installed/1');self.assertFalse(r['game_started']);self.assertEqual(r['live_acceptance'],'pending author');self.assertFalse((game/'BepInEx/byzantine-install.lock').exists())
 def test_abi_failure_rolls_back_only_owned_folder(self):
  with tempfile.TemporaryDirectory() as d:
   game,stage,plan=self.fixture(Path(d));before=production.guards.inventory(game,set())
   with self.assertRaisesRegex(RuntimeError,'ABI rejection'):self.execute(stage,plan,fail_after=True)
   self.assertFalse((game/'BepInEx/plugins/ByzantineBorderRiderActions').exists());self.assertEqual(before,production.guards.inventory(game,set()));self.assertTrue(list((game/'BepInEx/plugins_archive').glob('*/failed-candidate/ByzantineBorderRiderActions.dll')))
 def test_running_game_refused_before_changes(self):
  with tempfile.TemporaryDirectory() as d:
   game,stage,plan=self.fixture(Path(d));before=production.guards.inventory(game,set())
   with self.assertRaisesRegex(SystemExit,'game running'):self.execute(stage,plan,running=True)
   self.assertEqual(before,production.guards.inventory(game,set()));self.assertFalse((game/'BepInEx/byzantine-install.lock').exists())
 def test_changed_dependency_refused(self):
  with tempfile.TemporaryDirectory() as d:
   game,stage,plan=self.fixture(Path(d));(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll').write_bytes(b'changed')
   with self.assertRaisesRegex(AssertionError,'contract changed'):self.execute(stage,plan)
   self.assertFalse((game/'BepInEx/plugins/ByzantineBorderRiderActions').exists())
 def test_changed_candidate_refused(self):
  with tempfile.TemporaryDirectory() as d:
   game,stage,plan=self.fixture(Path(d));(stage/'candidate/art/proof.png').write_bytes(b'corrupt')
   with self.assertRaisesRegex(AssertionError,'Candidate files changed'):self.execute(stage,plan)
   self.assertFalse((game/'BepInEx/plugins/ByzantineBorderRiderActions').exists())
if __name__=='__main__':unittest.main()
