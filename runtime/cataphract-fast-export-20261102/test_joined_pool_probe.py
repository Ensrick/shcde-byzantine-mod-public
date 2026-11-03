"""Real codec/packet comparison controls; no native rendering or quality claim."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as NS
import unittest
import zlib

import numpy as np

import joined_pool_probe as worker
from native_packet import encode
from native_packet_read import decode


def packet(value=.2,origin=(5,7)):
    rgba=np.zeros((4,4,4),np.float32);rgba[1:3,1:3]=[value,.3,.4,1]
    z=np.full((4,4),5,np.float32);team=rgba[:,:,3]*np.float32(.4)
    return encode(rgba,z,team,origin)[0]


def row(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def manifest():
    rows=[dict(case="case_"+str(case),face=face,phase=96,file="case_"+str(case)+"_"+str(face)+".cly")
          for case in range(74) for face in range(8)]
    return dict(complete=True,representation="pbr2x",full_inventory_measured=True,
                passes=[dict(phase=96,packets=rows)])


class Tests(unittest.TestCase):
    def setUp(self):
        self.root=Path(__file__).resolve().parents[2]/"_work/cataphract-fast-export-20261102/render_catalog_source/worker_tests"
        self.root.mkdir(parents=True,exist_ok=True)

    def test_exact_and_changed_actual_packets_are_measured_without_quality_promotion(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            path=Path(directory)/"a.cly";raw=packet();path.write_bytes(raw)
            original=worker.read_packet(path,row(raw),np)
            result=worker.compare_pair(original,original,np)
            self.assertTrue(result["stored_fields_exact"])
            self.assertEqual(result["body8_diagnostic"]["rgb_changed_pixels"],0)
            raw=packet(.25);path.write_bytes(raw)
            changed=worker.read_packet(path,row(raw),np)
            result=worker.compare_pair(changed,original,np)
            self.assertFalse(result["stored_fields_exact"])
            self.assertGreater(result["rgb"]["stored_half_changes"],0)
            self.assertEqual(result["alpha"]["stored_half_changes"],0)
            self.assertEqual(result["depth"]["millimetre_code_changes"],0)

    def test_different_cropped_headers_are_aligned_before_field_measurement(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            values=[]
            for index,origin in enumerate(((5,7),(7,7))):
                path=Path(directory)/(str(index)+".cly");raw=packet(origin=origin);path.write_bytes(raw)
                values.append(worker.read_packet(path,row(raw),np))
            result=worker.compare_pair(*values,np)
            self.assertFalse(result["header_equal"])
            self.assertGreater(result["occupancy_changes"],0)
            self.assertFalse(result["stored_fields_exact"])

    def test_inactive_stored_rgb_and_depth_changes_cannot_report_packet_equality(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            rgba=np.zeros((2,2,4),np.float32);rgba[0,0]=[.2,.3,.4,1];rgba[1,1]=[.2,.3,.4,1]
            raw=encode(rgba,np.full((2,2),5,np.float32),rgba[:,:,3]*.4,(4,6))[0]
            path=Path(directory)/"packet.cly";path.write_bytes(raw)
            original=worker.read_packet(path,row(raw),np)
            header,data=decode(raw)
            pixels=np.frombuffer(data,dtype=np.dtype([("values","<f2",(5,)),("depth","<u2")])).copy()
            pixels["values"][1,0]=1.;pixels["depth"][1]=123
            codec=zlib.compressobj(wbits=-15);changed=header+codec.compress(pixels.tobytes())+codec.flush()
            path.write_bytes(changed)
            result=worker.compare_pair(worker.read_packet(path,row(changed),np),original,np)
            self.assertTrue(result["active_fields_exact"])
            self.assertFalse(result["stored_fields_exact"])
            self.assertGreater(result["body8_diagnostic"]["rgb_changed_pixels"],0)

    def test_sha_corruption_invalid_depth_and_invalid_mask_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            path=Path(directory)/"packet.cly";raw=packet();path.write_bytes(raw+b"bad")
            with self.assertRaises(RuntimeError):worker.read_packet(path,row(raw),np)
            header,data=decode(raw)
            for field,value in (("depth",65535),("team",2.)):
                pixels=np.frombuffer(data,dtype=np.dtype([("values","<f2",(5,)),("depth","<u2")])).copy()
                if field=="depth":pixels["depth"][0]=value
                else:pixels["values"][0,4]=value
                codec=zlib.compressobj(wbits=-15);invalid=header+codec.compress(pixels.tobytes())+codec.flush()
                path.write_bytes(invalid)
                with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,"range/coverage/depth"):
                    worker.read_packet(path,row(invalid),np)

    def test_manifest_requires_every_unique_phase96_case_face_and_safe_unique_paths(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            path=Path(directory)/"MANIFEST.json";valid=manifest()
            path.write_text(json.dumps(valid));_,rows=worker.manifest_rows(path)
            self.assertEqual(len(rows),592)
            for change in ("missing","duplicate","escape","phase","file_alias"):
                altered=copy.deepcopy(valid);items=altered["passes"][0]["packets"]
                if change=="missing":items.pop()
                elif change=="duplicate":items[-1]=items[0]
                elif change=="escape":items[0]["file"]="../escape.cly"
                elif change=="phase":items[0]["phase"]=97
                else:items[1]["file"]=items[0]["file"]
                path.write_text(json.dumps(altered))
                with self.subTest(change=change),self.assertRaises(RuntimeError):worker.manifest_rows(path)

    def test_cleanup_error_remains_primary_when_receipt_also_fails(self):
        catalog=NS(report=lambda:dict(mode="joined"),capture=NS(_render_calls=24,cases={},clones={}))
        primary=RuntimeError("owned close rejected")
        def release():raise primary
        def writer(*args):raise OSError("receipt rejected")
        with self.assertRaises(BaseExceptionGroup) as caught:
            worker.observe_release(catalog,release,Path("unused"),writer=writer)
        self.assertIs(caught.exception.exceptions[0],primary)
        self.assertIsInstance(caught.exception.exceptions[1],OSError)

    def test_failed_precleanup_observation_still_attempts_actual_cleanup(self):
        calls=[]
        def report():raise RuntimeError("observation rejected")
        catalog=NS(report=report)
        with self.assertRaisesRegex(RuntimeError,"observation rejected"):
            worker.observe_release(catalog,lambda:calls.append("closed") or dict(complete=True),
                                   Path("unused"),writer=lambda *args:None)
        self.assertEqual(calls,["closed"])

    def test_successful_cleanup_receipt_preserves_actual_result_and_render_count(self):
        catalog=NS(report=lambda:dict(mode="joined"),capture=NS(_render_calls=24,cases={},clones={}))
        result=dict(complete=True,remaining_owned_ids=0);rows=[]
        self.assertIs(worker.observe_release(catalog,lambda:result,Path("unused"),writer=lambda p,r:rows.append(r)),result)
        self.assertTrue(rows[0]["complete"])
        self.assertEqual(rows[0]["pool_render_calls"],24)


if __name__=="__main__":unittest.main()
