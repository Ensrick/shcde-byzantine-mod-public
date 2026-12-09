"""Bounded real-package guard checks; no game writes, subprocesses or asset copies."""
from pathlib import Path
import argparse, contextlib, hashlib, importlib.util, io, json, unittest

H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cat_release',H/'release.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args()
O=m.owned(args.out);O.mkdir(parents=True,exist_ok=False)

class Guards(unittest.TestCase):
    def test_owned_output_domain(self):
        for path in [m.WORK,m.R,m.GAME,m.WORK/'..',m.WORK/'a/../../escaped']:
            with self.subTest(path=str(path)),self.assertRaises(ValueError): m.owned(path)
        self.assertEqual(m.owned(O/'leaf'),O/'leaf')
    def test_pilot_cannot_be_released(self):
        bank=m.WORK/'bank_measured_pilot_1'
        # This is the real incomplete native pilot, not a fabricated model.
        if (bank/'CLOSED.json').exists(): self.skipTest('Full source export has since closed')
        before={p.name:(p.stat().st_size,m.sha(p)) for p in (bank/'mace_rest').glob('*.partial')}
        self.assertGreaterEqual(len(before),160)
        with self.assertRaises(FileNotFoundError): m.closed_bank(bank)
        self.assertEqual(before,{p.name:(p.stat().st_size,m.sha(p)) for p in (bank/'mace_rest').glob('*.partial')})
    def test_partial_marker_is_rejected_before_catalog_access(self):
        path=O/'partial';path.mkdir();m.write(path/'CLOSED.json',{'state':'PILOT','actions':17,'banks':1360})
        with self.assertRaisesRegex(ValueError,'seventeen'): m.closed_bank(path)
        self.assertEqual({'CLOSED.json'},{p.name for p in path.iterdir()})
    def test_catalog_tamper_is_rejected(self):
        path=O/'changed';path.mkdir();(path/'catalog.tsv').write_bytes(b'CATV1\n')
        m.write(path/'CLOSED.json',{'state':'CLOSED_NATIVE_BANK_NOT_INSTALLED','actions':17,'banks':1360,'catalog_sha256':'0'*64})
        with self.assertRaisesRegex(ValueError,'catalog changed'): m.closed_bank(path)
    def test_real_accepted_fallback_is_closed_and_unchanged(self):
        root,before=m.fallback()
        self.assertEqual(root,m.GAME/'BepInEx/plugins/ByzantineCataphractTest')
        self.assertGreaterEqual(len(before),234)
        self.assertEqual(before,m.fallback()[1])
    def test_variant_dependency_binding_uses_exact_qualified_digest(self):
        digest = m.sha(m.GAME / m.UNITS_DLL)
        self.assertEqual(m.units_binding({"dependencyPins": {m.UNITS_DLL: digest}}),
                         (digest + "\n").encode("ascii"))
        for bad in (None, digest.upper(), digest + "\n", "a"*63):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "missing or malformed"):
                m.units_binding({"dependencyPins": {m.UNITS_DLL: bad}})
    def test_unlisted_policy_evidence_blocks_release(self):
        path=O/'unlisted_policy';path.mkdir();raw=b'CATV1\n';(path/'catalog.tsv').write_bytes(raw);digest=hashlib.sha256(raw).hexdigest();(path/'catalog.sha256').write_text(digest+'\n')
        m.write(path/'CLOSED.json',{'state':'CLOSED_NATIVE_BANK_NOT_INSTALLED','actions':17,'banks':1360,'catalog_sha256':digest})
        record=path/'mace_walk/execution_policies/fixture/attempt.json';record.parent.mkdir(parents=True);m.write(record,{'fixture':True})
        with self.assertRaisesRegex(ValueError,'missing from the closed catalog provenance'): m.closed_bank(path)
    def test_policy_ledger_cannot_escape_bank(self):
        path=O/'escaped_policy';path.mkdir();raw=b'CATV1\n';(path/'catalog.tsv').write_bytes(raw);digest=hashlib.sha256(raw).hexdigest();(path/'catalog.sha256').write_text(digest+'\n')
        m.write(path/'CLOSED.json',{'state':'CLOSED_NATIVE_BANK_NOT_INSTALLED','actions':17,'banks':1360,'catalog_sha256':digest,'execution_policy_ledger':{'path':'../outside.json','sha256':'0'*64}})
        with self.assertRaisesRegex(ValueError,'Changed execution-policy ledger'): m.closed_bank(path)

stream=io.StringIO()
with contextlib.redirect_stdout(stream): result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Guards))
(O/'tests.log').write_text(stream.getvalue(),encoding='utf8')
m.write(O/'result.json',{'passed':result.wasSuccessful(),'tests':result.testsRun,'skips':len(result.skipped),'failures':len(result.failures),'errors':len(result.errors),'game_writes':False,'native_launch':False,'release_source_sha256':m.sha(H/'release.py'),'note':'Actual fallback inventory and partial pilot refusal; tiny explicit negative metadata fixtures. Full closed package/install/native verification remain separate.'})
print(stream.getvalue())
raise SystemExit(0 if result.wasSuccessful() else 1)
