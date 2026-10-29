"""Small explicit synthetic codec/CLI controls; actual pilot comparison is separate."""
import argparse, copy, hashlib, json, os, struct, subprocess, unittest, zlib
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--dll',required=True);parser.add_argument('--work',required=True)
parser.add_argument('--dotnet',default='dotnet');args=parser.parse_args()
ROOT=Path(args.work).resolve();ROOT.mkdir(parents=True,exist_ok=False)
COATS=['Bay','Black','IronGrey','Chestnut','Palomino','White']
YELLOW={1,3,4,5,6,9,12,13,14,17,19,20,21,22}
PARTS=[f'core_{s}_{f}{suffix}' for s in ['lamellar','scale'] for f in ['steel','fire_gilded'] for suffix in ['','_black']]
PARTS += ['horse_'+c for c in COATS]
for i in range(23):PARTS += [f'shield_{i:02d}',f'shield_{i:02d}_black']+([f'shield_{i:02d}_yellow'] if i in YELLOW else [])
PARTS += [f'shadow_{s}_{shape}' for s in ['lamellar','scale'] for shape in ['almond_kite','sentinel_round','long_kite']]
assert len(PARTS)==80

def deflate(data):
    worker=zlib.compressobj(wbits=-15);return worker.compress(data)+worker.flush()

def layer(alpha=1.0,team=1.0,red=.25,depth=1000,x=4):
    pixel=struct.pack('<5eH',red,.25,.25,alpha,team,depth)
    return struct.pack('<4s6H',b'CLY1',4,4,x,4,2,0)+deflate(pixel*16)

def shadow(value=40):
    pixels=bytearray(16*16);pixels[3*16+3]=value
    return struct.pack('<4s2H',b'CSH1',16,16)+deflate(pixels)

def row(file,face,part,data):
    return dict(action='lance_walk',phase=0,face=face,part=part,file=file,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())

class Comparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifests={};cls.packet_bytes={}
        for side in ['left','right']:
            directory=ROOT/side;directory.mkdir();rows=[]
            for face in range(8):
                for part in PARTS:
                    file=f'p0_f{face}_{part}';data=shadow() if part.startswith('shadow_') else layer()
                    (directory/file).write_bytes(data);cls.packet_bytes[file]=data;rows.append(row(file,face,part,data))
            cls.manifests[side]=dict(schema='cat-low-memory-packets/1',synthetic=True,directory=str(directory),scenarios=[dict(action='lance_walk',phases=[0],width=16,height=16,groundY=12)],packets=rows)
        cls.env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')

    def run_case(self,mutate=None,packet=None):
        left=copy.deepcopy(self.manifests['left']);right=copy.deepcopy(self.manifests['right'])
        directory=ROOT/self._testMethodName;directory.mkdir();changed=None
        if packet:
            key,data,relearn=packet;target=ROOT/'right'/key;old=target.read_bytes();target.write_bytes(data);changed=(target,old)
            if relearn:
                for entry in right['packets']:
                    if entry['file']==key:entry.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        if mutate:mutate(right)
        (directory/'left.json').write_text(json.dumps(left));(directory/'right.json').write_text(json.dumps(right))
        output=directory/'report.json';argv=[args.dotnet,str(Path(args.dll).resolve()),'--left',str(directory/'left.json'),'--right',str(directory/'right.json'),'--out',str(output)]
        try:
            result=subprocess.run(argv,env=self.env,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
            (directory/'stdout.txt').write_bytes(result.stdout);(directory/'stderr.txt').write_bytes(result.stderr)
            return result.returncode,json.loads(output.read_text()) if output.exists() else None,result.stderr.decode(errors='replace')
        finally:
            if changed:changed[0].write_bytes(changed[1])

    def test_equal_complete_fixture(self):
        code,report,_=self.run_case();self.assertEqual(code,0);self.assertTrue(report['passed']);self.assertTrue(report['synthetic'])
        self.assertEqual(report['packetPairs'],640);self.assertEqual(report['compositions'],13248);self.assertEqual(report['exactCompositions'],13248)
        self.assertEqual(len(report['productionSourceHashes']),3);self.assertEqual(report['productionSourceCommit'],'b3b3269eddacc85091784d0eda7616125e156d7b')

    def test_checksum_drift_refuses(self):
        file='p0_f0_shield_00';data=bytearray(self.packet_bytes[file]);data[-1]^=1
        code,report,error=self.run_case(packet=(file,bytes(data),False));self.assertEqual(code,2);self.assertIsNone(report);self.assertIn('checksum',error)

    def test_missing_facing_part_refuses(self):
        code,report,error=self.run_case(lambda m:m['packets'].pop());self.assertEqual(code,2);self.assertIsNone(report);self.assertIn('packet domain',error)

    def test_duplicate_identity_refuses(self):
        code,report,error=self.run_case(lambda m:m['packets'].append(m['packets'][0]));self.assertEqual(code,2);self.assertIsNone(report);self.assertIn('Duplicate packet identity',error)

    def test_path_escape_refuses(self):
        code,report,error=self.run_case(lambda m:m['packets'][0].update(file='../outside'));self.assertEqual(code,2);self.assertIsNone(report);self.assertIn('escapes',error)

    def test_alpha_change_fails_quality(self):
        code,report,_=self.run_case(packet=('p0_f0_shield_00',layer(alpha=.5,team=.5),True));self.assertEqual(code,1);self.assertFalse(report['passed']);self.assertGreater(report['rawAlphaChanges'],0)

    def test_team_mask_change_fails_quality(self):
        code,report,_=self.run_case(packet=('p0_f0_shield_00',layer(team=0),True));self.assertEqual(code,1);self.assertGreater(report['changedMaskBytes'],0)

    def test_large_rgb_change_fails_quality(self):
        code,report,_=self.run_case(packet=('p0_f0_shield_00',layer(red=.75),True));self.assertEqual(code,1);self.assertGreater(report['maximumColourByteDifference'],1)

    def test_one_byte_rgb_allowance_passes(self):
        code,report,_=self.run_case(packet=('p0_f0_shield_00',layer(red=.253),True));self.assertEqual(code,0);self.assertEqual(report['maximumColourByteDifference'],1)

    def test_accidental_self_comparison_refuses(self):
        def same_root(manifest):manifest['directory']=self.manifests['left']['directory']
        code,report,error=self.run_case(same_root);self.assertEqual(code,2);self.assertIsNone(report);self.assertIn('Separate manifest',error)

    def test_real_shadow_change_fails_even_if_occluded(self):
        code,report,_=self.run_case(packet=('p0_f0_shadow_scale_almond_kite',shadow(41),True));self.assertEqual(code,1);self.assertEqual(report['changedShadowBytes'],1)

    def test_raw_extent_change_fails_quality(self):
        code,report,_=self.run_case(packet=('p0_f0_shield_00',layer(x=6),True));self.assertEqual(code,1);self.assertEqual(report['rawOriginExtentChanges'],1)

    def test_depth_change_reported_without_invented_tolerance(self):
        code,report,_=self.run_case(packet=('p0_f0_core_scale_steel',layer(depth=1001),True));self.assertEqual(code,0);self.assertGreater(report['coveredDepthChanges'],0)
        self.assertGreater(report['maximumCoveredDepthDifferenceMetres'],0);self.assertEqual(report['changedMaskBytes'],0)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Comparisons)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    (ROOT/'TEST_RESULT.json').write_text(json.dumps(dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),synthetic=True,actualPilotVerified=False),indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
