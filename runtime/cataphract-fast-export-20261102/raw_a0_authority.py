"""Explicit typed one-capture permission. No ambient activation or HOLD override.

Only resource_safety.require_released_hold(authority=exact_object) may expose
the detached effective record. Ordinary callers still obey canonical HOLD.
Reads revalidate; permissions are consumed at precise owned admission points.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

from raw_float_mode import need, parsed, pin, pinned, read_regular, load_pinned_module, closed_a0_for_repeat

GIB = 2**30
ROLES = ("parent", "controller", "worker")
STEPS = {"parent": ("outer-job", "controller-spawn"),
         "controller": ("inner-job", "START"), "worker": ("capture",)}


def verify_pin(row, maximum=256*1024**2):
    need(type(row) is dict and set(row)=={"path","bytes","sha256"}
         and type(row["bytes"]) is int and 0 < row["bytes"] <= maximum
         and type(row["sha256"]) is str and len(row["sha256"])==64, "Exact bounded authority pin")
    path=Path(row["path"])
    need(path.is_absolute() and path.resolve()==path and not path.is_symlink(), "Exact authority file path")
    before=path.stat()
    need(before.st_size==row["bytes"], "Authority input extent changed")
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        opened=os.fstat(stream.fileno())
        need((opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns)
             ==(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns), "Authority input open identity")
        while block:=stream.read(1024*1024):digest.update(block)
        after=os.fstat(stream.fileno())
    latest=path.stat()
    identity=lambda value:(value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns)
    need(identity(before)==identity(after)==identity(latest) and digest.hexdigest()==row["sha256"],
         "Authority input/source/executable changed")


@dataclass(frozen=True)
class ProcessIdentity:
    pid: int
    creation_filetime: int
    def __post_init__(self):
        need(type(self.pid) is int and self.pid>0 and type(self.creation_filetime) is int
             and self.creation_filetime>0, "Exact positive process identity")
    @classmethod
    def read(cls,value):
        need(type(value) is dict and set(value)=={"pid","creationFileTime"}, "Exact process identity record")
        return cls(value["pid"],value["creationFileTime"])
    def record(self):return dict(pid=self.pid,creationFileTime=self.creation_filetime)


@dataclass(frozen=True)
class A0Invocation:
    role: str
    nonce: str
    source_ref: str
    run_root: str
    current: ProcessIdentity
    parent: ProcessIdentity
    executable_path: str
    entry_path: str
    spec_path: str
    arguments: tuple


class A0ProcessBinding:
    """Retains parent identity; never owns or closes a Job/current pseudo-handle.

    Runtime callers use the already qualified pinned Native/RetainedProcess.
    Scalar controls may name an explicit fake native source pin; no OS proof is
    inferred from those controls. No callback transaction API is exposed.
    """
    def __init__(self,api,current_handle,parent_proof,native_pin):
        verify_pin(native_pin)
        need(Path(type(api).__init__.__code__.co_filename).resolve()==Path(native_pin["path"]),
             "Exact reviewed native identity implementation")
        need(Path(type(api).process_image.__code__.co_filename).resolve()==Path(native_pin["path"]),
             "Exact reviewed native image implementation")
        self.api,self.current_handle,self.parent_proof=api,current_handle,parent_proof
        self.native_pin=dict(native_pin)
        self.closed=False
        self._executable_lease=None
        self._executable_pin=None
        self._executable_helper_pin=None
    def observe(self):
        need(not self.closed and self.parent_proof.poll() is None, "Retained authority parent must remain live")
        current=ProcessIdentity.read(self.api.identity(self.current_handle))
        parent=ProcessIdentity.read(self.api.identity(self.parent_proof.handle))
        need(parent==ProcessIdentity.read(self.parent_proof.identity), "Retained authority parent identity changed")
        return current,parent
    def observe_executable(self,current):
        # The embedded interpreter's sys.executable need not name the host image.
        # Query the borrowed current-process handle; the pinned helper checks
        # creation identity before/after without acquiring another native handle.
        need(not self.closed and type(current) is ProcessIdentity,
             "Exact current OS executable creation identity")
        image=self.api.process_image(self.current_handle)
        need(type(image) is dict and set(image)=={"identity","path","queryFlags","reportedCharacters"}
             and type(image["queryFlags"]) is int and image["queryFlags"]==0
             and type(image["reportedCharacters"]) is int and 0<image["reportedCharacters"]<32768,
             "Exact current OS executable image record")
        need(ProcessIdentity.read(image["identity"])==current,
             "Exact current OS executable creation identity")
        raw=image["path"]
        need(type(raw) is str and "\0" not in raw and Path(raw).is_absolute()
             and len(raw.encode("utf-16-le",errors="surrogatepass"))==2*image["reportedCharacters"],
             "Exact absolute OS executable path")
        return str(Path(raw).resolve())
    def prepare_executable_lease(self,pin,helper_pin):
        need(not self.closed and self._executable_lease is None,"One executable lease per live A0 binding")
        verify_pin(helper_pin,256*1024)
        helper=load_pinned_module(helper_pin,"cat_raw_a0_executable_lease")
        need(Path(helper.FileApi.__init__.__code__.co_filename).resolve()==Path(helper_pin["path"])
             and Path(helper.ExecutableLease.__init__.__code__.co_filename).resolve()==Path(helper_pin["path"]),
             "Exact reviewed executable lease implementation")
        api=helper.FileApi()
        self._executable_pin=dict(pin)
        self._executable_helper_pin=dict(helper_pin)
        # Arm ownership BEFORE __init__: its own failure cleanup can fail too.
        self._executable_lease=object.__new__(helper.ExecutableLease)
        helper.ExecutableLease.__init__(self._executable_lease,api,pin)
    def check_executable(self,pin):
        need(not self.closed and pin==self._executable_pin and self._executable_lease is not None,
             "Exact live A0 executable lease")
        self._executable_lease.check(pin)
    def close(self):
        need(not self.closed,"Authority parent proof already retired")
        self.closed=True
        pending=None
        if self._executable_lease is not None:
            try:
                lease=self._executable_lease
                if getattr(lease,"close_attempted",False):
                    need(getattr(lease,"closed",False),"Previous executable lease close failed; no hidden retry")
                else:lease.close()
            except BaseException as error:pending=error
        # File failure must never skip the independently retained parent proof.
        try:self.parent_proof.close()
        except BaseException as error:
            if pending is None:pending=error
            else:pending.add_note("Independent A0 parent proof close: "+repr(error))
        if pending is not None:raise pending


class RawA0Authority:
    @classmethod
    def prepare(cls,path,expected_sha256,*,invocation,binding,work_envelope_type,canonical_hold_path):
        need(cls is RawA0Authority and type(invocation) is A0Invocation and type(binding) is A0ProcessBinding,
             "Exact typed A0 authority inputs")
        result=object.__new__(cls)
        result._binding=binding
        result._retired=False
        result._close_error=None
        # Exact typed inputs transfer proof ownership, including failed prepare.
        try:
            result._path=Path(path).resolve()
            result._pin=pin(result._path,128*1024)
            need(result._pin["sha256"]==expected_sha256,"Exact external A0 authority hash")
            result._record=parsed(read_regular(result._path,128*1024))
            result._invocation=invocation
            result._parser=work_envelope_type
            result._canonical=Path(canonical_hold_path).resolve()
            result._claim_pin=None
            result._consumed=()
            result._validate()
            return result
        except BaseException as error:
            try:result.close()
            except BaseException as cleanup:error.add_note("Failed A0 preparation cleanup: "+repr(cleanup))
            raise

    @property
    def role(self):return self._invocation.role
    @property
    def authority_pin(self):return dict(self._pin)
    @property
    def nonce(self):return self._record["nonce"]
    @property
    def spec_pin(self):return dict(self._record["spec"])
    @property
    def run_root(self):return self._record["runRoot"]
    @property
    def capture_label(self):return self._record["captureLabel"]
    @property
    def prior_closed_pin(self):
        if self.capture_label == "A0":return None
        return dict(parsed(pinned(self._record["spec"], 32768))["priorClosedProof"])
    @property
    def prior_root_pin(self):
        return None if self.capture_label == "A0" else dict(self._record["priorRootResult"])

    def _claim_path(self,role):
        return Path(self._record["controlRoot"])/("raw-a0-"+role+".claim.json")

    def _verify_executable(self,row):
        worker=self._record["roles"]["worker"]["executable"]
        if row!=worker:
            verify_pin(row)  # Python/other approved executables remain fully fresh.
        elif self._binding._executable_lease is not None:
            self._binding.check_executable(row)
        else:
            # First prepare validates every non-executable guard before locking.
            # Exact bytes are then hashed through the acquired handle at the end.
            need(type(row) is dict and set(row)=={"path","bytes","sha256"}
                 and type(row["bytes"]) is int and 0<row["bytes"]<=256*1024**2
                 and type(row["sha256"]) is str and len(row["sha256"])==64,"Exact bounded authority pin")
            path=Path(row["path"])
            need(path.is_absolute() and path.resolve()==path and not path.is_symlink(),"Exact authority file path")
            need(path.stat().st_size==row["bytes"],"Authority input extent changed")

    def _validate(self):
        need(not self._retired and pin(self._path,128*1024)==self._pin,"A0 authority retired or replaced")
        r=self._record;i=self._invocation
        fields={"schema","nonce","sourceRef","runRoot","controlRoot","createdUtc",
            "expiresUtc","canonicalHold","rootGuardian","roles","spec","nativePrimitives","sourcePins","effectiveHold",
            "captureLabel","maximumCaptures","scope"}
        need(type(r) is dict, "Exact one-A0 authority schema")
        a0=(r.get("schema")=="cat-raw-a0-authority/1" and set(r)==fields and r.get("captureLabel")=="A0")
        a1=(r.get("schema")=="cat-raw-a1-authority/1" and set(r)==fields|{"priorRootResult"}
            and r.get("captureLabel")=="A1")
        need((a0 or a1) and type(r["maximumCaptures"]) is int and r["maximumCaptures"]==1,
             "Exact one-A1 authority schema" if r.get("schema")=="cat-raw-a1-authority/1" else "Exact one-A0 authority schema")
        need(i.role in ROLES and type(i.arguments) is tuple and all(type(a) is str for a in i.arguments)
             and type(r["nonce"]) is str and len(r["nonce"])==32 and all(c in "0123456789abcdef" for c in r["nonce"])
             and r["nonce"]==i.nonce and type(r["sourceRef"]) is str and len(r["sourceRef"])==40
             and all(c in "0123456789abcdef" for c in r["sourceRef"]) and r["sourceRef"]==i.source_ref,
             "Exact authority role/nonce/source reference")
        now=datetime.now(timezone.utc)
        created=datetime.fromisoformat(r["createdUtc"].replace("Z","+00:00"))
        expires=datetime.fromisoformat(r["expiresUtc"].replace("Z","+00:00"))
        need(created.tzinfo is not None and expires.tzinfo is not None and created<=now<expires
             and 0 < (expires-created).total_seconds() <= 420,"Finite current A0 lifetime")
        run=Path(r["runRoot"]);control=Path(r["controlRoot"])
        need(run.is_absolute() and run.resolve()==run and str(run)==i.run_root and control.is_absolute()
             and control.resolve()==control and control.is_dir() and not control.is_symlink()
             and run!=control and not run.is_relative_to(control) and not control.is_relative_to(run),
             "Exact disjoint owned A0 run/control roots")
        work=self._canonical.parents[2]/"_work"
        need(run.is_relative_to(work) and control.is_relative_to(work) and run!=work and control!=work,
             "A0 claims/run must stay in the exact repository owned work root")
        verify_pin(r["canonicalHold"],32768)
        need(Path(r["canonicalHold"]["path"])==self._canonical,"Canonical HOLD path cannot be redirected")
        canonical=parsed(read_regular(self._canonical,32768))
        need(canonical.get("schema")=="cat-export-resource-safety-hold/1" and canonical.get("active") is True,
             "Canonical HOLD must remain active and pinned")
        need(type(r["roles"]) is dict and set(r["roles"])==set(ROLES),"Exact finite process roles")
        for approved_role in r["roles"].values():
            need(type(approved_role) is dict and set(approved_role)=={"entry","executable","arguments"}
                 and type(approved_role["arguments"]) is list and len(approved_role["arguments"])<=256
                 and all(type(a) is str and len(a)<=4096 for a in approved_role["arguments"]),
                 "Exact bounded approved source/argv for every role")
            verify_pin(approved_role["entry"])
            self._verify_executable(approved_role["executable"])
        role=r["roles"][i.role]
        need(type(role) is dict and set(role)=={"entry","executable","arguments"},"Exact approved role source/argv")
        verify_pin(role["entry"])
        self._verify_executable(role["executable"])
        verify_pin(r["nativePrimitives"])
        need(Path(i.entry_path)==Path(role["entry"]["path"]) and Path(i.executable_path)==Path(role["executable"]["path"])
             and self._binding.native_pin==r["nativePrimitives"],"Exact actual executable/source/native pins")
        need(type(role["arguments"]) is list and all(type(a) is str for a in role["arguments"]),"Exact approved argv")
        substitutions={"@AUTHORITY_FILE@":str(self._path),"@AUTHORITY_SHA256@":self._pin["sha256"]}
        expected=tuple(substitutions.get(a,a) for a in role["arguments"])
        need(expected==i.arguments,"Actual argv differs from finite A0 role")
        need(type(r["sourcePins"]) is list and 1<=len(r["sourcePins"])<=128,"Bounded approved source closure")
        paths=set()
        for row in r["sourcePins"]:
            verify_pin(row)
            need(row["path"] not in paths,"Duplicate source pin")
            paths.add(row["path"])
        need(str(Path(__file__).resolve()) in paths and role["entry"]["path"] in paths,
             "Executed authority helper and role source must be pinned")
        need(all(value["entry"]["path"] in paths for value in r["roles"].values()),
             "Every executed role source must belong to the approved closure")
        verify_pin(r["spec"],32768)
        need(Path(r["spec"]["path"])==Path(i.spec_path),"Exact A0 spec identity")
        spec=parsed(read_regular(i.spec_path,32768))
        if a0:
            need(spec["schema"]=="cat-raw-float-native-caller-spec/1" and spec["captureLabel"]=="A0"
                 and spec["sourceRef"]==r["sourceRef"] and spec["priorClosedProof"] is None
                 and spec["expectedPlanSha256"] is None and spec["expectedTargetStates"] is None,
                 "Only fresh A0, never A1/resume/replay")
        else:
            need(spec["schema"]=="cat-raw-float-native-caller-spec/1" and spec["captureLabel"]=="A1"
                 and spec["sourceRef"]==r["sourceRef"], "Exact one-A1 spec label and source required")
            prior=closed_a0_for_repeat(spec["priorClosedProof"],r["priorRootResult"],r["sourceRef"])
            need(spec["expectedPlanSha256"]==prior["planSha256"]
                 and spec["expectedTargetStates"]==prior["targetStates"],
                 "A1 must repeat the exact closed A0 full plan and target state")
        verify_pin(r["scope"],128*1024)
        scope=parsed(read_regular(r["scope"]["path"],128*1024))
        need(scope["schema"]=="cat-raw-float-owned-entry-scope/1"
             and scope["sourceRef"]==r["sourceRef"] and scope["nonce"]==r["nonce"]
             and type(scope["captures"]) is int and scope["captures"]==1 and scope["a0Spec"]==r["spec"],
             "Exact pre-materialized one-A0 scope/spec, no self-referential approval pin" if a0 else
             "Exact pre-materialized one-A1 scope/spec, no self-referential approval pin")
        start=Path(scope["startToken"])
        need(start.is_absolute() and start.resolve()==start and start.is_relative_to(run) and start!=run,
             "Exact owned future START token path")
        current,parent=self._binding.observe()
        need(type(i.current) is ProcessIdentity and type(i.parent) is ProcessIdentity
             and current==i.current and parent==i.parent,"Actual current/parent PID and creation identity differ")
        need(Path(self._binding.observe_executable(current))==Path(i.executable_path),
             "Actual OS executable differs from finite A0 role")
        if i.role=="parent":expected_parent=ProcessIdentity.read(r["rootGuardian"])
        else:
            prior_role=ROLES[ROLES.index(i.role)-1]
            prior=parsed(read_regular(self._claim_path(prior_role),16384))
            need(prior["schema"]=="cat-raw-a0-role-claim/1" and prior["authority"]==self._pin
                 and prior["nonce"]==r["nonce"] and prior["sourceRef"]==r["sourceRef"]
                 and prior["spec"]==r["spec"] and prior["role"]==prior_role
                 and (prior["consumed"]==list(STEPS[prior_role]) if i.role=="controller"
                      else prior["consumed"] in (["inner-job"],["inner-job","START"])),
                 "Exact previous-role admission transition required")
            expected_parent=ProcessIdentity.read(prior["process"])
        need(parent==expected_parent,"Wrong retained authority parent PID/creation")
        hold=r["effectiveHold"]
        envelope=self._parser.from_hold(hold)  # The SAME existing strict parser, never a parallel caps loader.
        w=hold["workEnvelope"]
        need(w["schema"]=="cat-adaptive-export-phase-work-envelope/1" and w["stage"]=="adaptive-export-phase"
             and w["maxJobBytes"]==6*GIB and w["maxResidentBytes"]==4*GIB and w["maxTimeoutSeconds"]==300
             and w["blenderThreads"]==2 and w["cyclesAllocationLog"] is True and len(w["allowedWorkers"])==1
             and w["allowedWorkers"][0]==dict(path="runtime/cataphract-fast-export-20261102/action_export.py",
                 sha256=r["roles"]["worker"]["entry"]["sha256"]),"Original exact producer caps/source only")
        need(hold.get("authoritySource")==r["sourceRef"]==hold.get("runtimeSourceRef")==hold.get("actorSourceRef")
             and hold.get("originalFacingGroups") is True and hold.get("actionReadback") is True
             and hold.get("residentWindow")==dict(action="lance_walk",maxPhases=1)
             and hold.get("cyclesConcurrentStatesFactor")=="0.25" and spec["authority"]==hold.get("rawFloatWitness"),
             "One original A0 mode and matching existing raw protocol" if a0 else
             "One original A1 repeat and matching existing raw protocol")
        if self._claim_pin is not None:
            need(pin(self._claim_path(i.role),16384)==self._claim_pin,"Owned role admission claim replaced")
        helper_path=Path(__file__).resolve().with_name("raw_a0_executable_lease.py")
        helpers=[row for row in r["sourcePins"] if Path(row["path"])==helper_path]
        need(len(helpers)==1,"Exact pinned executable lease helper source")
        if self._binding._executable_lease is None:
            self._binding.prepare_executable_lease(r["roles"]["worker"]["executable"],helpers[0])
        else:
            need(self._binding._executable_helper_pin==helpers[0],"Executable lease source pin changed")
        return hold,envelope

    def checked_hold(self,canonical_hold_path,work_envelope_type):
        need(Path(canonical_hold_path).resolve()==self._canonical and work_envelope_type is self._parser,
             "Existing canonical owner/parser identity required")
        hold,_=self._validate()
        return json.loads(json.dumps(hold))

    def consume(self,step):
        self._validate()
        sequence=STEPS[self.role]
        need(len(self._consumed)<len(sequence) and step==sequence[len(self._consumed)],"One-use ordered A0 admission")
        scope=parsed(read_regular(self._record["scope"]["path"],128*1024))
        start=Path(scope["startToken"])
        if self.role=="controller" and step=="START":
            need(not start.exists(),"Never replace/reuse an existing START token")
        if self.role=="worker" and step=="capture":
            previous=parsed(read_regular(self._claim_path("controller"),16384))
            need(previous["consumed"]==list(STEPS["controller"]),"Capture requires consumed controller START permission")
            token=parsed(read_regular(start,16384))
            need(token["pid"]==self._invocation.current.pid and token["supervisorPid"]==self._invocation.parent.pid
                 and token["jobCommitLimitBytes"]==6*GIB and token["blenderThreads"]==2 and token["affinity"]==20480,
                 "Capture requires the actual matching original-cap START token")
        path=self._claim_path(self.role)
        record=dict(schema="cat-raw-a0-role-claim/1",authority=self._pin,nonce=self._record["nonce"],
            sourceRef=self._record["sourceRef"],spec=self._record["spec"],process=self._invocation.current.record(),
            parent=self._invocation.parent.record(),role=self.role,consumed=[*self._consumed,step])
        raw=json.dumps(record,sort_keys=True,allow_nan=False,separators=(",",":")).encode()+b"\r\n"
        need(len(raw)<=16384,"Bounded role admission claim")
        if self._claim_pin is None:
            with path.open("xb") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        else:
            pending=path.with_name(path.name+".pending")
            with pending.open("xb") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            pending.replace(path)
        self._claim_pin=pin(path,16384)
        self._consumed=(*self._consumed,step)

    def close(self):
        if self._retired:
            need(self._close_error is None,"Previous authority proof close failed; no hidden retry")
            return
        self._retired=True
        try:self._binding.close()
        except BaseException as error:
            self._close_error=repr(error)
            raise

    def retire_receipt(self):
        self._validate()
        need(self._consumed==STEPS[self.role],"Every required A0 permission must be consumed before completion")
        receipt=dict(complete=True,role=self.role,authority=self._pin,claim=self._claim_pin,
                     process=self._invocation.current.record(),parent=self._invocation.parent.record(),
                     consumed=list(self._consumed),proofHandleClosed=False)
        self.close()
        receipt["proofHandleClosed"]=True
        return receipt


class BoundA0Safety:
    """Narrow explicit facade; no canonical path/env/global selector mutation."""
    def __init__(self,owner,authority):
        need(type(authority) is RawA0Authority,"Exact typed A0 object, never duck/subclass authorization")
        self.owner,self.authority=owner,authority
        self.HOLD_PATH=owner.HOLD_PATH
        self.WorkEnvelope=owner.WorkEnvelope
        self.OwnedJobCancellation=owner.OwnedJobCancellation
        self.ProgressWatchdog=owner.ProgressWatchdog
    def require_released_hold(self):return self.owner.require_released_hold(self.authority)
    def load_work_envelope(self,hold):return self.owner.load_work_envelope(hold)


def bind_current_authority(path,expected_sha256,*,role,source_ref,run_root,nonce,spec_path,entry_path,owner):
    """Explicit reviewed CLI bootstrap; no import-time or environment selector.

    Bootstrap reads are bounded and use the same parser. Native read-only
    identities are acquired only after the approval/HOLD/source pins match.
    No Job, process, START or capture permission is consumed by this function.
    """
    need(role in ROLES,"Known finite A0 process role")
    approval=pin(path,128*1024)
    need(approval["sha256"]==expected_sha256,"Exact A0 bootstrap approval")
    r=parsed(read_regular(path,128*1024))
    verify_pin(r["canonicalHold"],32768)
    need(Path(r["canonicalHold"]["path"])==Path(owner.HOLD_PATH).resolve()
         and parsed(read_regular(owner.HOLD_PATH,32768)).get("active") is True,
         "Canonical active HOLD cannot be redirected")
    owner.WorkEnvelope.from_hold(r["effectiveHold"])
    need(r["nonce"]==nonce and r["sourceRef"]==source_ref and r["runRoot"]==str(Path(run_root).resolve())
         and r["spec"]["path"]==str(Path(spec_path).resolve()),"Exact A0 bootstrap invocation")
    need(not (Path(r["controlRoot"])/("raw-a0-"+role+".claim.json")).exists(),
         "A consumed CLI role cannot bootstrap another A0")
    role_row=r["roles"][role]
    need(Path(role_row["entry"]["path"])==Path(entry_path).resolve(),"Exact actual A0 source path")
    for row in (role_row["entry"],role_row["executable"],r["nativePrimitives"]):verify_pin(row)
    if role=="parent":parent=ProcessIdentity.read(r["rootGuardian"])
    else:
        previous=ROLES[ROLES.index(role)-1]
        claim=parsed(read_regular(Path(r["controlRoot"])/("raw-a0-"+previous+".claim.json"),16384))
        parent=ProcessIdentity.read(claim["process"])
    need(parent.pid==os.getppid(),"Actual A0 parent PID differs before retained open")
    native=load_pinned_module(r["nativePrimitives"],"cat_raw_a0_identity_"+role)
    api=native.Native()
    proof=api.open_proof(parent.record())
    binding=None
    try:
        current_handle=api.api.GetCurrentProcess()
        binding=A0ProcessBinding(api,current_handle,proof,r["nativePrimitives"])
        current,observed_parent=binding.observe()
        executable=binding.observe_executable(current)
        need(Path(executable)==Path(role_row["executable"]["path"]),
             "Actual OS executable differs from finite A0 role")
        invocation=A0Invocation(role,nonce,source_ref,str(Path(run_root).resolve()),current,observed_parent,
            executable,str(Path(entry_path).resolve()),str(Path(spec_path).resolve()),tuple(sys.argv))
        authority=RawA0Authority.prepare(path,expected_sha256,invocation=invocation,binding=binding,
            work_envelope_type=owner.WorkEnvelope,canonical_hold_path=owner.HOLD_PATH)
        # CLI-only bootstrap fallback. Normal checked completion closes before
        # its certificate; early bootstrap/setup exceptions still retire proof.
        import atexit
        atexit.register(authority.close)
        return authority
    except BaseException as error:
        try:
            if binding is None:proof.close()
            elif not binding.closed:binding.close()  # Failed prepare already owns its one close attempt.
        except BaseException as cleanup:error.add_note("A0 bootstrap parent proof cleanup: "+repr(cleanup))
        raise
