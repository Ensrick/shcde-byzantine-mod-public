"""Pilot boundary controls; these do not execute an encoder, shader or game."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import convert


class PilotTests(unittest.TestCase):
    def test_output_rejects_existing_or_outside_owned_C_work(self):
        for value in (convert.ROOT,convert.ROOT/"runtime",Path("D:/CodexArtReviews/cat-test"),
                      convert.ROOT/"_work/cataphract-dds-20261103"):
            with self.subTest(path=str(value)),self.assertRaises(ValueError):convert.output_path(value)

    def test_source_gate_requires_actual_committed_reference(self):
        with self.assertRaisesRegex(ValueError,"committed source"):convert.source_pins("main")

    def test_failed_quality_retained_as_failed_pilot(self):
        # The real page encoder/decoder and its frame gates run in the native
        # pilot. This control ensures the returned gate verdict is preserved.
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder);colour=out/"colour.png";mask=out/"mask.png"
            class Page:
                action="test";number=0;width=height=4;colour_sha=mask_sha="0"*64
                def relative(self,is_mask=False):return "mask.png" if is_mask else "colour.png"
            page=Page();bank=SimpleNamespace(directory=out,pages={0:page})
            colour.write_bytes(b"source");mask.write_bytes(b"source")
            class Core:
                process_memory=staticmethod(lambda p:{"observedOsPeakCommitBytes":1})
                require_encoding=staticmethod(lambda row,policy:None)
                validate_frames=staticmethod(lambda *a:[dict(page=0,slot=0)])
                gated_page=staticmethod(lambda *a:[dict(passed=False,slot=0,failures=["alphaMax"])])
                @staticmethod
                def convert_one(source,work,encoder,row,*a,**k):
                    from bank import sha
                    (work/"encoder").mkdir(parents=True);(work/"padded-input").mkdir()
                    (work/"padded-input"/Path(row["source"]).name).write_bytes(b"temporary")
                    path=work/"encoder"/(Path(row["source"]).stem+".dds");path.write_bytes(b"controlled-boundary")
                    return dict(row,target=Path(row["source"]).with_suffix(".dds").as_posix(),newSHA256=sha(path),payloadBytes=16)
            with patch.object(convert,"allocation_estimate",return_value=dict(allocated_estimate_bytes=8192)):
                value=convert.Pilot(bank,Core(),{},out,Path("not-executed"),page).run()
            self.assertIs(value["passed"],False)
            self.assertIs(value["bank_complete"],False)
            self.assertIs(value["installable"],False)
            self.assertEqual(value["frames"][0]["failures"],["alphaMax"])
            self.assertFalse(list(out.rglob("padded-input/*.png")))
            self.assertEqual(colour.read_bytes(),b"source")


if __name__=="__main__":unittest.main()
