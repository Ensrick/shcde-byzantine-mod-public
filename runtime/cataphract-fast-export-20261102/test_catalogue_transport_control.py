"""Controlled raw/file/reader/native boundaries; no Blender/GPU/.NET execution."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref
import numpy as np

from buffers import NativeFields
import catalogue_transport_control as subject
import catalogue_slice_probe as shared
from catalogue_film_scope import FilmScope
from test_catalogue_slice_probe import fixture as old_fixture


def fixture(*,missing=False,extra=False,read_failure=False,bad_magic=False,changed=False,later_failure=False,**options):
    value=old_fixture(**options);entries=[case+"__face_"+str(face) for case,face in value.pairs]
    plans=[];offset=0
    for index in range(24):
        count=32 if index in (8,20) else 24
        plans.append(NS(width=256,height=10,pixels=2560,
            placements=tuple((entry,2+6*i,2) for i,entry in enumerate(entries[offset:offset+count]))))
        offset+=count
    assert offset==592
    value.plans=plans;value.refs=[];value.reader_calls=0;value.streams=[]
    OriginalSnapshot=value.modules["catalogue_snapshot"].CatalogueSnapshot
    class Snapshot(OriginalSnapshot):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.scratch=Path(args[3])
    OriginalPool=value.modules["catalogue_pool"].capture_class(resident=False)
    class Reader:
        def __init__(self,cap):self.cap=cap
        def read_native(self,paths,extent):
            value.reader_calls+=1
            if read_failure:raise RuntimeError("stock image/file read failure")
            arrays=[array.copy() for array in self.cap.latest]
            if changed:arrays[1][3,3]=np.nextafter(arrays[1][3,3],np.float32(100))
            for path in paths.values():path.unlink()
            for array in arrays:value.refs.append(weakref.ref(array))
            return NativeFields(*arrays)
    class Pool(OriginalPool):
        def __init__(self,snapshot,**kwargs):
            super().__init__(snapshot,**kwargs);self.scratch=snapshot.scratch;self.reader=Reader(self)
        def _owned_field(self,name):
            paths=list(self.scratch.glob("current_"+name+"_*.exr"))
            if len(paths)!=1:raise RuntimeError("Exact owned stock field missing")
            return paths[0]
        def stream_views(self,consume,**settings):
            assert settings["plan_indices"]==(8,20) and "requested" not in settings
            value.streams.append(settings["plan_indices"]);boxes=self._boxes(list(self.entry_views));reports=[]
            for index in (8,20):settings["plan_validator"](index,plans[index],boxes)
            for index in (8,20):
                plan=plans[index];self.stage("before_pool");self.stage("after_pool");self.stage("pre_render")
                if later_failure and self._render_calls==2:raise RuntimeError("third native job failure")
                self._render_calls+=1;self.render_backend.calls+=1
                rgba=np.zeros((plan.height,plan.width,4),np.float32)
                for _,x,y in plan.placements:rgba[y+1:y+3,x+1:x+3]=[2.,.5,.125,1.]
                alpha=rgba[:,:,3].copy();fields=NativeFields(rgba,alpha*np.float32(3.5),alpha,alpha*np.float32(.3))
                for array in fields:array.flags.writeable=False;value.refs.append(weakref.ref(array))
                self.latest=fields
                self.render_backend.record=dict(last_job=dict(sequence=self._render_calls,render_calls=1,finish_calls=1,
                    errors=[],diagnostic_compositor=True,extent=[plan.width,plan.height]))
                for name in ("rgba","zaid","weight","team"):
                    if missing and name=="weight":continue
                    (self.scratch/("current_"+name+"_0096.exr")).write_bytes((b"BAD!" if bad_magic else b"\x76\x2f\x31\x01")+b"synthetic-file-boundary")
                if extra:(self.scratch/"current_foreign_0096.exr").write_bytes(b"foreign")
                self.stage("post_render");self.stage("after_field_read")
                settings["field_observer"](index,plan,boxes,fields)
                for entry,x,y in plan.placements:
                    case,face=self.entry_views[entry];crop=rgba[y:y+4,x:x+4];weight=fields.weight[y:y+4,x:x+4]
                    depth=np.divide(fields.aid[y:y+4,x:x+4],weight,out=np.full((4,4),np.inf,np.float32),where=weight>0)
                    team=fields.team[y:y+4,x:x+4];packet,info=self.encode(crop,depth,team,(2,2));info.update(origin=[2,2],case=case,facing=face)
                    consume(case,face,packet,info,(crop,depth,team),dict(representation="pbr2x"))
                self.stage("after_pool_release");reports.append(dict(render_seconds=.01))
                del fields;self.latest=None
            return dict(views=64,batches=reports)
    OriginalBackend=value.modules["pool_readback"].DirectPoolReadback
    class Backend(OriginalBackend):
        def __init__(self,*args,diagnostic_compositor=False):
            assert diagnostic_compositor is True;super().__init__(*args)
    value.modules.update(catalogue_snapshot=NS(CatalogueSnapshot=Snapshot),catalogue_pool=NS(capture_class=lambda **_:Pool),
        view_batch=NS(plan_batches=lambda *a,**k:plans),pool_readback=NS(DirectPoolReadback=Backend))
    value.sample=lambda:dict(private_bytes=100,working_set_bytes=200,job_peak_commit_bytes=300,job_limit_bytes=subject.MAX_JOB_BYTES)
    value.points={plans[8].placements[0][0]:((3,3),)}
    return value


class PairedTests(unittest.TestCase):
    def run_case(self,value):
        with tempfile.TemporaryDirectory() as directory:
            out,scratch=Path(directory)/"out",Path(directory)/"scratch";out.mkdir();scratch.mkdir()
            plan_sha=shared.digest([shared.plan_receipt(p) for p in value.plans])
            with patch.dict(sys.modules,value.modules),patch.object(shared,"gpu_entry_check",value.gpu_entry), \
                    patch.object(subject,"PLAN_SHA",plan_sha),patch.object(subject,"POINTS",value.points), \
                    contextlib.redirect_stderr(io.StringIO()):
                result=subject.run_control(None,np,out,scratch,lambda *a,**k:None,object(),value.sample)
            return result,[p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()],list(scratch.glob("*.exr"))

    def test_four_same_render_pairs_repeat_twice_one_backend_six_guards(self):
        value=fixture();result,files,leftovers=self.run_case(value)
        self.assertTrue(result["complete"],result);self.assertEqual(result["render_calls"],4)
        self.assertEqual(value.streams,[(8,20),(8,20)])
        self.assertEqual([r["index"] for r in result["films"]],[8,20,8,20])
        self.assertEqual(value.events.count("backend_constructor"),1)
        self.assertEqual(value.events.count("backend_close"),1)
        self.assertEqual(value.events.count("gpu_entry"),1)
        self.assertEqual(result["canonical_verification"]["calls"],6)
        self.assertTrue(result["same_render_all_bit_identical"])
        self.assertTrue(all(r["direct_field_hashes_equal"] and r["stock_field_hashes_equal"] for r in result["repeatability"]))
        self.assertEqual((len(result["packets"]),len(files),value.reader_calls),(128,128,4))
        self.assertGreaterEqual(result["packet_budget_forecast"]["planned_uncompressed_transport_upper_bytes"],128*4*4*12)
        self.assertEqual(leftovers,[]);self.assertFalse(any(p.endswith("npz") for p in files))
        self.assertFalse(result["complete_phase"] or result["complete_bank"] or result["quality_equivalence_verified"])
        self.assertEqual(result["films"][0]["known_points"][0]["direct"]["current_depth_mm"],3500)

    def test_raw_transport_difference_is_completed_diagnostic_never_quality_pass(self):
        result,_,_=self.run_case(fixture(changed=True))
        self.assertTrue(result["complete"],result);self.assertFalse(result["same_render_all_bit_identical"])
        self.assertGreater(result["films"][0]["same_render_differences"]["aid"]["bit_changes"],0)
        self.assertFalse(result["quality_equivalence_verified"])

    def test_missing_extra_or_failed_stock_read_cannot_complete(self):
        for options in (dict(missing=True),dict(extra=True),dict(read_failure=True),dict(bad_magic=True)):
            value=fixture(**options);result,_,leftovers=self.run_case(value)
            with self.subTest(options=options):
                self.assertFalse(result["complete"]);self.assertTrue(leftovers)
                self.assertEqual(result["render_calls"],1)
                self.assertIn("snapshot_close",value.events)

    def test_later_failure_preserves_actual_two_completed_jobs_and_started_third(self):
        result,files,_=self.run_case(fixture(later_failure=True))
        self.assertFalse(result["complete"]);self.assertEqual((result["render_calls"],result["started_render_boundaries"]),(2,3))
        self.assertEqual(len(result["packets"]),64)
        self.assertEqual([r["state"] for r in result["films"]],["COMPLETE","COMPLETE","RENDERING"])

    def test_unacknowledged_backend_blocks_pool_source_deletion(self):
        value=fixture(backend_close_failure=True);result,_,_=self.run_case(value)
        self.assertFalse(result["complete"])
        self.assertNotIn("pool_close",value.events);self.assertNotIn("snapshot_close",value.events)

    def test_input_file_bookend_failure_cannot_complete(self):
        result,_,_=self.run_case(fixture(exit_files_failure=True));self.assertFalse(result["complete"])

    def test_stock_arrays_not_retained_after_successful_callback(self):
        value=fixture();result,_,_=self.run_case(value);self.assertTrue(result["complete"])
        self.assertTrue(all(ref() is None for ref in value.refs))


class PureControls(unittest.TestCase):
    def test_fixed_scope_preserves_first_and_phase_defaults(self):
        self.assertEqual((FilmScope.first().render_count,FilmScope.first().retains_first_hdr),(1,True))
        self.assertEqual((FilmScope.phase().render_count,FilmScope.phase().retains_first_hdr),(24,True))
        self.assertEqual((FilmScope.transport().indices,FilmScope.transport().render_count,FilmScope.transport().retains_first_hdr),((8,20),4,False))

    def test_full_bit_summary_distinguishes_signed_zero_without_numeric_error(self):
        a=np.zeros((2,2),np.float32);b=a.copy();b[0,0]=np.float32(-0.)
        result=subject.compare_fields(np,NativeFields(a,a,a,a),NativeFields(b,b,b,b))
        self.assertEqual(result["aid"]["bit_changes"],1);self.assertEqual(result["aid"]["numeric_changes"],0)

    def test_exact_point_float32_division_current_quantization_and_half_team(self):
        rgba=np.ones((1,1,4),np.float32);a=np.array([[28.771]],np.float32);w=np.ones((1,1),np.float32);t=np.array([[.23388671875]],np.float32)
        result=subject.point_values(np,NativeFields(rgba,a,w,t),0,0)
        self.assertEqual(result["current_depth_mm"],28771);self.assertEqual(result["normalized_team_half_bits"],"337c")

    def test_early_gate_checks_pinned_signature_before_reading_public_flag(self):
        import cycles_readback
        events=[]
        with patch.object(cycles_readback,"official_signature",side_effect=lambda *a:events.append("signature") or {}), \
                patch.object(cycles_readback,"diagnostic_postprocess_proof",side_effect=lambda *a:events.append("public") or dict(qualified=False)):
            proof=subject.early_postprocess(None,None)
        self.assertEqual(events,["signature","public"]);self.assertFalse(proof["public_flag"]["qualified"])

    def test_run_adapter_forwards_same_capability_and_default_omits_keyword(self):
        seen=[];qualification=object()
        def run_slice(*args,experiment_factory,**kwargs):
            return experiment_factory()
        def experiment(*args,**kwargs):return kwargs["backend_factory"]("cap","pbr2x","guard")
        with patch.dict(sys.modules,{"pool_readback":NS(DirectPoolReadback=lambda *a,**k:seen.append(k))}), \
                patch.object(subject.shared,"run_slice",run_slice),patch.object(subject,"PairedTransport",experiment):
            subject.run_control(None,None,None,None,None,None,None)
            subject.run_control(None,None,None,None,None,None,None,postprocess_capability=qualification)
        self.assertEqual(seen[0],dict(diagnostic_compositor=True))
        self.assertIs(seen[1]["postprocess_capability"],qualification)

    def test_current_stop_hold_refuses_before_start_or_native_input(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);argv=["worker","--","--source-ref","a"*40,"--out",str(p/"out"),"--scratch",str(p/"scratch"),"--start-token",str(p/"START")]
            with patch.object(subject.sys,"argv",argv),self.assertRaises(Exception):subject.main()
            self.assertEqual(list(p.iterdir()),[])

    def test_missing_public_flag_publishes_refusal_before_sampler_device_or_snapshot(self):
        import cycles_readback
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);out,scratch=root/"out",root/"scratch"
            argv=["worker","--background","--factory-startup","-t","2","--python-exit-code","1",
                "--debug-cycles","--verbose","3","--python",str(Path(subject.__file__).resolve()),"--",
                "--source-ref","a"*40,"--out",str(out),"--scratch",str(scratch),"--start-token",str(root/"START")]
            def forbidden(*a,**k):raise AssertionError("Heavy/native stage reached after cheap refusal")
            qualification=NS(record=lambda:dict(source_test_capability=True));forwarded=[]
            modules={"hybrid_batch_probe":NS(pin_sources=lambda *a,**k:{},source_paths=lambda:[],current_memory_sampler=forbidden,StageLog=forbidden),
                "assembly_probe":NS(await_budget=lambda *_:subject.MAX_JOB_BYTES),
                "catalogue_thread_role":NS(Cpu1ToGpu2Role=NS(from_start_token=lambda *_:object())),
                "shield_frozen_render":NS(validate_output=lambda a,b:(a,b),DeviceScope=forbidden),
                "gpu_safety_probe":NS(allocation_unit=lambda *_:4096),
                "postprocess_capability":NS(load_postprocess_capability=lambda *a:qualification),
                "bpy":NS(app=NS(background=True,version=(4,4,0),build_hash=b"05377985c527")),"cycles":NS()}
            proof=dict(stock_signature={},public_flag=dict(qualified=False,actual_type="builtins.property"))
            with patch.dict(sys.modules,modules),patch.object(subject.sys,"argv",argv),patch.object(subject,"authorize"), \
                    patch.object(subject,"early_postprocess",return_value=proof), \
                    patch.object(cycles_readback,"diagnostic_postprocess_proof",side_effect=lambda *a,postprocess_capability:
                        forwarded.append(postprocess_capability) or proof["public_flag"]), \
                    self.assertRaisesRegex(RuntimeError,"EARLY REFUSED"):
                subject.main()
            receipt=json.loads((out/"PAIRED_TRANSPORT_CONTROL.json").read_bytes())
            self.assertFalse(receipt["complete"]);self.assertEqual(receipt["early_postprocess_proof"],proof)
            self.assertEqual(forwarded,[qualification])

    def test_changed_closed_capability_refuses_before_heavy_stage_and_preserves_reason(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);out,scratch=root/"out",root/"scratch"
            argv=["worker","--background","--factory-startup","-t","2","--python-exit-code","1",
                "--debug-cycles","--verbose","3","--python",str(Path(subject.__file__).resolve()),"--",
                "--source-ref","a"*40,"--out",str(out),"--scratch",str(scratch),"--start-token",str(root/"START")]
            events=[];signature=dict(build_hash="qualified-stock-signature")
            def forbidden(*a,**k):raise AssertionError("Heavy/native stage reached after capability refusal")
            def reject(hold,actual_signature):
                self.assertEqual(hold,{"source_test_authority":"validated"});self.assertIs(actual_signature,signature)
                events.append("loader");raise RuntimeError("Closed audit SHA changed")
            modules={"hybrid_batch_probe":NS(pin_sources=lambda *a,**k:{},source_paths=lambda:[],current_memory_sampler=forbidden,StageLog=forbidden),
                "assembly_probe":NS(await_budget=lambda *_:subject.MAX_JOB_BYTES),
                "catalogue_thread_role":NS(Cpu1ToGpu2Role=NS(from_start_token=lambda *_:object())),
                "shield_frozen_render":NS(validate_output=lambda a,b:(a,b),DeviceScope=forbidden),
                "gpu_safety_probe":NS(allocation_unit=lambda *_:4096),"postprocess_capability":NS(load_postprocess_capability=reject),
                "bpy":NS(app=NS(background=True,version=(4,4,0),build_hash=b"05377985c527")),"cycles":NS()}
            proof=dict(stock_signature=signature,public_flag=dict(qualified=False))
            with patch.dict(sys.modules,modules),patch.object(subject.sys,"argv",argv), \
                    patch.object(subject,"authorize",return_value={"source_test_authority":"validated"}), \
                    patch.object(subject,"early_postprocess",side_effect=lambda *a:events.append("signature") or proof), \
                    self.assertRaisesRegex(RuntimeError,"EARLY REFUSED"):
                subject.main()
            self.assertEqual(events,["signature","loader"])
            receipt=json.loads((out/"PAIRED_TRANSPORT_CONTROL.json").read_bytes())
            self.assertFalse(receipt["complete"]);self.assertIn("Closed audit SHA changed",receipt["errors"][0])


class LogControls(unittest.TestCase):
    def data(self):
        device="OPTIX_fixture";films=[];text="All OptiX knobs on default.\nBuffer allocate: __sbt, 864 bytes.\n"
        for i in range(4):
            nonce=f"1-{i+10}";films.append(dict(index=(8,20)[i%2],repeat=i//2,log_nonce=nonce))
            text+=f"CAT_CATALOGUE_FILM_BEGIN {nonce}\nPath tracing on: {shared.GPU_NAME} (OptiX) [{device}]\nRendered 64 samples in 0.003 seconds\nCAT_CATALOGUE_FILM_END {nonce}\n"
        return text.encode(),device,films

    def test_four_scoped_native_events_allow_warm_jobs_without_new_sbt(self):
        result=subject.parse_logs(*self.data());self.assertEqual(result["render_calls"],4)
        self.assertEqual([r["index"] for r in result["jobs"]],[8,20,8,20])

    def test_missing_extra_wrong_samples_device_or_nonfinite_timing_refuses(self):
        raw,device,films=self.data()
        for bad in (raw.replace(b"Rendered 64",b"Rendered 32",1),raw.replace(b"OPTIX_fixture",b"CPU",1),
                raw.replace(b"__sbt",b"other"),raw+b"Rendered 64 samples in 0.003 seconds\n",raw.replace(b"0.003",b"1e999",1)):
            with self.assertRaises(RuntimeError):subject.parse_logs(bad,device,films)


if __name__=="__main__":unittest.main()
