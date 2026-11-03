"""Bounded artifact/UV and shared-runner controls; actual bpy is Root's gate."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
import uv_effect_probe as probe


def artifact(folder,values):
    folder.mkdir(parents=True)
    row=dict(uvs=[dict(name=probe.UV,active_clone=True,active_render=True,data=dict(shape=list(probe.SHAPE),
        dtype="float32",sha256=hashlib.sha256(values.tobytes()).hexdigest()))],positions=dict(shape=[4154,3],sha256="native"))
    oracle=dict(phases={"96":{probe.TOKEN:row}},cases={probe.CASE:dict(role="core",groups={probe.TOKEN:"core"},
        objects=[probe.TOKEN],phase96={probe.TOKEN:[dict(value={"native_material":"same"})]})})
    path=folder/"ORACLE.json";path.write_text(json.dumps(oracle))
    np.savez_compressed(folder/"phase96.npz",s0_uv0=values)
    return path


class UVFields:
    def __init__(self,values):self.values=values.copy()
    def __len__(self):return len(self.values)
    def foreach_get(self,key,target):target[:]=self.values.ravel()
    def foreach_set(self,key,value):self.values[:]=value.reshape(probe.SHAPE)


class UVTests(unittest.TestCase):
    def test_saved_shape_dtype_and_sha_bound_arrays_are_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);values=np.arange(np.prod(probe.SHAPE),dtype=np.float32).reshape(probe.SHAPE)/65536
            path=artifact(root/"_work"/"trial",values)
            result=probe.load_record(path,np,root=root)
            self.assertEqual(result["uv"].tobytes(),values.tobytes())
            self.assertEqual(result["array"],"s0_uv0")
            self.assertEqual(len(result["files"]),2)
            self.assertTrue(all(probe.sha(Path(row["path"]))==row["sha256"] for row in result["files"]))

    def test_wrong_dtype_shape_nonfinite_checksum_and_outside_paths_refuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for index,values in enumerate((np.zeros(probe.SHAPE,np.float64),np.zeros((1,2),np.float32),np.full(probe.SHAPE,np.nan,np.float32))):
                path=artifact(root/"_work"/str(index),values)
                with self.subTest(index=index),self.assertRaisesRegex(RuntimeError,"shape/dtype/finiteness"):
                    probe.load_record(path,np,root=root)
            path=artifact(root/"_work"/"badsha",np.zeros(probe.SHAPE,np.float32));r=json.loads(path.read_text())
            r["phases"]["96"][probe.TOKEN]["uvs"][0]["data"]["sha256"]="changed";path.write_text(json.dumps(r))
            with self.assertRaisesRegex(RuntimeError,"SHA"):probe.load_record(path,np,root=root)
            path=artifact(root/"outside",np.zeros(probe.SHAPE,np.float32))
            with self.assertRaisesRegex(ValueError,"Owned"):probe.load_record(path,np,root=root)

    def test_zip_budget_refuses_before_numpy_decompression(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=artifact(root/"_work"/"trial",np.zeros(probe.SHAPE,np.float32))
            class Big:
                def __enter__(self):return self
                def __exit__(self,*args):pass
                def infolist(self):return [NS(file_size=66*2**20)]
            with patch.object(probe.zipfile,"ZipFile",return_value=Big()),patch.object(np,"load") as load:
                with self.assertRaisesRegex(RuntimeError,"decompression"):probe.load_record(path,np,root=root)
                load.assert_not_called()

    def adapter(self,folder):
        obj=probe.UVAdapter.__new__(probe.UVAdapter)
        obj.np=np;obj.out=Path(folder);obj.closing=False;obj.uv_restored=False;obj.uv_write_started=False
        obj.assert_source_uv=lambda:None  # Controlled read-only source boundary.
        obj.old=dict(uv=np.zeros(probe.SHAPE,np.float32));obj.new=dict(uv=np.full(probe.SHAPE,.5,np.float32))
        obj.observed_uv=np.full(probe.SHAPE,.25,np.float32)
        data=UVFields(obj.observed_uv);state={"normals":"same","triangles":"same"}
        obj.target_mesh=NS(uv_layers={probe.UV:NS(data=data)},update=lambda:None)
        obj.bpy=NS(context=NS(view_layer=NS(update=lambda:None)))
        obj.non_uv=lambda:dict(state);obj.non_uv_before=dict(state)
        return obj,data,state

    def test_reference_candidate_reference_and_original_observed_restoration(self):
        with tempfile.TemporaryDirectory() as temp:
            obj,data,state=self.adapter(temp)
            obj.apply(False);self.assertEqual(data.values.tobytes(),obj.old["uv"].tobytes())
            obj.apply(True);self.assertEqual(data.values.tobytes(),obj.new["uv"].tobytes())
            obj.restore();self.assertEqual(data.values.tobytes(),obj.old["uv"].tobytes())
            obj.closing=True;obj.restore();self.assertTrue(obj.uv_restored)
            self.assertEqual(data.values.tobytes(),obj.observed_uv.tobytes())
            self.assertEqual(state,{"normals":"same","triangles":"same"})
            with self.assertRaises(ValueError):obj.apply(1)

    def test_non_uv_normal_or_triangle_mutation_is_recorded_and_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            obj,data,state=self.adapter(temp)
            obj.target_mesh.update=lambda:state.update(normals="changed")
            with self.assertRaisesRegex(RuntimeError,"non-UV"):obj.apply(True)
            receipt=json.loads((Path(temp)/"NON_UV_MUTATION.json").read_text())
            self.assertEqual(receipt,{"normals":{"before":"same","after":"changed"}})

    def test_input_geometry_or_material_drift_rejects_before_source_access(self):
        original=dict(uv=np.zeros(probe.SHAPE,np.float32),geometry=dict(positions="same",uvs=[]),material=["same"])
        for changed in (dict(original,material=["different"]),dict(original,geometry=dict(positions="different",uvs=[]))):
            with self.subTest(changed=changed),patch.object(probe,"load_record",side_effect=[original,changed]):
                with self.assertRaisesRegex(RuntimeError,"geometry or material binding"):
                    probe.UVAdapter(None,None,np,Path("unused"),lambda *a,**k:None,baseline=Path("old"),candidate=Path("new"))

    def test_source_uv_guard_prevents_assignment_when_original_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            obj,data,state=self.adapter(temp)
            def refuse():raise RuntimeError("Original source UV changed")
            obj.assert_source_uv=refuse
            before=data.values.copy()
            with self.assertRaisesRegex(RuntimeError,"Original source UV"):obj.apply(True)
            self.assertEqual(data.values.tobytes(),before.tobytes())
            self.assertFalse(obj.uv_write_started)

    def test_main_delegates_explicit_spec_without_global_or_argv_mutation(self):
        argv=["uv","--","--start-token","START","--out","OUT","--scratch","SCRATCH","--cache","CACHE", "--source-ref","f"*40,
              "--baseline-oracle","OLD","--candidate-oracle","NEW"]
        old=(probe.parent.CASES,probe.parent.FACES,probe.parent.TARGET)
        with patch.object(sys,"argv",argv),patch.object(probe.parent,"run_probe",return_value="done") as run:
            self.assertEqual(probe.main(),"done")
            self.assertIs(sys.argv,argv)
        self.assertEqual((probe.parent.CASES,probe.parent.FACES,probe.parent.TARGET),old)
        options=run.call_args.kwargs
        self.assertEqual(options["cases"],(probe.CASE,));self.assertEqual(options["faces"],(0,2,4,6))
        self.assertEqual(options["target"],probe.TARGET);self.assertEqual(options["experiment"],"saved-native-uv")
        self.assertIn(Path(probe.__file__),options["extra_sources"])


if __name__=="__main__":unittest.main()
