"""Bank publication controls with an explicit fake codec; no art quality claim."""
import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import unittest

from bank import SourceBank, read_json, sha
from full import FullConverter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class ControlledCodec:
    def __init__(self):self.headers={}
    def dds_info(self,path):return self.headers[str(path)]


class ControlledPage:
    def __init__(self,bank,core,policy,out,encoder,page,*,candidate):
        self.bank,self.core,self.page,self.target=bank,core,page,candidate
    def run(self):
        p=self.page;records=[]
        for mask,old in ((False,p.colour_sha),(True,p.mask_sha)):
            relative=p.relative(mask).replace(".png",".dds");path=self.target/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b"fake-codec-boundary:"+relative.encode())
            header=dict(width=p.width,height=p.height,format="BC7_UNORM")
            self.core.headers[str(path)]=header
            records.append(dict(source=p.relative(mask),target=relative,oldSHA256=old,newSHA256=sha(path),
                format="BC7_UNORM",width=p.width,height=p.height,dds=header))
        reports=[dict(passed=True,slot=s,alternate=a,page=p.number) for s,a in sorted(self.bank.page_slots(p))]
        return dict(passed=True,selected_page=dict(action=p.action,page=p.number,width=p.width,height=p.height),
            records=records,frames=reports,frames_checked=len(reports),elapsed_seconds=0.)


class FullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bank=SourceBank(ROOT,read_json(HERE/"baseline.json"))

    def make(self,path,factory=ControlledPage):
        return FullConverter(self.bank,ControlledCodec(),{},path,Path("not-executed"),factory)

    def test_all_slots_and_single_corpus_publish_only_at_end(self):
        with tempfile.TemporaryDirectory(prefix="cat-dds-bank-test-") as folder:
            out=Path(folder);exporter=self.make(out)
            with contextlib.redirect_stdout(io.StringIO()):summary=exporter.run()
            self.assertEqual((summary["pairs_completed"],summary["frames_checked"]),(106,12032))
            self.assertFalse((out/"art/dds-bank.tsv").exists())
            self.assertTrue(all(set(r)=={"file","sha256","bytes"} for r in exporter.proofs.files.values()))
            sealed=exporter.seal()
            self.assertTrue(sealed["complete"])
            self.assertTrue(exporter.summary()["bank_published"])
            self.assertEqual(len(list((out/"art").rglob("*.dds"))),212)
            self.assertFalse(list(out.rglob("*.png")))
            self.assertEqual(len([p for p in (out/"art").rglob("*") if p.is_file()]),233)
            self.assertEqual(sha(out/"art/catalog.tsv"),self.bank.inventory["catalog.tsv"])
            inventory=(out/"art/sha256.tsv").read_text().splitlines()
            self.assertEqual(len(inventory),232)
            for line in inventory:
                digest,relative=line.split("\t");self.assertEqual(digest,sha(out/"art"/relative))

    def test_failed_page_keeps_proof_without_publishing_bank(self):
        class FailedPage(ControlledPage):
            def run(self):
                proof=super().run();proof["passed"]=False;return proof
        with tempfile.TemporaryDirectory(prefix="cat-dds-failed-test-") as folder:
            out=Path(folder);exporter=self.make(out,FailedPage)
            with self.assertRaisesRegex(ValueError,"frame gate failed"):exporter.run()
            self.assertEqual(len(list((out/"proofs").rglob("*.json"))),1)
            self.assertFalse((out/"art/dds-bank.tsv").exists())
            with self.assertRaisesRegex(ValueError,"partial pilot"):exporter.seal()

    def test_proof_corruption_refuses_lazy_read(self):
        with tempfile.TemporaryDirectory(prefix="cat-dds-proof-test-") as folder:
            out=Path(folder);exporter=self.make(out)
            with contextlib.redirect_stdout(io.StringIO()):exporter.run()
            first=next(iter(exporter.proofs.files.values()));Path(first["file"]).write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError,"Page proof changed"):exporter.seal()
            self.assertFalse((out/"art/dds-bank.tsv").exists())


if __name__=="__main__":unittest.main()
