"""Real baseline positive plus tiny declared file fixtures; no art copy or installed write."""
import argparse,copy,hashlib,importlib.util,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('binding',HERE/'binding.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
ap=argparse.ArgumentParser();ap.add_argument('--game',required=True);ap.add_argument('--original-bundle',required=True);ap.add_argument('--units',required=True);ap.add_argument('--work',required=True);args=ap.parse_args()
class BindingTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.game=Path(args.game).resolve();cls.bundle=Path(args.original_bundle).resolve();cls.units=Path(args.units).resolve();cls.realRecipe=b.read(HERE/'recipe.json');cls.realManifest=cls.bundle/'new-files.json'
  cls.recipe=copy.deepcopy(cls.realRecipe);cls.work=Path(args.work).resolve();cls.work.mkdir(parents=True,exist_ok=False);cls.alias=cls.work/'baseline';cls.rows=copy.deepcopy(b.read(cls.realManifest))
  for r in cls.rows:
   p=cls.alias/r['target'];p.parent.mkdir(parents=True,exist_ok=True)
   small=r['target'].endswith(('info.json','units.sha256','sha256.tsv','ByzantineCataphractTest.dll'))
   p.write_bytes((cls.bundle/r['source']).read_bytes() if small else b'declared fixture: '+r['target'].encode());r['sha256']=b.sha(p)
  cls.manifest=cls.work/'fixture-manifest.json';cls.manifest.write_text(json.dumps(cls.rows),encoding='utf-8');cls.recipe['originalManifestSha256']=b.sha(cls.manifest)
  cls.root=cls.alias/'BepInEx/plugins/ByzantineCataphractTest';cls.old=(cls.root/'art/units.sha256').read_bytes();cls.inventory=(cls.root/'art/sha256.tsv').read_bytes()
 def test_actual_original234(self):self.assertEqual(len(b.original(self.game,self.realManifest,self.realRecipe)),234)
 def test_exact_two_and_232_unchanged(self):
  rows,payload=b.stage(self.alias,self.manifest,self.units,self.recipe['newUnitsSha256'],self.recipe)
  self.assertEqual(set(payload),{'art/units.sha256','art/sha256.tsv'});self.assertEqual(payload['art/units.sha256'].strip().decode(),self.recipe['newUnitsSha256'])
  old=self.inventory.splitlines();new=payload['art/sha256.tsv'].splitlines();self.assertEqual(len(old),len(new));changed=[(x,y) for x,y in zip(old,new) if x!=y];self.assertEqual(len(changed),1);self.assertTrue(changed[0][0].endswith(b'\tunits.sha256'));self.assertTrue(changed[0][1].endswith(b'\tunits.sha256'))
  self.assertEqual(self.old[-2:],payload['art/units.sha256'][-2:]);self.assertEqual(len(rows)-len(payload),232)
 def test_stale_candidate_refused(self):
  with self.assertRaisesRegex(ValueError,'Wrong/stale'):b.metadata(self.old,self.inventory,self.recipe['oldUnitsSha256'],self.recipe)
 def test_wrong_candidate_bytes_refused(self):
  with self.assertRaisesRegex(ValueError,'Changed input'):b.stage(self.alias,self.manifest,self.game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll',self.recipe['newUnitsSha256'],self.recipe)
 def test_wrong_preexisting_binding_refused(self):
  with self.assertRaisesRegex(ValueError,'Wrong/stale'):b.metadata(b'0'*64+b'\r\n',self.inventory,self.recipe['newUnitsSha256'],self.recipe)
 def test_altered_original_manifest_refused(self):
  p=self.work/'altered-manifest.json';p.write_bytes(self.manifest.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'Changed input'):b.original(self.alias,p,self.recipe)
 def test_altered_closed_inventory_refused(self):
  with self.assertRaisesRegex(ValueError,'inventory entry'):b.metadata(self.old,self.inventory.replace(b'\tunits.sha256',b'\tother.sha256'),self.recipe['newUnitsSha256'],self.recipe)
 def test_foreign_file_refused(self):
  p=self.root/'foreign.json';p.write_bytes(b'{}')
  try:
   with self.assertRaisesRegex(ValueError,'Foreign/missing'):b.original(self.alias,self.manifest,self.recipe)
  finally:p.unlink()
 def test_protected_info_drift_refused(self):
  p=self.root/'info.json';source=self.bundle/'ByzantineCataphractTest/info.json';p.unlink();p.write_bytes(source.read_bytes()+b' ')
  try:
   with self.assertRaisesRegex(ValueError,'Changed input'):b.original(self.alias,self.manifest,self.recipe)
  finally:p.write_bytes(source.read_bytes())
 def test_protected_art_drift_refused(self):
  p=self.root/'art/catalog.tsv';old=p.read_bytes();p.write_bytes(old+b' ')
  try:
   with self.assertRaisesRegex(ValueError,'Changed input'):b.original(self.alias,self.manifest,self.recipe)
  finally:p.write_bytes(old)
 def test_after_qualification_art_drift_refuses_extend(self):
  q=dict(passed=True,revision=b.REVISION,installed=False,retainedCatDll=b.pin(self.root/'ByzantineCataphractTest.dll'),newUnits=b.pin(self.units),recipe=b.pin(HERE/'recipe.json'),qualifier=b.pin(HERE/'binding.py'),dependencyPins=[],originalManifest=b.pin(self.manifest),originalQualification=b.pin(self.bundle.parent/'qualification1/qualification.json'))
  path=self.work/'declared-fixture-qualification.json';path.write_text(json.dumps(q),encoding='utf-8');p=self.root/'art/catalog.tsv';old=p.read_bytes();p.write_bytes(old+b' ')
  try:
   fake=argparse.Namespace(qualification=str(path),i3_bundle='not reached',out=str(self.work/'must-not-stage'))
   with self.assertRaisesRegex(ValueError,'Changed input'):b.extend(fake,self.recipe)
   self.assertFalse((self.work/'must-not-stage').exists())
  finally:p.write_bytes(old)
if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(BindingTests);result=unittest.TextTestRunner(verbosity=2).run(suite)
 raise SystemExit(0 if result.wasSuccessful() else 1)
