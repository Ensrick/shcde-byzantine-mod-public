"""Closed generic-registration evidence for the finite diagnostic consumer.

No native imports or launch authority. Only the fixed three closed documents
are read; actual current Blender/addon qualification belongs to the caller.
"""
import hashlib
import json
from pathlib import Path
import re
import stat

WORK = Path(__file__).resolve().parents[2]/"_work/cataphract-fast-export-20261102"
BUILD = "05377985c527"
PRIMARY_REF = "05377985c527e36f04c241610e7332b7828e0cdf"
ADDON_SHA = {"__init__.py":"8457411094a72d5932f094a58fa51728a1e30881845f0df5bede24eb211f497e",
    "engine.py":"a3f3681d3eb0c31cfaf243a4b0fde0f2b2abc331707a8798d63cfef05071d913"}
PRIMARY_SHA = {"rna_render.cc":"c70e8e1b7cd8efcbd257bfe2d9c3535334473afe45a6f53cc55191ad65450f78",
    "bpy_rna.cc":"32b759272d1fc69f398ed1f467c47651b9c3ff3968e6d0d1b8d8c41724a4d379"}
KEYS = frozenset(("fixedrunId","receiptSha256","supervisionSha256","closedAuditSha256"))
WORKER = "runtime/cataphract-fast-export-20261102/render_postprocess_probe.py"
CONSUMER = "runtime/cataphract-fast-export-20261102/catalogue_transport_control.py"
REPEAT_CONSUMER = "runtime/cataphract-fast-export-20261102/catalogue_repeat_probe.py"
MAX_DOCUMENT = 2**20
_SEAL = object()


class CapabilityError(RuntimeError):
    pass


def need(value, message):
    if not value: raise CapabilityError(message)


def is_sha(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}",value) is not None


def exact_int(value,expected):
    return type(value) is int and value==expected


def _signature(value):
    need(type(value) is dict and set(value)=={"build_hash","addon_sha256"}
        and value["build_hash"]==BUILD and value["addon_sha256"]==ADDON_SHA,
        "Current pinned Blender/addon signature differs from closed qualification")


def _plain(path):
    info=path.lstat()
    need(not path.is_symlink() and not (getattr(info,"st_file_attributes",0) &
        getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400)),"Capability path is a redirected input")


def _raw(path, expected):
    _plain(path)
    need(path.is_file() and 0<path.stat().st_size<=MAX_DOCUMENT,"Bounded capability document required")
    with path.open("rb") as stream: raw=stream.read(MAX_DOCUMENT+1)
    need(0<len(raw)<=MAX_DOCUMENT and hashlib.sha256(raw).hexdigest()==expected,
        "Closed capability document changed: "+path.name)
    return raw


def _pairs(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,"Duplicate capability JSON key")
        result[key]=value
    return result


def _json(raw):
    def constant(value): raise CapabilityError("Nonfinite capability JSON")
    value=json.loads(raw,object_pairs_hook=_pairs,parse_constant=constant)
    need(type(value) is dict,"Capability document must be an object")
    return value


def _controls(report):
    rows=report.get("controls")
    need(type(rows) is list and len(rows)==3,"Exactly three native registration controls required")
    payloads=[]
    for row,(label,declared,expected) in zip(rows,(("omitted",None,True),("true",True,True),("false",False,False))):
        need(type(row) is dict and row.get("control")==label and row.get("declared") is declared
            and row.get("expected_instance_value") is expected and row.get("complete") is True
            and row.get("errors")==[] and row.get("cleanup_errors")==[]
            and type(row.get("render_calls")) is int and row["render_calls"]==1
            and row.get("result_delivered") is True,"Incomplete or reordered native control")
        observations=row.get("observations")
        need(type(observations) is list and 1<=len(observations)<=32,"Finite live RNA observations required")
        for observation in observations:
            need(type(observation) is dict and observation.get("actual_type")=="bool"
                and observation.get("actual_value") is expected
                and type(observation.get("class_id")) is int and observation["class_id"]>0
                and type(observation.get("registered_class_id")) is int
                and observation["registered_class_id"]==observation["class_id"]
                and observation.get("rna_identifier")=="CAT_POSTPROCESS_"+label.upper(),
                "Actual native instance/registered class flag differs")
        need({"update","render"}<={item.get("phase") for item in observations},"Native callback observations missing")
        cleanup=row.get("cleanup",{})
        need(all(cleanup.get(key) is True for key in ("complete","protected_main_and_source_exact",
            "context_exact","stock_registration_preserved","owned_classes_unregistered"))
            and type(cleanup.get("remaining_owned_source_ids")) is int
            and cleanup["remaining_owned_source_ids"]==0,"Native control cleanup unqualified")
        if expected:
            image=row.get("scalar_exr",{})
            need(image.get("header")==dict(channel="V",pixel_type="FLOAT32",film=[4,4],compression="ZIP")
                and image.get("readback_exact") is True and exact_int(image.get("rgba_pixels"),16)
                and type(image.get("bytes")) is int and 0<image["bytes"]<=MAX_DOCUMENT
                and is_sha(image.get("sha256")) and is_sha(image.get("float32_payload_sha256")),
                "Actual scalar EXR/header/readback proof missing")
            payloads.append(image["float32_payload_sha256"])
        else:
            need(row.get("file_output_absent") is True and "scalar_exr" not in row,
                "Disabled postprocess wrote a file")
    need(payloads[0]==payloads[1],"Enabled controls have different decoded payloads")


def _validate(report, supervision, audit, hashes, run_id):
    native_build=dict(version=[4,4,0],build_hash=BUILD)
    need(report.get("schema")=="cat-render-postprocess-capability/1" and report.get("complete") is True
        and report.get("errors")==[] and report.get("cleanup_errors")==[] and report.get("film")==[4,4]
        and report.get("native_build")==native_build and report.get("registration_source_ref")==PRIMARY_REF,
        "Native postprocess capability receipt is incomplete or incompatible")
    need(all(type(value) is int for value in report["native_build"]["version"])
        and exact_int(report.get("hard_job_bytes"),2**29)
        and exact_int(report.get("resident_estimate_bytes"),2**28),"Exact native build/CPU fixture limits required")
    need(all(report.get(key) is False for key in ("source_assets_loaded","cycles_imported_or_delegated",
        "stock_class_mutated","actual_stock_instance_observed","quality_equivalence_verified","complete_bank","installed"))
        and type(report.get("gpu_queries")) is int and report["gpu_queries"]==0,
        "Capability exceeds generic CPU registration scope")
    _controls(report)
    need(supervision.get("schema")=="cat-fast-pilot-supervision/1"
        and supervision.get("state")=="EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED"
        and exact_int(supervision.get("exitCode"),0) and supervision.get("cleanupErrors")==[]
        and supervision.get("error") is None and supervision.get("reason") is None
        and supervision.get("ownedJobCloseCompleted") is True and supervision.get("startedTokenIssued") is True
        and exact_int(supervision.get("hardJobCommitLimitBytes"),2**29)
        and exact_int(supervision.get("admissionResidentEstimateBytes"),2**28)
        and type(supervision.get("timeoutSeconds")) in (int,float) and supervision["timeoutSeconds"]==30
        and exact_int(supervision.get("blenderThreads"),1)
        and supervision.get("workerRuntime")=="blender"
        and supervision.get("installed") is False and supervision.get("bankWriter") is False
        and supervision.get("physicalPrestartCreditEnabled") is False
        and supervision.get("cyclesAllocationLog",{}).get("enabled") is False,
        "Closed bounded CPU supervisor qualification required")
    source=report.get("source_ref")
    need(type(source) is str and re.fullmatch("[0-9a-f]{40}",source),"Committed fixture source required")
    start=supervision.get("startToken",{})
    need(start.get("schema")=="cat-fast-pilot-start/1" and start.get("pid")==supervision.get("pid")
        and type(start.get("pid")) is int and start["pid"]>0 and exact_int(start.get("jobCommitLimitBytes"),2**29)
        and exact_int(start.get("blenderThreads"),1),"Native START/Job identity differs")
    from work_envelope import WorkEnvelope
    envelope=WorkEnvelope(supervision.get("workEnvelope"))
    need(envelope.profile.schema=="cat-tiny-cpu-work-envelope/1" and set(envelope.workers)=={WORKER}
        and report.get("source_files",{}).get(WORKER,{}).get("sha256")==envelope.workers[WORKER],
        "Fixture worker/source authority differs")
    envelope.validate_pilot(WORKER,envelope.workers[WORKER],budget=2**29,resident=2**28,
        timeout=30,blender_threads=1,cycles_allocation_log=False)
    argv=supervision.get("argv")
    need(type(argv) is list and all(type(value) is str for value in argv)
        and argv.count("--source-ref")==argv.count("--out")==argv.count("--start-token")==1,
        "Fixed supervised fixture argv required")
    run=WORK.resolve()/run_id
    need(argv[argv.index("--source-ref")+1]==source
        and Path(argv[argv.index("--out")+1]).resolve()==run/"numeric"
        and Path(argv[argv.index("--start-token")+1]).resolve()==run/"START",
        "Fixture source/output/START argv differs from fixed run")
    need(audit.get("schema")=="cat-render-postprocess-closed-audit/1" and audit.get("complete") is True
        and audit.get("audit_errors")==[] and audit.get("receipt_sha256")==hashes[0]
        and audit.get("supervision_sha256")==hashes[1] and audit.get("source_ref")==source
        and audit.get("native_build")==native_build and audit.get("primary_source_ref")==PRIMARY_REF
        and audit.get("primary_source_sha256")==PRIMARY_SHA and audit.get("generic_registration_only") is True
        and audit.get("actual_stock_instance_observed") is False
        and audit.get("quality_equivalence_verified") is False and audit.get("complete_bank") is False
        and audit.get("run")=="_work/cataphract-fast-export-20261102/"+run_id,
        "Independent closed audit/build/primary-source binding differs")
    closed=audit.get("closure",{});sources=audit.get("source_checks",{})
    need(all(closed.get(key) is True for key in ("start_matches_supervision","both_pids_absent_at_audit",
        "owned_job_close_completed","root_freeze_matches_run"))
        and exact_int(closed.get("supervisor_exit_code"),0) and closed.get("cleanup_errors")==[]
        and closed.get("root_freeze_state")=="CLOSED" and closed.get("worker_pid")==start["pid"]
        and sources.get("all_exact") is True and sources.get("root_changed_inputs")==[],
        "Closed source/START/Root bookends are incomplete")


class PostprocessCapability:
    """Immutable, factory-minted proof; rechecks perform fresh bounded reads."""
    __slots__=("_seal","_paths","_hashes","_run_id")
    def __init__(self): raise TypeError("Use load_postprocess_capability")
    def __setattr__(self,name,value): raise AttributeError("Immutable postprocess capability")
    def __delattr__(self,name): raise AttributeError("Immutable postprocess capability")
    @property
    def paths(self):
        require_capability(self);return self._paths
    def record(self):
        require_capability(self)
        return dict(fixedrunId=self._run_id,receiptSha256=self._hashes[0],supervisionSha256=self._hashes[1],
            closedAuditSha256=self._hashes[2],generic_registration_only=True,actual_stock_instance_observed=False)
    def recheck(self,signature):
        require_capability(self);_signature(signature)
        for parent in (self._paths[0].parent,self._paths[1].parent):_plain(parent)
        for path,expected in zip(self._paths,self._hashes):_raw(path,expected)
        return self.record()


def require_capability(value):
    need(type(value) is PostprocessCapability and getattr(value,"_seal",None) is _SEAL,
        "Factory-qualified postprocess capability required")
    return value


def load_postprocess_capability(hold,signature):
    """Load only the reviewed role's four-key binding; no path/runtime selectors."""
    from work_envelope import WorkEnvelope
    envelope=WorkEnvelope.from_hold(hold)
    need((envelope.profile.schema=="cat-actor-transport-control-work-envelope/1"
        and set(envelope.workers)=={CONSUMER})
        or (envelope.profile.schema=="cat-actor-repeat-control-work-envelope/1"
            and set(envelope.workers)=={REPEAT_CONSUMER} and hold.get("splitAOVStock") is True),
        "Only finite transport or explicit split-AOV repeat diagnostics may consume this qualification")
    _signature(signature)
    binding=hold.get("postprocessCapability")
    need(type(binding) is dict and set(binding)==KEYS,"Exact postprocessCapability binding required")
    run_id=binding["fixedrunId"]
    need(type(run_id) is str and re.fullmatch("postprocess_api_[0-9]{8}T[0-9]{6}Z",run_id),"Fixed capability run identity required")
    hashes=tuple(binding[key] for key in ("receiptSha256","supervisionSha256","closedAuditSha256"))
    need(all(is_sha(value) for value in hashes),"Exact closed capability SHA pins required")
    root=WORK.resolve();run=root/run_id
    _plain(run);_plain(run/"numeric")
    paths=(run/"numeric/RENDER_POSTPROCESS_CAPABILITY.json",run/"SUPERVISION.json",run/"CLOSED_AUDIT.json")
    need(all(path.resolve().is_relative_to(run.resolve()) for path in paths),"Capability evidence escaped its fixed run")
    values=tuple(_json(_raw(path,expected)) for path,expected in zip(paths,hashes))
    _validate(*values,hashes,run_id)
    result=object.__new__(PostprocessCapability)
    for key,value in (("_seal",_SEAL),("_paths",paths),("_hashes",hashes),("_run_id",run_id)):
        object.__setattr__(result,key,value)
    return result
