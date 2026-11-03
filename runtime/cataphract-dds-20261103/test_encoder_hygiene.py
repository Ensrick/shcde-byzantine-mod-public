"""Actual converter Popen call contract; no encoder process executes here."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
CORE=ROOT/"runtime/troop-dds-20261012/conversion"
sys.path.insert(0,str(CORE))
spec=importlib.util.spec_from_file_location("cat_encoder_hygiene_core",CORE/"pipeline.py")
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)


class EncoderChildTests(unittest.TestCase):
    def test_real_encoder_entry_hides_GPU_and_CPU_children_without_codec_changes(self):
        no_window=0x08000000
        for backend in ("gpu","cpu"):
            with self.subTest(backend=backend),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);source=root/"source.png";source.write_bytes(b"controlled input")
                class Process:
                    returncode=0
                    def poll(self):return 0
                calls=[]
                def popen(command,**kwargs):calls.append((command,kwargs));return Process()
                with patch.object(core.subprocess,"Popen",side_effect=popen), \
                     patch.object(core.subprocess,"CREATE_NO_WINDOW",no_window,create=True), \
                     patch.object(core,"dds_info",return_value=dict(alphaMode=1)):
                    result,receipt=core.run_encoder(root/"not-executed.exe",source,root/"output","BC7_UNORM",backend,32)
                self.assertEqual(len(calls),1)
                command,options=calls[0]
                self.assertEqual(options["creationflags"],no_window)
                self.assertEqual(options["env"]["OMP_NUM_THREADS"],"1")
                self.assertEqual(options["env"]["OMP_THREAD_LIMIT"],"1")
                expected=[str(root/"not-executed.exe"),"-nologo","-m","1","-f","BC7_UNORM","-dx10",
                    "-vflip","--ignore-srgb","-o",str(root/"output"),"--single-proc"]
                expected += ["-gpu","0","-aw","32"] if backend=="gpu" else ["-nogpu"]
                self.assertEqual(command,expected+[str(source)])
                self.assertEqual(result,root/"output/source.dds")
                self.assertIs(receipt["settings"]["headerNormalized"],False)
                self.assertEqual(receipt["settings"]["format"],"BC7_UNORM")


if __name__=="__main__":unittest.main()
