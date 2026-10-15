"""Incomplete art must fail before a package or live install can be produced."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
O=Path(__file__).resolve().parent;R=O.parents[2]
(O/'_work').mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('r164_packager',O.parent/'prepare_art.py');production=importlib.util.module_from_spec(spec);spec.loader.exec_module(production)
class ReleaseGate(unittest.TestCase):
 def attempt(self,audit):
  with tempfile.TemporaryDirectory(dir=O/'_work',prefix='release-test-') as temp:
   source=Path(temp);out=source/'package';(source/'render.py').write_text('# named renderer fixture\n')
   bank={'actions':[{'id':'action_'+str(i)} for i in range(29)]};(source/'inputs.json').write_text(json.dumps(bank))
   if audit is not None:
    a=dict(complete_bank=audit,upper_pixels_in_lower=0,inputs_sha256=production.ex.sha(source/'inputs.json'),exporter_sha256=production.ex.sha(source/'render.py'));(source/'layer-audit.json').write_text(json.dumps(a))
   with patch.object(production,'S',source),patch('sys.argv',['prepare_art','--game',str(source/'no-game'),'--out',str(out)]):
    with self.assertRaises((FileNotFoundError,AssertionError)):production.main()
   self.assertFalse(out.exists(),'A refused package must leave no partial output')
 def test_missing_audit_rejected_before_package(self):self.attempt(None)
 def test_partial_pilot_audit_rejected_before_package(self):self.attempt(False)
 def test_complete_label_without_actual_exports_rejected(self):self.attempt(True)
 def test_real_partial_proof_cannot_be_used_as_complete_raw(self):
  m=json.loads((O/'evidence/partial_proof_frames.json').read_bytes());row=next(x for x in json.loads((R/'art/border_rider/production/r164/inputs.json').read_bytes())['actions'] if x['id']=='moving_aim_0')
  with tempfile.TemporaryDirectory(dir=O/'_work',prefix='coverage-test-') as temp:
   p=Path(temp);m.update(complete=True,exporter_sha256='a'*64,inputs_sha256='b'*64);(p/'frames.json').write_text(json.dumps(m))
   with self.assertRaises(AssertionError):production.ex.raw_receipt(p,row,'a'*64,'b'*64)
if __name__=='__main__':unittest.main(verbosity=2)
