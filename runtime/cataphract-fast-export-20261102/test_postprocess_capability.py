"""Controlled closed-document boundary; no Blender or native qualification."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import postprocess_capability as subject
from test_work_envelope import authority,transport_authority

SIGNATURE=dict(build_hash=subject.BUILD,addon_sha256=dict(subject.ADDON_SHA))
RUN="postprocess_api_20261105T065434Z"


class Fixture:
    def __init__(self,root):
        self.root=root;self.run=root/RUN;(self.run/"numeric").mkdir(parents=True,exist_ok=True)
        controls=[]
        for label,declared,expected in (("omitted",None,True),("true",True,True),("false",False,False)):
            row=dict(control=label,declared=declared,expected_instance_value=expected,complete=True,
                errors=[],cleanup_errors=[],render_calls=1,result_delivered=True,
                observations=[dict(phase=phase,class_id=42,registered_class_id=42,
                    rna_identifier="CAT_POSTPROCESS_"+label.upper(),actual_type="bool",actual_value=expected)
                    for phase in ("update","render")],
                cleanup=dict(complete=True,protected_main_and_source_exact=True,context_exact=True,
                    stock_registration_preserved=True,owned_classes_unregistered=True,remaining_owned_source_ids=0))
            if expected:
                row["scalar_exr"]=dict(header=dict(channel="V",pixel_type="FLOAT32",film=[4,4],compression="ZIP"),
                    readback_exact=True,rgba_pixels=16,bytes=500,sha256=("1" if label=="omitted" else "2")*64,
                    float32_payload_sha256="3"*64)
            else:row["file_output_absent"]=True
            controls.append(row)
        self.report=dict(schema="cat-render-postprocess-capability/1",complete=True,controls=controls,
            errors=[],cleanup_errors=[],film=[4,4],native_build=dict(version=[4,4,0],build_hash=subject.BUILD),
            registration_source_ref=subject.PRIMARY_REF,source_assets_loaded=False,cycles_imported_or_delegated=False,
            stock_class_mutated=False,actual_stock_instance_observed=False,quality_equivalence_verified=False,
            complete_bank=False,installed=False,gpu_queries=0,source_ref="a"*40,
            hard_job_bytes=2**29,resident_estimate_bytes=2**28,source_files={subject.WORKER:dict(sha256="8"*64)})
        cpu=authority();cpu["allowedWorkers"]=[dict(path=subject.WORKER,sha256="8"*64)]
        self.supervision=dict(schema="cat-fast-pilot-supervision/1",state="EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED",
            exitCode=0,cleanupErrors=[],error=None,reason=None,ownedJobCloseCompleted=True,startedTokenIssued=True,
            hardJobCommitLimitBytes=2**29,admissionResidentEstimateBytes=2**28,timeoutSeconds=30.,blenderThreads=1,
            workerRuntime="blender",cyclesAllocationLog=dict(enabled=False),installed=False,bankWriter=False,
            physicalPrestartCreditEnabled=False,pid=123,workEnvelope=cpu,
            startToken=dict(schema="cat-fast-pilot-start/1",pid=123,jobCommitLimitBytes=2**29,blenderThreads=1),
            argv=["--source-ref","a"*40,"--out",str(self.run/"numeric"),"--start-token",str(self.run/"START")])
        self.audit=dict(schema="cat-render-postprocess-closed-audit/1",complete=True,audit_errors=[],
            source_ref="a"*40,native_build=deepcopy(self.report["native_build"]),primary_source_ref=subject.PRIMARY_REF,
            primary_source_sha256=dict(subject.PRIMARY_SHA),generic_registration_only=True,
            actual_stock_instance_observed=False,quality_equivalence_verified=False,complete_bank=False,
            run="_work/cataphract-fast-export-20261102/"+RUN,
            closure=dict(start_matches_supervision=True,both_pids_absent_at_audit=True,
                owned_job_close_completed=True,root_freeze_matches_run=True,supervisor_exit_code=0,
                cleanup_errors=[],root_freeze_state="CLOSED",worker_pid=123),
            source_checks=dict(all_exact=True,root_changed_inputs=[]),
            warnings=[dict(native_allocator_zero_leakage_proven=False)])
        self.write()

    def write(self):
        paths=(self.run/"numeric/RENDER_POSTPROCESS_CAPABILITY.json",self.run/"SUPERVISION.json",self.run/"CLOSED_AUDIT.json")
        raws=[json.dumps(value).encode() for value in (self.report,self.supervision)]
        self.audit.update(receipt_sha256=hashlib.sha256(raws[0]).hexdigest(),supervision_sha256=hashlib.sha256(raws[1]).hexdigest())
        raws.append(json.dumps(self.audit).encode())
        for path,raw in zip(paths,raws):path.write_bytes(raw)
        self.hold=dict(schema="cat-export-resource-safety-hold/1",active=False,workEnvelope=transport_authority(),
            postprocessCapability=dict(fixedrunId=RUN,**{key:hashlib.sha256(raw).hexdigest() for key,raw in
                zip(("receiptSha256","supervisionSha256","closedAuditSha256"),raws)}))
        return paths


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.fixture=Fixture(self.root)
        self.patch=patch.object(subject,"WORK",self.root);self.patch.start();self.addCleanup(self.patch.stop)

    def load(self):return subject.load_postprocess_capability(self.fixture.hold,deepcopy(SIGNATURE))

    def test_closed_three_controls_mint_immutable_detached_capability(self):
        cap=self.load();self.assertIs(type(cap),subject.PostprocessCapability)
        self.assertEqual(cap.paths,self.fixture.write())
        self.assertEqual(cap.recheck(SIGNATURE),cap.record())
        self.assertFalse(cap.record()["actual_stock_instance_observed"])
        before=cap.record();self.fixture.hold["postprocessCapability"]["receiptSha256"]="0"*64
        self.assertEqual(cap.record(),before)
        with self.assertRaises(AttributeError):cap._run_id="foreign"
        for name in ("_paths","_hashes","_run_id","_seal"):
            with self.subTest(deleted=name),self.assertRaises(AttributeError):delattr(cap,name)
        with self.assertRaises(TypeError):subject.PostprocessCapability()
        for forged in (True,{},object(),object.__new__(subject.PostprocessCapability)):
            with self.subTest(forged_type=type(forged)),self.assertRaises(subject.CapabilityError):
                subject.require_capability(forged)

    def test_signature_must_match_before_evidence_io(self):
        for signature in (None,{},dict(SIGNATURE,build_hash="other"),
                dict(SIGNATURE,addon_sha256={}),dict(SIGNATURE,extra=True)):
            with self.subTest(signature=signature),patch.object(subject,"_raw",side_effect=AssertionError("no IO")):
                with self.assertRaises(subject.CapabilityError):subject.load_postprocess_capability(self.fixture.hold,signature)

    def test_exact_binding_paths_and_only_reviewed_consumer_role(self):
        original=deepcopy(self.fixture.hold)
        changes=[dict(original,active=True),dict(original,workEnvelope=authority()),dict(original,postprocessCapability={})]
        for key in original["postprocessCapability"]:
            row=deepcopy(original);row["postprocessCapability"].pop(key);changes.append(row)
        for value in ("../escape","postprocess_api_20261105T065434Z/other",False):
            row=deepcopy(original);row["postprocessCapability"]["fixedrunId"]=value;changes.append(row)
        row=deepcopy(original);row["postprocessCapability"]["path"]="arbitrary";changes.append(row)
        for value in ("A"*64,"0"*63,1,None):
            row=deepcopy(original);row["postprocessCapability"]["receiptSha256"]=value;changes.append(row)
        for row in changes:
            with self.subTest(row=row),self.assertRaises((subject.CapabilityError,ValueError)):
                subject.load_postprocess_capability(row,SIGNATURE)

    def test_fresh_rechecks_refuse_each_changed_missing_or_redirected_document(self):
        for index in range(3):
            self.fixture.write();cap=self.load();path=cap.paths[index]
            path.write_bytes(path.read_bytes()+b" ")
            with self.subTest(index=index),self.assertRaises(subject.CapabilityError):cap.recheck(SIGNATURE)
        self.fixture.write();cap=self.load();cap.paths[0].unlink()
        with self.assertRaises(OSError):cap.recheck(SIGNATURE)
        self.fixture.write()
        with patch.object(Path,"is_symlink",return_value=True),self.assertRaises(subject.CapabilityError):self.load()

    def test_incomplete_controls_flags_cleanup_scope_and_payloads_never_mint(self):
        mutators=(lambda f:f.report.update(complete=False),lambda f:f.report.update(gpu_queries=1),
            lambda f:f.report.update(actual_stock_instance_observed=True),lambda f:f.report.update(quality_equivalence_verified=True),
            lambda f:f.report["native_build"].update(version=[4,4,False]),
            lambda f:f.report["controls"].reverse(),lambda f:f.report["controls"][0].update(declared=True),
            lambda f:f.report["controls"][0]["observations"][0].update(actual_value=1),
            lambda f:f.report["controls"][0]["observations"][0].update(registered_class_id=43),
            lambda f:f.report["controls"][0]["cleanup"].update(context_exact=False),
            lambda f:f.report["controls"][1]["scalar_exr"].update(float32_payload_sha256="4"*64),
            lambda f:f.report["controls"][2].update(file_output_absent=False),
            lambda f:f.report["controls"][0].update(render_calls=True))
        for mutate in mutators:
            self.fixture=Fixture(self.root);mutate(self.fixture);self.fixture.write()
            with self.subTest(mutate=mutate),self.assertRaises(subject.CapabilityError):self.load()

    def test_supervision_start_source_audit_and_primary_bindings_are_required(self):
        mutators=(lambda f:f.supervision.update(ownedJobCloseCompleted=False),
            lambda f:f.supervision.update(exitCode=False),lambda f:f.supervision.update(blenderThreads=True),
            lambda f:f.supervision["startToken"].update(pid=124),
            lambda f:f.supervision.update(workerRuntime="python"),lambda f:f.supervision["argv"].__setitem__(3,"elsewhere"),
            lambda f:f.report["source_files"][subject.WORKER].update(sha256="9"*64),
            lambda f:f.audit.update(complete=False),lambda f:f.audit.update(audit_errors=["fault"]),
            lambda f:f.audit["primary_source_sha256"].update({"rna_render.cc":"0"*64}),
            lambda f:f.audit["closure"].update(both_pids_absent_at_audit=False),
            lambda f:f.audit["source_checks"].update(root_changed_inputs=["changed"]))
        for mutate in mutators:
            self.fixture=Fixture(self.root);mutate(self.fixture);self.fixture.write()
            with self.subTest(mutate=mutate),self.assertRaises((subject.CapabilityError,ValueError)):self.load()

    def test_document_byte_bounds_duplicates_and_nonfinite_json_refuse(self):
        path=self.fixture.write()[0];path.write_bytes(b"x"*(subject.MAX_DOCUMENT+1))
        with self.assertRaises(subject.CapabilityError):self.load()
        for raw in (b'{"a":1,"a":2}',b'{"value":NaN}',b'[]'):
            with self.subTest(raw=raw),self.assertRaises(subject.CapabilityError):subject._json(raw)


if __name__=="__main__":unittest.main()
