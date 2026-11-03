"""Read-only accepted-bank provenance and fail-closed manifest controls."""
import copy
from pathlib import Path
import unittest

from bank import Q, SourceBank, read_json, within

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class BankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline=read_json(HERE/"baseline.json")
        cls.bank=SourceBank(ROOT,cls.baseline)

    def records(self):
        result={}
        for key,p in self.bank.pages.items():
            rows=[dict(format="BC7_UNORM",width=p.width,height=p.height,newSHA256="1"*64,oldSHA256=h)
                  for h in (p.colour_sha,p.mask_sha)]
            frames=[dict(passed=True,slot=slot,alternate=alt,page=p.number) for slot,alt in sorted(self.bank.page_slots(p))]
            result[key]=dict(passed=True,selected_page=dict(action=p.action,page=p.number,width=p.width,height=p.height),
                records=rows,frames_checked=len(frames),frames=frames)
        return result

    def test_actual_saved_render_motion_and_source_bank(self):
        self.assertEqual(len(self.bank.pages),106)
        self.assertEqual(sum(a["receipt"]["frames"] for a in self.bank.actions.values()),12032)
        self.assertEqual(self.baseline["inventory"]["sha256"],"f7f2654a554d0c5271d03263c65f318e4acccea310132a9d5117d57fcad9bee6")

    def test_pinned_metadata_corruption_refused(self):
        row=dict(self.baseline["release"],sha256="0"*64)
        with self.assertRaisesRegex(ValueError,"Pinned input changed"):self.bank.pinned(row)

    def test_path_traversal_absolute_backslash_and_aliases_refused(self):
        for p in ("../other","a/../other","a//other","./other","C:/other","/other","a\\other"):
            with self.subTest(path=p),self.assertRaises(ValueError):within(ROOT,p)

    def test_normal_accepted_path_preserved(self):
        self.assertEqual(within(ROOT,"runtime/cataphract-dds-20261103/bank.py"),HERE/"bank.py")

    def test_partial_pilot_cannot_emit_runtime_marker(self):
        with self.assertRaisesRegex(ValueError,"partial pilot"):self.bank.marker({})

    def test_complete_metadata_marker_has_exact_contract(self):
        data=self.bank.marker(self.records())
        lines=data.decode().splitlines()
        self.assertEqual(lines[0],"CATDDS1")
        self.assertEqual(lines[2].split("\t"),["Q",*Q])
        self.assertEqual(sum(r.startswith("A\t") for r in lines),17)
        self.assertEqual(sum(r.startswith("P\t") for r in lines),106)
        self.assertTrue(all(len(r.split("\t"))==13 for r in lines if r.startswith("P\t")))
        self.assertNotIn(b"\r",data)

    def test_failed_frame_gate_cannot_emit_complete_marker(self):
        records=self.records();next(iter(records.values()))["frames"][0]["passed"]=False
        with self.assertRaisesRegex(ValueError,"passing frame gate"):self.bank.marker(records)

    def test_partial_and_repeated_frame_proofs_refused(self):
        for replacement in ("partial","duplicate","wrong_alt","noninteger"):
            records=self.records();proof=next(iter(records.values()))
            if replacement=="partial":proof["frames"].pop();proof["frames_checked"]-=1
            elif replacement=="duplicate":proof["frames"][-1]=dict(proof["frames"][0])
            elif replacement=="wrong_alt":proof["frames"][0]["alternate"]=1
            else:proof["frames"][0]["slot"]=float(proof["frames"][0]["slot"])
            with self.subTest(kind=replacement),self.assertRaisesRegex(ValueError,"original page slot/alternate"):
                self.bank.marker(records)

    def test_wrong_page_identity_refused(self):
        records=self.records();next(iter(records.values()))["selected_page"]["page"]=900
        with self.assertRaisesRegex(ValueError,"qualification identity"):self.bank.marker(records)

    def test_codec_format_size_and_source_binding_refused(self):
        for key,value in (("format","BC3_UNORM"),("width",4),("oldSHA256","0"*64),("newSHA256","invalid")):
            with self.subTest(field=key):
                records=self.records();next(iter(records.values()))["records"][0][key]=value
                with self.assertRaises(ValueError):self.bank.marker(records)

    def test_coverage_change_refused_before_payload_work(self):
        wrong=copy.deepcopy(self.baseline);wrong["expected"]["pairs"]-=1
        with self.assertRaisesRegex(ValueError,"coverage changed"):SourceBank(ROOT,wrong)


if __name__=="__main__":unittest.main()
