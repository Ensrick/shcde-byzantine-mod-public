import hashlib,json,tempfile,time,unittest
from pathlib import Path
import numpy as np
from export_support import check_space,packed_receipts,shadow_coverage,sha

class ResumeChecks(unittest.TestCase):
    def test_low_disk_refuses_before_writes(self):
        with self.assertRaises(OSError) as failure:check_space('.',2*1024**3,free=0)
        self.assertEqual(failure.exception.errno,28)

    def test_complete_pack_reusable_but_corruption_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);finished=root/'frames.json';finished.write_text('{}')
            for layer in ('lower','upper'):
                out=root/layer;out.mkdir();(out/'page.png').write_bytes(b'original image');(out/'mask.png').write_bytes(b'original mask');(out/'frames.tsv').write_bytes(b'original table')
                m=dict(layer=layer,frame_count=8,frames=[{}]*8,input_frames_sha256=sha(finished),frames_tsv_sha256=sha(out/'frames.tsv'),pages=[dict(file='page.png',mask='mask.png',sha256=sha(out/'page.png'),mask_sha256=sha(out/'mask.png'))])
                (out/'manifest.json').write_text(json.dumps(m))
            self.assertIsNotNone(packed_receipts(root,finished,8))
            (root/'upper/page.png').write_bytes(b'corrupt image')
            with self.assertRaisesRegex(AssertionError,'Corrupt atlas page'):packed_receipts(root,finished,8)

    def test_exact_shadow_against_original_real_geometry(self):
        import sys
        repo=Path(__file__).resolve().parents[3]
        sys.path.insert(0,str(repo/'art/hoplite/sprites'))
        from finish_sprites import shadow_coverage as original
        root=Path(__file__).resolve().parent/'_work/raw'
        cases=[]
        for name in ('spear_relaxed','riding','medium','arrow_death','standing_aim_2'):
            m=json.loads((root/name/'frames.json').read_bytes())
            phases=sorted({f['phase_index'] for f in m['frames']})
            chosen={phases[0],phases[len(phases)//2],phases[-1]}
            cases.extend(root/name/f['shadow_geometry'] for f in m['frames'] if f['phase_index'] in chosen)
        fast=slow=0
        for path in cases:
            with np.load(path) as g:
                t=time.perf_counter();a=original(g['points'],g['triangles'],(384,384),3);slow+=time.perf_counter()-t
                t=time.perf_counter();b=shadow_coverage(g['points'],g['triangles'],(384,384),3);fast+=time.perf_counter()-t
                self.assertEqual(a.tobytes(),b.tobytes(),str(path))
        result=dict(cases=len(cases),original_seconds=slow,candidate_seconds=fast,speedup=slow/fast,exact_shadow_pixels=True)
        out=Path(__file__).resolve().parent/'_work/shadow_benchmark.json';out.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)

if __name__=='__main__':unittest.main(verbosity=2)
