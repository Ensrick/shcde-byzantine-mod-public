"""Finite FAST action windows over the existing phase spool and native writers.

Import is stdlib-only. The CLI requires a supervised START and1..4 phases;
there is deliberately no unqualified full-production launch option. Output is
not installable or a claim of rendering quality/45-minute qualification.
The finite window is one checkpoint transaction: each phase's640 written tails
is verified, then source/cleanup guards pass before progress advances. A failed
later phase leaves earlier window output uncheckpointed for native Writer resume.
"""
import argparse
from contextlib import contextmanager,nullcontext
from functools import partial
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import time
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'_work'
NATIVE=WORK/'cataphract-full-variants-20261028'
FAST=WORK/'cataphract-fast-export-20261102'
PROTECTED_BANK=NATIVE/'bank_measured_pilot_1'
FROZEN=ROOT/'art/cataphract/production/full_variants_20261028'
CORE='826179ba507e59334417179da7214797dd2d8a75'
GUARD='original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'
COUNTS=dict(mace_walk=128,lance_walk=128,mace_canter=128,lance_canter=128,
    mace_rest=72,lance_rest=72,mace_rare_rest=72,lance_rare_rest=72,
    medium_lance=50,downward_lance=50,mace_melee=36,mace_cheer=90,lance_cheer=90,
    mace_death=97,mace_arrow_death=97,lance_death=97,lance_arrow_death=97)
ADAPTIVE_JOB_BYTES,ADAPTIVE_RESIDENT_BYTES,ADAPTIVE_SECONDS=6*2**30,3*2**30,300


def need(ok,message):
    if not ok: raise RuntimeError(message)


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        while chunk:=stream.read(2**20): digest.update(chunk)
    return digest.hexdigest()


def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def pin(path):
    path=Path(path).resolve()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha(path))


def retain_progress(path,destination):
    """Keep exact prior checkpoint bytes if later publication outlives the Job."""
    def bounded(source):
        source=Path(source);before=source.stat()
        need(0<before.st_size<=16*1024**2,'Bounded prior action progress required')
        identity=lambda value:(value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns)
        with source.open('rb') as stream:
            need(identity(os.fstat(stream.fileno()))==identity(before),'Progress identity changed')
            raw=stream.read(16*1024**2+1)
            need(identity(os.fstat(stream.fileno()))==identity(before),'Progress identity changed')
        need(len(raw)==before.st_size and identity(source.stat())==identity(before),
             'Prior action progress changed while retaining')
        return raw
    raw=bounded(path)
    with Path(destination).open('xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    need(bounded(path)==raw and bounded(destination)==raw,'Retained progress copy differs')
    return dict(path=str(Path(destination).resolve()),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(row):
    need(type(row) is dict and set(row)=={'path','bytes','sha256'},'Explicit owned provenance pin required')
    path=Path(row['path']).resolve()
    need(path.is_relative_to(WORK) and path!=WORK and 0<path.stat().st_size<=16*1024**2
         and pin(path)==row,'Owned provenance pin changed')
    return read(path)


def save(path,value,*,exclusive=False):
    path=Path(path)
    if exclusive:
        with path.open('x',encoding='utf-8') as stream:
            json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        return
    temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.new')
    try:
        with temporary.open('x',encoding='utf-8') as stream:
            json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,path)
    finally:
        if temporary.exists(): temporary.unlink()


def catalog_action(catalog,action):
    rows=catalog['actions']
    need(len(rows)==17 and {r['action']:r['phases'] for r in rows}==COUNTS,'Exact frozen17-action phase catalog required')
    for row in rows:
        need(row['frames']==list(range(row['start'],row['end'],row['step'])) and
             len(row['frames'])==row['phases'] and all(type(f) is int and f>=0 for f in row['frames']),
             'Complete ordered frozen source frames required')
    return next(row for row in rows if row['action']==action)


def adaptive_capture_stage(gate):
    def stage(name,**metadata):
        if name in ('pre_render','after_pool_release'):gate.poll(name)
    return stage


def construction_profile_option(hold):
    selected=hold.get('constructionProfile',False)
    need(type(selected) is bool,'Construction profile selection must be an exact bool')
    return selected


def profile_capture_constructor(constructor,*args,output,**kwargs):
    """Diagnostic only: preserve the constructor result or original exception."""
    import cProfile
    import heapq
    profile=cProfile.Profile();failure=None;started=time.monotonic()
    try:
        return profile.runcall(constructor,*args,**kwargs)
    except BaseException as error:
        failure=error
        raise
    finally:
        elapsed=time.monotonic()-started
        try:
            entries=profile.getstats()
            need(len(entries)<=50000,'Constructor profile exceeds50000 functions')
            def row(entry):
                code=entry.code
                return dict(filename=str(getattr(code,'co_filename','<builtin>'))[:384],
                    line=getattr(code,'co_firstlineno',0),
                    function=str(getattr(code,'co_name',code))[:192],
                    calls=entry.callcount,recursive_calls=entry.reccallcount,
                    self_seconds=entry.inlinetime,cumulative_seconds=entry.totaltime)
            report=dict(schema='cat-capture-constructor-profile/1',
                scope='Only create_capture; main-thread Python/C-call elapsed, not native worker internals or memory attribution.',
                constructor_returned=failure is None,wall_seconds=elapsed,
                profiling_overhead_isolated=False,function_count=len(entries),
                total_self_seconds=sum(entry.inlinetime for entry in entries),
                error=None if failure is None else repr(failure)[:2048],
                top30_self=[row(entry) for entry in heapq.nlargest(30,entries,key=lambda e:e.inlinetime)],
                top30_cumulative=[row(entry) for entry in heapq.nlargest(30,entries,key=lambda e:e.totaltime)])
            encoded=(json.dumps(report,ensure_ascii=True,allow_nan=False,separators=(',',':'))+'\n').encode()
            need(len(encoded)<=65536,'Constructor profile JSON exceeds64KiB')
            with Path(output).open('xb') as stream:
                need(stream.write(encoded)==len(encoded),'Short constructor profile write')
                stream.flush();os.fsync(stream.fileno())
        except BaseException as diagnostic:
            message='Constructor profile diagnostic failed: '+repr(diagnostic)[:2048]
            try:
                if failure is not None:failure.add_note(message)
                else:print(message,file=sys.stderr,flush=True)
            except BaseException:
                pass  # A diagnostic cannot change constructor ownership or its primary error.


class ExecutedHelperWitness:
    """Authenticate construction-time imports without replacing existing pins."""
    def __init__(self,pins):
        self.pins=pins;self.constructed=False

    def verify(self,stage,actual):
        need(type(actual) is dict and all(actual.get(key)==value for key,value in self.pins.items()),
             'Executed FAST helper bytes changed or disappeared')
        added=sorted(actual.keys()-self.pins.keys())
        permit_growth=stage in ('before-construction','after-construction') or (
            stage=='final-close' and not self.constructed)
        need(not added or permit_growth,'Executed FAST helper set changed after construction')
        self.pins.update(actual)
        if stage=='after-construction':self.constructed=True
        return dict(schema='cat-fast-action-source-witness/1',complete=True,stage=stage,
            construction_verified=self.constructed,newly_authenticated_helpers=added,source_files=dict(self.pins))


def authorize_metadata_reference(hold,oracle):
    """Bind the optional original two-file proof before any actor imports."""
    names=('metadataOracle','metadataResult')
    if oracle is None:
        need(not any(name in hold for name in names),'Metadata CLI/HOLD selection differs')
        return
    oracle=Path(oracle).resolve()
    need(oracle.is_relative_to(WORK) and oracle!=WORK and oracle.name=='ORACLE.json',
         'Original owned metadata oracle path required')
    for name,path in zip(names,(oracle,oracle.with_name('RESULT.json'))):
        row=hold.get(name)
        need(type(row) is dict and set(row)=={'path','bytes','sha256'}
             and row.get('path')==str(path) and type(row.get('bytes')) is int and 0<row['bytes']<=16*1024**2
             and type(row.get('sha256')) is str and re.fullmatch('[0-9a-f]{64}',row['sha256']),
             'Exact metadata CLI/HOLD raw pin required')
        before=path.stat();identity=lambda value:(value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns)
        need(before.st_size==row['bytes'] and path.resolve()==path,'Bounded metadata HOLD input required')
        digest=hashlib.sha256();size=0
        with path.open('rb') as stream:
            need(identity(os.fstat(stream.fileno()))==identity(before),'Metadata HOLD file identity changed')
            while block:=stream.read(min(2**20,16*1024**2+1-size)):
                size+=len(block);need(size<=16*1024**2,'Bounded metadata HOLD input required');digest.update(block)
            need(identity(os.fstat(stream.fileno()))==identity(before),'Metadata HOLD input changed during read')
        need(identity(path.stat())==identity(before) and size==row['bytes'] and digest.hexdigest()==row['sha256'],
             'Metadata HOLD input bytes or identity changed')


def resident_window(action,max_phases):
    need(type(action) is str and action in COUNTS and type(max_phases) is int and 1<=max_phases<=COUNTS[action],
         'Exact action-bounded resident window required')
    return dict(action=action,maxPhases=max_phases)


def authorize_cooperative_memory(action_readback=False,metadata_oracle=None,*,
                                 resident_phase_commits=False,action=None,max_phases=1,original_facing_groups=False,
                                 raw_a0_authority=None):
    """Candidate role is intentionally unavailable until separately approved.

    A late pause can race with verified natural completion. The parent must
    prove exit/Job closure and the full phase transaction before crediting it;
    absence of a cleanup ACK is never, by itself, completion proof.
    """
    import resource_safety as safety
    hold=safety.require_released_hold(raw_a0_authority)
    record=hold.get('workEnvelope',{})
    need(type(record) is dict and record.get('stage')=='adaptive-export-phase'
         and record.get('schema')=='cat-adaptive-export-phase-work-envelope/1',
         'Explicit adaptive single-phase export role required')
    need(type(resident_phase_commits) is bool,'Resident phase commits require an exact bool')
    if resident_phase_commits:
        expected_window=resident_window(action,max_phases);declared_window=hold.get('residentWindow')
        need(type(declared_window) is dict and set(declared_window)==set(expected_window)
             and declared_window.get('action')==expected_window['action']
             and type(declared_window.get('maxPhases')) is int
             and expected_window['maxPhases']<=declared_window['maxPhases']<=COUNTS[action],
             'Resident request must fit exact action-bounded HOLD window ceiling')
    else:need('residentWindow' not in hold,'Resident window requires explicit worker selection')
    declared=hold.get('actionReadback',False)
    need(type(action_readback) is bool and type(declared) is bool and action_readback==declared,
         'Adaptive action readback selection must match exact HOLD boolean')
    declared_groups=hold.get('originalFacingGroups',False)
    need(type(original_facing_groups) is bool and type(declared_groups) is bool
         and original_facing_groups==declared_groups,
         'Original facing groups selection must match exact HOLD boolean')
    need(not original_facing_groups or (resident_phase_commits and action_readback and action=='lance_walk'),
         'Original facing groups require the resident lance_walk action-readback gate')
    authorize_metadata_reference(hold,metadata_oracle)
    factor=hold.get('cyclesConcurrentStatesFactor')
    need(type(factor) is str and factor=='0.25' and os.environ.get('CYCLES_CONCURRENT_STATES_FACTOR')==factor,
         'Exact adaptive Cycles state factor 0.25 HOLD and child environment required')
    worker=Path(__file__).resolve()
    safety.load_work_envelope(hold).validate_pilot(worker.relative_to(ROOT).as_posix(),sha(worker),
        budget=ADAPTIVE_JOB_BYTES,resident=4*2**30 if original_facing_groups else ADAPTIVE_RESIDENT_BYTES,timeout=ADAPTIVE_SECONDS,
        blender_threads=2,cycles_allocation_log=True,worker_runtime='blender')
    authority=hold.get('adaptiveMemory');expected={}
    for key,name in (('policySha256','adaptive_memory.py'),('pressureGateSha256','pressure_gate.py')):
        path=HERE/name
        need(path.is_file() and 0<path.stat().st_size<=65536,'Bounded adaptive source required')
        expected[key]=sha(path)
    need(type(authority) is dict and set(authority)=={'enabled',*expected}
         and authority.get('enabled') is True and all(authority.get(key)==value for key,value in expected.items()),
         'Exact cooperative memory HOLD source authority required')
    return dict(declared_window)if resident_phase_commits else None


def validate_scratch(value,bank):
    scratch,bank=Path(value).resolve(),Path(bank).resolve()
    need(scratch.is_relative_to(NATIVE) and scratch!=NATIVE and not scratch.exists()
         and not scratch.is_relative_to(PROTECTED_BANK) and not scratch.is_relative_to(bank)
         and not bank.is_relative_to(scratch),'Separate fresh owned native scratch outside protected banks required')
    return scratch


def prefix_state(folder,keys,slots,*,expected=None,records=None,strict=False):
    """Small index authentication; verify only this window's newly written data.

    The actual frozen Writer separately authenticates every retained packet on
    resume. Index hashes here bind that authentication to the saved checkpoint.
    """
    packets=None
    if records is not None:
        packets={(r['key'],r['face']):r for r in records}
        need(len(records)==640 and set(packets)=={(k,f) for k in keys for f in range(8)},
             'Exactly640 distinct phase packet receipts required')
    resolved_folder=folder.resolve()
    result={}
    for key in keys:
        data,index=folder/(key+'.bin.partial'),folder/(key+'.idx.partial')
        need(data.resolve().parent==resolved_folder and index.resolve().parent==resolved_folder,
             'Native partial files must resolve inside the owned action folder')
        if slots==0 and not data.exists() and not index.exists():
            result[key]=dict(slots=0,data_bytes=0,index_sha256=hashlib.sha256(b'').hexdigest());continue
        need(data.is_file() and index.is_file(),'Both native partial files must exist: '+key)
        need(data.stat().st_nlink==index.stat().st_nlink==1,'Do not mutate shared hardlinked bank files')
        with index.open('rb') as table:
            raw=table.read(slots*44)
        need(len(raw)==slots*44 and (not strict or index.stat().st_size==len(raw)),
             'Retained native index count changed: '+key)
        end=0
        with data.open('rb') as stream:
            for slot in range(slots):
                row=raw[slot*44:(slot+1)*44];offset,length=struct.unpack('<qI',row[:12])
                need(offset==end and 8<=length<=64*1024**2,'Canonical native index range changed')
                end+=length
                if packets is not None and slot>=slots-8:
                    expected_packet=packets[key,slot%8]
                    need(expected_packet['bytes']==length and expected_packet['sha256']==row[12:].hex(),
                         'Written native index differs from phase receipt')
                    stream.seek(offset);packet=stream.read(length)
                    magic=b'CSH1' if key.startswith('shadow_') else b'CLY1'
                    need(len(packet)==length and packet[:4]==magic and hashlib.sha256(packet).digest()==row[12:],
                         'Written native packet differs from verified phase spool')
        need(data.stat().st_size>=end and (not strict or data.stat().st_size==end),'Native data extent changed')
        result[key]=dict(slots=slots,data_bytes=end,index_sha256=hashlib.sha256(raw).hexdigest())
    need(folder.resolve()==resolved_folder,'Native action folder changed during prefix verification')
    if expected is not None: need(result==expected,'Retained checkpoint index fingerprint changed')
    return result


class MetadataFinalizer:
    """Restore the existing opt-in once, before checkpoint publication."""
    def __init__(self,option,path,*,images_factory=None):
        self.option,self.path,self.finished,self.report=option,path,False,None
        self.images_factory,self.images,self.image_report=images_factory,None,None
        self.image_begin_report=None

    def begin_images(self,capture):
        if self.images_factory is not None:
            need(self.images is None,'Qualified metadata image bookend is single-use')
            self.images=self.images_factory(capture)
            # Keep the existing once-only fingerprint report for attribution;
            # collecting diagnostics must not trigger another image inventory.
            self.image_begin_report=self.images.begin_bookend()

    def finish_images(self):
        if self.images is not None and self.image_report is None:
            self.image_report=self.images.finish_bookend()
            need(self.image_report.get('preserved') is True,'Qualified metadata protected image bookend failed')
        return self.image_report

    def __call__(self):
        if self.finished:return self.report
        errors=[]
        try:self.option.finish()
        except BaseException as error:errors.append(error)
        finally:
            scope=self.option.scope
            self.finished=scope is None or not scope.active
            try:self.report=self.option.report()
            except BaseException as error:errors.append(error)
            try:self.option.publish(self.path)
            except BaseException as error:errors.append(error)
        if errors:raise BaseExceptionGroup('Qualified action metadata finalization failed',errors)
        return self.report


class CleanupProgress:
    """One bounded, best-effort cleanup journal; no resource or phase credit."""
    def __init__(self,path):
        self.path,self.stream=Path(path),None
        self.rows=self.bytes=0;self.errors=[];self.closed=False
        self.image_bookends=[];self._bookend_attempts=self._bookend_bytes=0

    def __call__(self,stage,event):
        if self.closed or self.errors:return
        try:
            need(type(stage) is str and 0<len(stage)<=64 and event in ('before','after'),
                 'Bounded cleanup stage required')
            raw=(json.dumps(dict(sequence=self.rows,stage=stage,event=event,
                monotonic_seconds=time.monotonic()),separators=(',',':'))+'\n').encode()
            need(self.rows<32 and self.bytes+len(raw)<=16384,'Cleanup journal bound reached')
            if self.stream is None:self.stream=self.path.open('xb')
            self.stream.write(raw);self.stream.flush();os.fsync(self.stream.fileno())
            self.rows+=1;self.bytes+=len(raw)
        except Exception as error:self.errors.append(repr(error)[:512])

    def close(self):
        if self.closed:return
        self.closed=True
        if self.stream is not None:
            try:self.stream.close()
            except Exception as error:self.errors.append(repr(error)[:512])

    def persist_bookend(self,scope,report):
        """Preserve failed primitive evidence; never re-read or modify images."""
        try:
            need(not self.closed and scope in ('readback','metadata') and type(report) is dict,
                 'Open owned image bookend evidence required')
            if report.get('preserved') is True:return None
            sequence=self._bookend_attempts;self._bookend_attempts+=1
            need(sequence<4,'At most four image bookend evidence attempts')
            raw=(json.dumps(dict(schema='cat-failed-image-bookend/1',scope=scope,
                sequence=sequence,report=report),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
            need(len(raw)<=256*1024 and self._bookend_bytes+len(raw)<=1024*1024,
                 'Bounded image bookend evidence required')
            target=self.path.parent/('IMAGE_BOOKEND_'+str(sequence).zfill(2)+'_'+scope+'.json')
            with target.open('xb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
            self._bookend_bytes+=len(raw)
            proof=dict(scope=scope,**pin(target));self.image_bookends.append(proof)
            return proof
        except Exception as error:
            if len(self.errors)<8:self.errors.append('image_bookend: '+repr(error)[:512])
            return None

    def report(self):
        value=dict(rows=self.rows,bytes=self.bytes,errors=list(self.errors),closed=self.closed)
        if self.image_bookends:value['image_bookends']=list(self.image_bookends)
        return value


class ActionExporter:
    """One locked, finite contiguous window; caller supplies actual resources."""
    def __init__(self,catalog,action,bank,attempt,recipe,provenance,keys,*,capture_factory,
                 writer_factory,shadow_factory,phase_factory,verify_inputs,stop_path=None,readback_factory=None,
                 pressure_gate=None,metadata_finish=None,resident_phase_commits=False,cleanup_progress=None):
        self.item=json.loads(json.dumps(catalog_action(catalog,action)))
        need(readback_factory is None or (callable(readback_factory) and action=='lance_walk'),
             'Opt-in action readback is restricted to the existing finite lance_walk gate')
        self.readback_factory=readback_factory
        self.bank,self.attempt=Path(bank).resolve(),Path(attempt).resolve()
        need(self.bank.is_relative_to(NATIVE) and self.bank!=NATIVE and self.attempt.is_relative_to(FAST)
             and self.attempt!=FAST and not self.bank.is_relative_to(self.attempt)
             and not self.attempt.is_relative_to(self.bank)
             and not self.bank.is_relative_to(PROTECTED_BANK),'Separate owned pilot bank required; original233-pose bank is read-only')
        need(recipe['producer_commit']==CORE and recipe['action']==self.item,'Frozen native recipe identity required')
        need(re.fullmatch('[0-9a-f]{40}',provenance['source_ref']) and provenance['source_ref']!=CORE
             and provenance.get('source_files'),'Committed FAST execution identity required')
        need(type(provenance.get('original_facing_groups',False)) is bool,
             'Original facing groups provenance must be an exact bool')
        self.keys=tuple(keys)
        need(len(self.keys)==len(set(self.keys))==80 and
             all(re.fullmatch('[A-Za-z0-9_]+',key) for key in self.keys),'Exactly80 native stream identities required')
        self.recipe,self.provenance=json.loads(json.dumps(recipe)),provenance
        self.capture_factory,self.writer_factory=capture_factory,writer_factory
        self.shadow_factory,self.phase_factory=shadow_factory,phase_factory
        self.verify_inputs=verify_inputs
        need(cleanup_progress is None or isinstance(cleanup_progress,CleanupProgress),'Explicit cleanup journal required')
        self.cleanup_progress=cleanup_progress
        need(type(resident_phase_commits) is bool,'Resident phase commits require an exact bool')
        self.resident_phase_commits=resident_phase_commits
        self.pressure_gate=pressure_gate
        need(metadata_finish is None or isinstance(metadata_finish,MetadataFinalizer),'Explicit qualified metadata finalizer required')
        self.metadata_finish=metadata_finish
        self.stop_path=Path(stop_path) if stop_path is not None else self.attempt/'STOP'
        self.folder=(self.bank/action).resolve()
        need(self.folder.parent==self.bank,'Action folder must resolve inside the selected bank')

    def _mark_cleanup(self,stage,event):
        if self.cleanup_progress is not None:self.cleanup_progress(stage,event)

    def _check(self,boundary='action_check'):
        need(pin(self.lock)==self.lock_pin,'Exclusive FAST writer ownership changed')
        need(not self.stop_path.exists(),'Owned finite export STOP requested')
        if 'shadow_runtime_preflight' in self.provenance:pinned(self.provenance['shadow_runtime_preflight'])
        for name,before in self.protected.items():
            path=self.bank/name
            need((pin(path) if path.exists() else None)==before,'Preserve stopped original producer metadata')
        if self.pressure_gate is not None:self.pressure_gate.poll(boundary)

    def _validate_source_guard(self,guard):
        # The private raw diagnostic reuses this same owner contract on its single read.
        error=guard.get('maximum_snapshot_error_m')
        need(guard.get(GUARD) is True and type(error) in (int,float) and math.isfinite(error)
             and 0<=error<4e-6 and guard.get('source')==self.item,'Native source/pose preservation failed')
        return guard

    def _guard(self,capture):
        return self._validate_source_guard(capture.verify())

    def _resume(self):
        recipe=self.folder/'recipe.json'
        need(recipe.resolve().parent==self.folder and (self.folder/'progress.json').resolve().parent==self.folder,
             'Action metadata must resolve inside its owned folder')
        stored=read(recipe) if recipe.exists() else None
        wrapped=stored is not None and stored.get('schema')=='cat-fast-destination-recipe/1'
        if wrapped:
            need(pinned(stored['frozen_recipe'])==self.recipe and stored['keys']==list(self.keys)
                 and stored['representation']=='pbr2x' and stored['compression_level']==1,
                 'Retained FAST destination recipe changed')
        elif stored is not None:need(stored==self.recipe,'Retained frozen recipe changed')
        else:need(not (self.folder/'progress.json').exists() and not list(self.folder.glob('*.partial')),
                  'Retained native files require an existing recipe provenance')
        progress=self.folder/'progress.json'
        value=read(progress) if progress.exists() else None
        done=value['phases_done'] if value else 0
        need(type(done) is int and 0<=done<self.item['phases'],'Retained phase checkpoint requires review')
        self.previous_policy=None
        if value:
            need(value['action']==self.item['action'],'Retained action identity changed')
            if value.get('schema')=='cat-fast-action-progress/1':
                policy=pinned(value['fast_policy']);completion=pinned(value['fast_completion'])
                need(wrapped and policy.get('schema')=='cat-fast-action-policy/1' and done>0
                     and value['producer_commit']==policy['source_ref'] and policy['recipe']==pin(recipe)
                     and policy['keys']==list(self.keys) and policy['compression_level']==1
                     and policy['representation']=='pbr2x' and value['frozen_recipe_producer']==CORE
                     and value['phases_total']==self.item['phases'] and value['source_frame']==self.item['frames'][done-1]
                     and completion['complete'] is True and completion['cleanup_errors']==[]
                     and completion['source_ref']==policy['source_ref'] and completion['action']==self.item['action']
                     and completion['phase_end']==done and completion['policy']==value['fast_policy'],
                     'Retained FAST checkpoint provenance changed')
                self.previous_policy=policy
            else:
                need(value['producer_commit']==CORE,'Unrecognized original checkpoint producer')
                for name in ('execution_policy','speed_qualification'):
                    if name in value: pinned(value[name])
        # Never let Writer create empty partials around a half-finalized action.
        need(not any((self.folder/(key+suffix)).exists() for key in self.keys for suffix in ('.bin','.bin.idx')),
             'Finalized native files without completed FAST closure require review')
        before=prefix_state(self.folder,self.keys,done*8,expected=value.get('prefixes') if value and
                            value.get('schema')=='cat-fast-action-progress/1' else None)
        if value and self.previous_policy is None:
            need('original_prefix_copy' in self.provenance,
                 'Original prefixes require an explicit verified separate copy')
            copied=pinned(self.provenance.get('original_prefix_copy',{}))
            source=Path(copied['source_bank']).resolve()
            need(source==PROTECTED_BANK and copied['schema']=='cat-fast-verified-prefix-copy/1'
                 and copied['destination_bank']==str(self.bank) and copied['action']==self.item['action']
                 and copied['phases_done']==done and copied['prefixes']==before,
                 'Original prefixes require an explicit verified separate copy')
            need(pinned(copied['source_progress'])==value and pinned(copied['source_recipe'])==self.recipe,
                 'Original checkpoint/copy source provenance changed')
            inherited=stored['frozen_recipe'] if wrapped else pin(recipe)
            need(all(inherited[k]==copied['source_recipe'][k] for k in ('bytes','sha256')),
                 'Copied original recipe bytes must match their source exactly')
            prefix_state(source/self.item['action'],self.keys,done*8,expected=before)
        if not wrapped:
            inherited=self.attempt/'INHERITED_RECIPE.json'
            if stored is None:save(inherited,self.recipe,exclusive=True)
            else:
                with inherited.open('xb') as stream:
                    stream.write(recipe.read_bytes());stream.flush();os.fsync(stream.fileno())
            stored=dict(schema='cat-fast-destination-recipe/1',frozen_recipe=pin(inherited),
                        keys=list(self.keys),representation='pbr2x',compression_level=1)
            # Only a fresh bank or an explicitly verified separate copy reaches
            # this migration; the protected original bank was refused at entry.
            save(recipe,stored,exclusive=not recipe.exists())
        self.frozen_recipe_pin=stored['frozen_recipe']
        return done,value,before

    def run(self,max_phases):
        need(type(max_phases) is int and 1<=max_phases<=(self.item['phases'] if self.resident_phase_commits else 4),
             'Finite action-bounded resident or original1..4-phase window required')
        need(not self.resident_phase_commits or self.pressure_gate is not None,
             'Resident phase commits require explicit cooperative supervision')
        need(self.pressure_gate is None or max_phases==1 or self.resident_phase_commits,
             'Adaptive export requires exactly one phase per worker')
        memory_yield=()
        if self.pressure_gate is not None:
            from pressure_gate import CooperativeMemoryYield,PressureGate
            need(isinstance(self.pressure_gate,PressureGate),'Explicit supervised worker pressure gate required')
            memory_yield=CooperativeMemoryYield
        self.bank.mkdir(parents=True,exist_ok=True)
        self.attempt.mkdir(parents=True,exist_ok=False)
        self.lock=self.bank/'LOW_MEMORY_WRITER_LOCK.json'
        save(self.lock,dict(schema='cat-fast-action-lock/1',pid=os.getpid(),attempt=str(self.attempt),
             source_ref=self.provenance['source_ref'],nonce=uuid.uuid4().hex),exclusive=True)
        self.lock_pin=pin(self.lock)
        self.protected={}
        capture=shadow=readback=None;writers={};errors=[];result=dict(complete=False,phase_begin=None,phase_end=None,
            quality_equivalence_verified=False,full45minute_qualified=False,installed=False)
        failure=None;new_progress=closure=None;verified_stop=None;rows=[]
        if self.pressure_gate is not None:
            result['parent_completion_proof_required']=True
        if self.resident_phase_commits:
            result.update(resident_phase_commits=True,provisional_phases=[],
                resident_window=resident_window(self.item['action'],max_phases),requested_window_complete=False)
        try:
            # Protected metadata reads can fail after exclusive ownership is proved.
            for name in ('STOP','execution_policy_ledger.json'):
                path=self.bank/name
                self.protected[name]=pin(path) if path.exists() else None
            self._check();self.folder.mkdir(exist_ok=True)
            need(not (self.folder/'receipt.json').exists(),'Retain closed actions; this finite driver does not reopen them')
            self.verify_inputs('before-construction')
            done,old,before=self._resume();stop=min(done+max_phases,self.item['phases'])
            verified_stop=done
            if self.resident_phase_commits:
                result.update(parent_closed_progress_before=retain_progress(self.folder/'progress.json',
                        self.attempt/'PREVIOUS_PROGRESS.json') if old else None)
            result.update(phase_begin=done,phase_end=done)
            save(self.attempt/'RESUME.json',dict(progress=pin(self.folder/'progress.json') if old else None,
                 recipe=pin(self.folder/'recipe.json'),prefixes=before),exclusive=True)
            capture=self.capture_factory(json.loads(json.dumps(self.item)))
            if self.metadata_finish is not None:
                self.metadata_finish.begin_images(capture)
                if self.metadata_finish.image_begin_report is not None:
                    result['qualified_metadata_images_begin']=self.metadata_finish.image_begin_report
            shadow=self.shadow_factory()
            self.verify_inputs('after-construction');guard=self._guard(capture)
            if self.previous_policy is not None:
                need(self.previous_policy['source_files']==self.provenance['source_files'],
                     'Retained FAST renderer/execution helper bytes changed')
                need(self.previous_policy.get('readback_scope','stock')==
                     ('action-direct-v1' if self.readback_factory is not None else 'stock'),
                     'Retained FAST readback transport changed')
                previous_groups=self.previous_policy.get('original_facing_groups',False)
                need(type(previous_groups) is bool and previous_groups==self.provenance.get('original_facing_groups',False),
                     'Retained FAST original-facing-group selection changed')
            policy=dict(schema='cat-fast-action-policy/1',**self.provenance,recipe=pin(self.folder/'recipe.json'),
                frozen_recipe=self.frozen_recipe_pin,
                keys=list(self.keys),compression_level=1,representation='pbr2x',
                resume=pin(self.attempt/'RESUME.json'),source_guard_before=guard,
                quality_equivalence_verified=False,full45minute_qualified=False)
            if self.readback_factory is not None: policy['readback_scope']='action-direct-v1'
            if self.resident_phase_commits:policy['resident_window']=result['resident_window']
            save(self.attempt/'POLICY.json',policy,exclusive=True);policy_pin=pin(self.attempt/'POLICY.json')
            for key in self.keys: writers[key]=self.writer_factory(self.folder,key,done*8)
            prefix_state(self.folder,self.keys,done*8,expected=before,strict=True)
            save(self.attempt/'TAILS.json',dict(tails=[writer.tail for writer in writers.values()]),exclusive=True)
            def after_snapshot():
                nonlocal readback
                if readback is None:
                    readback=self.readback_factory(capture,guard)
                    result['action_readback']=readback.record
                    readback.__enter__()
            options={} if self.readback_factory is None else dict(after_snapshot=after_snapshot)
            if self.pressure_gate is not None:options['check']=self._check
            exporter=self.phase_factory(capture,writers,shadow,self.attempt/'spool',**options)
            rows=[]
            for phase in range(done,stop):
                self._check();started=time.monotonic()
                receipt=exporter.export_phase(phase,self.item['frames'][phase])
                need(self.readback_factory is None or (readback is not None and readback.entered is True
                     and readback.closed is False),'Action readback scope was not active for the production phase')
                need(receipt['phase']==phase and receipt['source_frame']==self.item['frames'][phase]
                     and receipt['render_packets']==592 and receipt['shadow_packets']==48
                     and receipt['writers_flushed'] is True
                     and all(writer.count==(phase+1)*8 for writer in writers.values()),'Complete native phase receipt required')
                prefixes=prefix_state(self.folder,self.keys,(phase+1)*8,records=receipt['records'],strict=True)
                rows.append(dict(phase=phase,source_frame=self.item['frames'][phase],seconds=time.monotonic()-started,
                                 spool_sha256=receipt['spool_sha256']))
                if 'stream_timings' in receipt:rows[-1]['stream_timings']=receipt['stream_timings']
                result['phase_end']=phase+1
                if self.resident_phase_commits:
                    # These are durable observations, not public checkpoints.
                    # Full source/cleanup verification and parent Job retirement
                    # must still precede any credit for this prefix.
                    provisional=self.attempt/('PHASE_'+str(phase).zfill(6)+'.json')
                    save(provisional,dict(schema='cat-fast-resident-phase-provisional/1',
                        phase_complete=True,phase_end=phase+1,source_frame=self.item['frames'][phase],
                        phase_seconds=rows[-1]['seconds'],
                        **({'stream_timings':rows[-1]['stream_timings']} if 'stream_timings' in rows[-1] else {}),
                        policy=policy_pin,prefixes=prefixes,spool_sha256=receipt['spool_sha256'],
                        caller_resources_closed=False,parent_completion_proof_required=True,
                        quality_equivalence_verified=False,full45minute_qualified=False),exclusive=True)
                    result['provisional_phases'].append(pin(provisional))
                    verified_stop=phase+1
                    new_progress=self._progress(verified_stop,prefixes,policy_pin)
            if readback is not None:
                trace_readback=not getattr(readback,'closed',False)
                if trace_readback:self._mark_cleanup('readback','before')
                readback.close()
                if trace_readback:self._mark_cleanup('readback','after')
            self._check()
            self._mark_cleanup('source_guard','before');guard=self._guard(capture);self._mark_cleanup('source_guard','after')
            self._mark_cleanup('verify_before_close','before');self.verify_inputs('before-close');self._mark_cleanup('verify_before_close','after')
            new_progress=self._progress(stop,prefixes,policy_pin)
            if stop==self.item['phases']:
                banks=[writer.finish(stop*8) for writer in writers.values()]
                closure=dict(guard,status='CLOSED_FAST_ACTION_QUALITY_AND_RELEASE_PENDING',partial=False,
                    producer=self.recipe,fast_policy=policy_pin,banks=banks,slots=stop*8,phases=stop,
                    phase_seconds=rows,release_gate_integration_pending=True,quality_equivalence_verified=False,
                    full45minute_qualified=False,installed=False)
            result.update(complete=True,policy=policy_pin,phase_seconds=rows,source_guard_after=guard)
            if self.resident_phase_commits:result['requested_window_complete']=True
        except BaseException as error:
            result['error']=repr(error)
            if isinstance(error,memory_yield):
                result.update(complete=False,yielded_for_memory=True,
                    phase_end=verified_stop if self.resident_phase_commits else result['phase_begin'])
            else:failure=error
        finally:
            # Native/resource cleanup is not interrupted. If a complete phase
            # finishes here after a late parent request, only the parent can
            # credit its transaction after proving normal process/Job closure.
            with self.pressure_gate.cleanup() if self.pressure_gate is not None else nullcontext():
                if (self.resident_phase_commits and result.get('yielded_for_memory')
                        and verified_stop is not None and verified_stop>result['phase_begin']):
                    try:
                        if readback is not None:
                            trace_readback=not getattr(readback,'closed',False)
                            if trace_readback:self._mark_cleanup('readback','before')
                            readback.close()
                            if trace_readback:self._mark_cleanup('readback','after')
                        self._check()
                        self._mark_cleanup('source_guard','before');guard=self._guard(capture);self._mark_cleanup('source_guard','after')
                        self._mark_cleanup('verify_resident_yield','before');self.verify_inputs('before-resident-yield-close');self._mark_cleanup('verify_resident_yield','after')
                        # Completion means the verified prefix transaction; the
                        # originally requested window can remain incomplete.
                        result.update(complete=True,requested_window_complete=verified_stop==stop,
                            policy=policy_pin,phase_seconds=rows,source_guard_after=guard)
                        if verified_stop==self.item['phases']:
                            banks=[writer.finish(verified_stop*8) for writer in writers.values()]
                            closure=dict(guard,status='CLOSED_FAST_ACTION_QUALITY_AND_RELEASE_PENDING',partial=False,
                                producer=self.recipe,fast_policy=policy_pin,banks=banks,slots=verified_stop*8,
                                phases=verified_stop,phase_seconds=rows,release_gate_integration_pending=True,
                                quality_equivalence_verified=False,full45minute_qualified=False,installed=False)
                    except BaseException as error:errors.append('resident_prefix: '+repr(error))
                readback_closed=readback is None
                if readback is not None:
                    try:
                        trace_readback=not getattr(readback,'closed',False)
                        if trace_readback:self._mark_cleanup('readback_retry','before')
                        readback.close();readback_closed=readback.closed is True
                        if trace_readback:self._mark_cleanup('readback_retry','after')
                        need(readback_closed,'Action readback did not establish close')
                    except BaseException as error: errors.append('readback: '+repr(error))
                if self.metadata_finish is not None:
                    try:
                        self._mark_cleanup('metadata_images','before')
                        result['qualified_metadata_images']=self.metadata_finish.finish_images()
                        self._mark_cleanup('metadata_images','after')
                    except BaseException as error:
                        report=self.metadata_finish.image_report
                        if report is None:report=getattr(self.metadata_finish.images,'last_report',None)
                        if report is not None:
                            result['qualified_metadata_images']=report
                            if self.cleanup_progress is not None:self.cleanup_progress.persist_bookend('metadata',report)
                        errors.append('qualified_metadata_images: '+repr(error))
                self._mark_cleanup('writers','before')
                for name,resource in [*writers.items(),('shadow',shadow),('capture',capture)]:
                    if name=='shadow':self._mark_cleanup('writers','after')
                    if resource is not None:
                        try:
                            if name=='capture' and not readback_closed:
                                errors.append('capture: preserved while action readback close is unresolved');continue
                            if name in writers and resource.data.closed and (self.pressure_gate is None or resource.table.closed): continue
                            if name not in writers:self._mark_cleanup(name,'before')
                            receipt=resource.close()
                            if name not in writers:self._mark_cleanup(name,'after')
                            if self.pressure_gate is not None:
                                if name in writers:
                                    need(resource.data.closed and resource.table.closed,'Adaptive writer handles did not close')
                                elif name=='capture':
                                    need(type(receipt) is dict and receipt.get('complete') is True
                                         and receipt.get('remaining_owned_resources')==0,'Adaptive capture cleanup not verified')
                        except BaseException as error: errors.append(name+': '+repr(error))
                try:
                    self._mark_cleanup('final_check','before');self._check();self._mark_cleanup('final_check','after')
                except BaseException as error: errors.append('final_inputs: '+repr(error))
                try:
                    self._mark_cleanup('verify_final','before');witness=self.verify_inputs('final-close');self._mark_cleanup('verify_final','after')
                    if witness is not None:result['final_source_witness']=witness
                except BaseException as error:
                    result['final_source_witness']=dict(complete=False,error=repr(error))
                    errors.append('final_inputs: '+repr(error))
                if self.metadata_finish is not None:
                    try:
                        self._mark_cleanup('metadata_final','before');result['qualified_metadata']=self.metadata_finish();self._mark_cleanup('metadata_final','after')
                    except BaseException as error:errors.append('qualified_metadata: '+repr(error))
                if self.cleanup_progress is not None:
                    self.cleanup_progress.close();result['cleanup_progress']=self.cleanup_progress.report()
                    errors.extend('cleanup_progress: '+error for error in self.cleanup_progress.errors)
                if errors: result['complete']=False
                result.update(cleanup_errors=errors,source_ref=self.provenance['source_ref'],action=self.item['action'])
                try:
                    save(self.attempt/'END.json',result,exclusive=True)
                    if result['complete']:
                        new_progress['fast_completion']=pin(self.attempt/'END.json')
                        if closure is not None:
                            closure['fast_completion']=new_progress['fast_completion']
                            save(self.folder/'receipt.json',closure,exclusive=True);new_progress['complete']=True
                        self._check();save(self.folder/'progress.json',new_progress)
                finally:
                    need(pin(self.lock)==self.lock_pin,'Do not release another writer lock')
                    self.lock.unlink()
            if result.get('yielded_for_memory') and not errors:
                checkpoint=pin(self.folder/'progress.json') if self.resident_phase_commits and result['complete'] else None
                self.pressure_gate.acknowledge_cleanup(dict(complete=True,remaining_owned_resources=0,errors=[]),checkpoint=checkpoint)
        if failure is not None: raise failure
        if errors: raise RuntimeError('Owned action cleanup/input verification failed: '+repr(errors))
        return result

    def _progress(self,stop,prefixes,policy_pin):
        return dict(schema='cat-fast-action-progress/1',complete=False,action=self.item['action'],
            phases_done=stop,phases_total=self.item['phases'],producer_commit=self.provenance['source_ref'],
            frozen_recipe_producer=CORE,source_frame=self.item['frames'][stop-1],fast_policy=policy_pin,
            prefixes=prefixes,quality_equivalence_verified=False,full45minute_qualified=False)


def main(argv=None):
    parser=argparse.ArgumentParser()
    for name in ('start-token','bank','out','scratch','cache','dll','build-manifest','python'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True);parser.add_argument('--action',choices=COUNTS,required=True)
    parser.add_argument('--max-phases',type=int,choices=range(1,max(COUNTS.values())+1),required=True)
    parser.add_argument('--prefix-copy-manifest',type=Path)
    parser.add_argument('--action-readback',action='store_true')
    parser.add_argument('--cooperative-memory',action='store_true')
    parser.add_argument('--resident-phase-commits',action='store_true')
    parser.add_argument('--original-facing-groups',action='store_true')
    parser.add_argument('--raw-float-witness-spec',type=Path)
    parser.add_argument('--raw-a0-authority',type=Path)
    parser.add_argument('--raw-a0-sha')
    parser.add_argument('--raw-a0-nonce')
    parser.add_argument('--raw-a0-run-root',type=Path)
    parser.add_argument('--metadata-oracle',type=Path)
    args=parser.parse_args(argv if argv is not None else sys.argv[sys.argv.index('--')+1:])
    raw_a0=None;raw_safety=None
    if args.raw_a0_authority is not None:
        need(args.raw_float_witness_spec is not None and args.cooperative_memory and args.original_facing_groups
             and args.action_readback and args.resident_phase_commits and args.action=='lance_walk'
             and args.max_phases==1 and args.raw_a0_run_root is not None and args.raw_a0_sha is not None
             and args.raw_a0_nonce is not None,'Exact explicit single-A0 worker mode')
        cache=args.raw_a0_run_root.resolve()/'empty-blender-pycache'
        need(not cache.exists(),'Fresh absent owned raw-worker source-cache prefix')
        sys.pycache_prefix=str(cache)
        sys.dont_write_bytecode=True
        sys.path.insert(0,str(HERE))
        import resource_safety
        from raw_a0_authority import bind_current_authority,BoundA0Safety
        raw_a0=bind_current_authority(args.raw_a0_authority,args.raw_a0_sha,role='worker',source_ref=args.source_ref,
            run_root=args.raw_a0_run_root,nonce=args.raw_a0_nonce,spec_path=args.raw_float_witness_spec,
            entry_path=__file__,owner=resource_safety)
        raw_safety=BoundA0Safety(resource_safety,raw_a0)
    else:
        need(args.raw_a0_sha is None and args.raw_a0_nonce is None and args.raw_a0_run_root is None,
             'No ambient/partial A0 authority')
    need(not args.action_readback or args.action=='lance_walk',
         'Opt-in action readback is restricted to the existing finite lance_walk gate')
    need(not args.original_facing_groups or (args.cooperative_memory and args.resident_phase_commits
         and args.action_readback and args.action=='lance_walk'),
         'Original facing groups require the cooperative resident lance_walk action-readback gate')
    need(not args.resident_phase_commits or args.cooperative_memory,
         'Resident phase commits require explicit cooperative supervision')
    if args.resident_phase_commits:resident_window(args.action,args.max_phases)
    else:need(args.max_phases<=4,'Original finite1..4-phase window required')
    need(not args.cooperative_memory or args.resident_phase_commits or args.max_phases==1,
         'Adaptive export requires exactly one phase per worker')
    need(args.raw_float_witness_spec is None or (args.cooperative_memory and args.resident_phase_commits
         and args.original_facing_groups and args.action_readback and args.metadata_oracle is not None
         and args.action=='lance_walk' and args.max_phases==1 and args.prefix_copy_manifest is None),
         'Raw witness requires the exact fresh original one-phase diagnostic role')
    sys.path.insert(0,str(HERE))
    authority_options=dict(action_readback=args.action_readback)
    if raw_a0 is not None:authority_options['raw_a0_authority']=raw_a0
    if args.resident_phase_commits:
        authority_options.update(resident_phase_commits=True,action=args.action,max_phases=args.max_phases)
    if args.metadata_oracle is not None:authority_options['metadata_oracle']=args.metadata_oracle
    if args.original_facing_groups:authority_options['original_facing_groups']=True
    resident_authority=authorize_cooperative_memory(**authority_options)if args.cooperative_memory else None
    raw_mode=None
    if args.raw_float_witness_spec is not None:
        import resource_safety
        from raw_float_mode import WorkerMode
        raw_mode=WorkerMode(args.raw_float_witness_spec,raw_safety or resource_safety,args.source_ref)
    from material_probe import await_start
    await_start(args.start_token)  # No Blender/NumPy/source imports before the hard-Job START.
    pressure_gate=None
    if args.cooperative_memory:
        current_authority=authorize_cooperative_memory(**authority_options)  # Renew before assets.
        if args.resident_phase_commits:
            need(current_authority==resident_authority,'Resident window ceiling changed after initial authority')
        from pressure_gate import PressureGate,_read
        pressure_gate=PressureGate.from_start(args.start_token)
        need(_read(pressure_gate.token)[0].get('jobCommitLimitBytes')==ADAPTIVE_JOB_BYTES,
             'Exact adaptive6GiB Job required')
    if raw_mode is not None:raw_mode.bookend()  # Renew exact spec/authority before assets.
    from hybrid_batch_probe import pin_sources,source_paths
    from execution_inputs import ExecutionInputs
    own=[HERE/name for name in ('action_export.py','phase_export.py','phase_spool.py','packet_pipeline.py',
        'shadow_client.py','shadow_service.py','shadow_raster.py','native_packet.py','native_shadow/bridge.py',
        'native_shadow/build.py','native_shadow/batch.c','native_shadow/pillow_polygon.inc','native_shadow/LICENSE.Pillow')]
    own.append(HERE/'SHADOW_RUNTIME_LOCK.json')
    own.append(FROZEN.parent/'first_test_20261022/fast_shadow.py')
    if pressure_gate is not None:
        own.extend(HERE/name for name in ('pressure_gate.py','adaptive_memory.py','resource_safety.py','work_envelope.py'))
    if args.action_readback:
        own.extend(HERE/name for name in ('action_export_readback.py','action_readback.py','pool_readback.py',
            'cycles_readback.py','image_residency.py','view_probe.py'))
    if args.original_facing_groups:own.append(HERE/'original_facing_group.py')
    handoff_name = 'ordinary_production_no_builtin_depth_20261211'
    trace_handoff = args.bank.resolve() == NATIVE/'fast_pilot_banks'/handoff_name
    if trace_handoff:
        import resource_safety
        hold = resource_safety.require_released_hold()
        owner = hold.get('ordinaryResidentOwner')
        need(args.action == 'lance_walk' and args.max_phases == 3 and raw_mode is None
             and args.original_facing_groups and args.action_readback and args.resident_phase_commits
             and resident_authority == resident_window('lance_walk', 3)
             and args.out.resolve() == WORK/HERE.name/handoff_name/'supervisor'/'worker'
             and args.scratch.resolve() == NATIVE/'fast_pilot_scratch'/handoff_name
             and type(owner) is dict and owner.get('schema') == 'cat-ordinary-resident-owner/1'
             and hold.get('authoritySource') == args.source_ref,
             'Exact isolated ordinary resident production handoff scope required')
        own.extend(HERE/name for name in ('production_handoff.py','phase2_coverage.py'))
    if raw_mode is not None:own.extend(HERE/name for name in ('raw_float_mode.py','raw_depth_probe.py'))
    if raw_a0 is not None:own.extend(HERE/name for name in ('raw_a0_authority.py','raw_a0_executable_lease.py'))
    if args.cooperative_memory:
        own.extend((HERE/'source_file_hashes.py',ROOT/'art/cataphract/review/relaxed_idle_r109/native.py'))
    pins=pin_sources(args.source_ref,paths=source_paths()+own)
    from git_batch_reader import GitBatchReader
    execution=ExecutionInputs(ROOT,args.source_ref,args.action,committed_reader=GitBatchReader)
    metadata_option=None
    if args.metadata_oracle is not None:
        from metadata_option import MetadataOption
        metadata_option=MetadataOption(args.metadata_oracle,work_root=ROOT/'_work')
        metadata_receipt=Path(args.start_token).parent/'QUALIFIED_METADATA.json'
        need(not metadata_receipt.exists(),'Fresh qualified metadata receipt required; preserve prior proof')
        metadata_option.publish(metadata_receipt)
    from shadow_client import ShadowClient
    cleanup_progress=CleanupProgress(args.out/'CLEANUP_PROGRESS.jsonl') if args.cooperative_memory else None
    shadow_options={'max_job_bytes':ADAPTIVE_JOB_BYTES} if args.cooperative_memory else {}
    runtime_proof=ShadowClient.preflight_runtime(args.python,args.dll,args.build_manifest,
        Path(args.start_token).parent/'shadow_preflight',**shadow_options)
    need(type(runtime_proof) is dict and all(runtime_proof.get(key) is True
        for key in ('complete','closed','child_exited_zero')),'Closed shadow runtime preflight required before actor imports')
    runtime_proof_path=Path(args.start_token).parent/'SHADOW_RUNTIME_PREFLIGHT.json'
    save(runtime_proof_path,runtime_proof,exclusive=True)
    runtime_proof_pin=pin(runtime_proof_path)
    import bpy
    from hybrid_batch import create_capture,inventory_cases
    from assembly_probe import shadow_catalog,freeze_snapshot_boundary,clear_owned_snapshot
    from source_refs import load_prepared
    from native_packet import encode
    encode=partial(encode,original_facing_groups=True) if args.original_facing_groups else encode
    from phase_export import PhaseExporter
    from shadow_service import verify_build
    low=HERE.parent/'cataphract-low-memory-pilot-20261029'
    spec=importlib.util.spec_from_file_location('cat_fast_action_reference',low/'reference.py')
    reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
    reference.committed_reader=GitBatchReader
    catalog=read(FROZEN/'inputs.json');item=catalog_action(catalog,args.action)
    recipe=dict(producer_commit=CORE,recipe_sha256={p.name:reference.sha(p) for p in FROZEN.glob('*.py')},
                input_catalog_sha256=reference.sha(FROZEN/'inputs.json'),action=item)
    reference.frozen_sources(recipe)
    spec=importlib.util.spec_from_file_location('cat_fast_action_native_writer',FROZEN/'export_action.py')
    original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
    need(args.python.resolve()==Path(original.PYTHON).resolve(),'Use the frozen shadow Python runtime')
    scratch=validate_scratch(args.scratch,args.bank);cache=args.cache.resolve()
    need(cache.is_file() and cache.is_relative_to(FAST/'prepared'),'Existing owned verified preparation cache required')
    if args.action_readback or metadata_option is not None:
        from view_probe import validated_preparation_hit
        def cached_only(path,root,loadout,**kwargs):
            def refuse(): raise RuntimeError('Action readback/metadata requires an existing verified prepared cache hit')
            return load_prepared(path,root,loadout,discovery_context_factory=kwargs.get('discovery_context_factory',refuse))
        prepared,preparation=validated_preparation_hit(cached_only,cache,ROOT,sys.modules['loadout'],
            lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes)))
    else: prepared,_=load_prepared(cache,ROOT,sys.modules['loadout'])
    if args.action_readback:
        from action_export_readback import action_scope
        from action_readback import ActionPoolReadback
        from image_residency import ImageResidency
    provenance=dict(source_ref=args.source_ref,source_files=pins,shadow_runtime_preflight=runtime_proof_pin)
    if args.original_facing_groups:provenance['original_facing_groups']=True
    if raw_mode is not None:provenance['raw_float_witness_spec']=raw_mode.spec_pin
    if args.action_readback or metadata_option is not None:provenance['prepared_cache']=preparation
    if metadata_option is not None:provenance['qualified_metadata_reference']=metadata_option.report()
    if args.prefix_copy_manifest is not None:provenance['original_prefix_copy']=pin(args.prefix_copy_manifest)
    identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
    class Capture:
        _adaptive_gate=None
        _original_plan_policy=None
        _construction_profile_path=None
        _source_hash_scope=staticmethod(nullcontext)
        def __init__(self,action):
            self._adaptive_gate=pressure_gate
            self.capture=self.boundary=None
            options={} if pressure_gate is None else dict(stage=adaptive_capture_stage(pressure_gate))
            if self._original_plan_policy is not None:
                options.update(max_contexts=30,max_pixels=2*2**20,plan_policy=self._original_plan_policy)
            try:
                with self._source_hash_scope():
                    if self._construction_profile_path is None:
                        self.capture=create_capture(action,scratch,full_inventory=True,prepared=prepared,encoder=encode,**options)
                    else:
                        self.capture=profile_capture_constructor(create_capture,action,scratch,
                            full_inventory=True,prepared=prepared,encoder=encode,output=self._construction_profile_path,**options)
                    # Freeze the empty pool before scope exit can refuse. The
                    # returned pool is already ours even if __init__ cannot return.
                    self.boundary=freeze_snapshot_boundary(self.capture,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
            except BaseException as primary:
                if self.capture is not None:
                    try:self._close_owned()
                    except BaseException as cleanup:
                        primary.add_note('Owned construction cleanup: '+repr(cleanup)[:2048])
                raise
        def __getattr__(self,name):return getattr(self.capture,name)
        @property
        def readback_capture(self):return self.capture
        def verify(self):
            with self._source_hash_scope():return self.capture.verify()
        def close(self):
            entered=False
            try:
                with self._source_hash_scope():
                    entered=True
                    return self._close_owned()
            except BaseException as primary:
                if not entered:
                    # Hash/module refusal must not prevent audited owned-ID
                    # retirement. Neither cleanup function calls native.sha.
                    # The guard failure is still rethrown and never earns success.
                    try:self._close_owned()
                    except BaseException as cleanup:
                        primary.add_note('Owned cleanup after hash refusal: '+repr(cleanup)[:2048])
                raise
        def _close_owned(self):
            missing=[key for key in ('matrices','points','triangles') if not hasattr(self.capture,key)]
            if missing:
                need(self.capture.phase is None and not self.capture.clones,
                     'Missing numeric snapshot state on an active pose')
                for key in missing:setattr(self.capture,key,{})
            pool_failure=None
            try:
                if cleanup_progress is not None:cleanup_progress('capture_pool','before')
                pool=self.capture.close()
                if cleanup_progress is not None:cleanup_progress('capture_pool','after')
            except BaseException as error:
                pool_failure=error
                raise
            finally:
                try:
                    if cleanup_progress is not None:cleanup_progress('snapshot_clear','before')
                    snapshot=clear_owned_snapshot(self.capture,self.boundary,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
                    if cleanup_progress is not None:cleanup_progress('snapshot_clear','after')
                except BaseException as cleanup:
                    if pool_failure is not None:pool_failure.add_note('Owned snapshot cleanup: '+repr(cleanup)[:2048])
                    else:raise
            if self._adaptive_gate is not None:
                need(pool.get('complete') is True and pool.get('remaining_owned_ids')==0
                     and not any(getattr(self.capture,key) for key in ('clones','matrices','points','triangles')),
                     'Adaptive pool and numeric snapshot cleanup must be complete')
                return dict(complete=True,remaining_owned_resources=0,pool=pool,snapshot=snapshot)
            return snapshot
    if args.original_facing_groups:
        from original_facing_group import OriginalFacingGroupPlanner
        Capture._original_plan_policy=OriginalFacingGroupPlanner
    if args.cooperative_memory:
        from source_file_hashes import SourceFileHashScope
        source_hash_path=ROOT/'art/cataphract/review/relaxed_idle_r109/native.py'
        source_hash_pin=pins[source_hash_path.relative_to(ROOT).as_posix()]['sha256']
        @contextmanager
        def source_hash_context():
            with SourceFileHashScope(source_hash_path) as scope:
                scope.bind(sys.modules['loadout'].n,expected_sha256=source_hash_pin)
                yield
        Capture._source_hash_scope=staticmethod(source_hash_context)
        from resource_safety import require_released_hold
        if construction_profile_option(require_released_hold(raw_a0)):
            Capture._construction_profile_path=args.out/'CONSTRUCTION_PROFILE.json'
    executed_sources=ExecutedHelperWitness(pins)
    def verify(stage):
        if args.resident_phase_commits:
            need(authorize_cooperative_memory(**authority_options)==resident_authority,
                 'Resident window ceiling changed during the worker session')
        execution.verify(stage);reference.frozen_sources(recipe);verify_build(args.dll,args.build_manifest)
        loaded=[Path(m.__file__) for m in list(sys.modules.values()) if isinstance(getattr(m,'__file__',None),str)
                and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix=='.py']
        actual=pin_sources(args.source_ref,paths=[ROOT/p for p in pins]+loaded)
        witness=executed_sources.verify(stage,actual)
        witness['source_ref']=args.source_ref
        return witness
    _,shadows=shadow_catalog()
    readback_options={} if cleanup_progress is None else dict(cleanup_progress=cleanup_progress)
    if trace_handoff:
        readback_options['omit_builtin_depth']=True
    options={} if not args.action_readback else dict(readback_factory=lambda capture,guard:action_scope(
        capture,guard,bpy=bpy,execution=execution,source_ref=args.source_ref,identity=identity,verify_inputs=verify,**readback_options))
    def metadata_images(capture):
        from image_residency import ImageResidency
        cap=capture.readback_capture
        return ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:bpy.context.scene,
            materials_getter=lambda:bpy.data.materials,main_identity=identity,max_trees=4096)
    metadata_finish=None if metadata_option is None else MetadataFinalizer(metadata_option,
        Path(args.start_token).parent/'QUALIFIED_METADATA.json',images_factory=metadata_images)
    selected_phase_factory=partial(PhaseExporter,encoder=encode) if args.original_facing_groups else PhaseExporter
    handoff = None
    if trace_handoff:
        from production_handoff import ProductionHandoff
        handoff = ProductionHandoff()
        selected_phase_factory = partial(selected_phase_factory, production_handoff=handoff)
    driver=ActionExporter(catalog,args.action,args.bank,args.out,recipe,provenance,
        (*inventory_cases(),*shadows),capture_factory=Capture,writer_factory=original.Writer,
        shadow_factory=lambda:ShadowClient(args.python,args.dll,args.build_manifest,args.out/'shadow',**shadow_options),
        phase_factory=selected_phase_factory,
        verify_inputs=verify,stop_path=args.start_token.parent/'STOP',
        pressure_gate=pressure_gate,metadata_finish=metadata_finish,resident_phase_commits=args.resident_phase_commits,
        cleanup_progress=cleanup_progress,**options)
    if raw_mode is not None:
        # Normal phase factories keep their original constructor/call protocol.
        driver.phase_factory=raw_mode.phase_factory(encode,source_guard_validator=driver._validate_source_guard)
    failure=None;raw_recorded=None
    try:
        if metadata_option is not None:
            loadout=sys.modules['loadout']
            need(Path(loadout.__file__).resolve()==FROZEN/'loadout.py','Actual retained native loadout required')
            image_class=sys.modules['hybrid_batch'].staged.efficient.speed_capture.cache.Images
            metadata_option.activate(loadout.n,image_class,identity=identity,
                decoder=(bpy.app.version_string,bpy.app.build_hash.hex()),
                native_path=ROOT/'art/cataphract/review/relaxed_idle_r109/native.py',image_path=FROZEN/'image_reuse.py')
        result=driver.run(args.max_phases)
    except BaseException as error:
        failure=error
        if raw_mode is not None and raw_mode.recorded(error):raw_recorded=error
        else:raise
    finally:
        try:
            if handoff is not None:
                try:
                    save(args.out/'PRODUCTION_HANDOFF.json',handoff.report(),exclusive=True)
                except BaseException as trace_error:
                    if failure is None:
                        raise
                    failure.add_note('Production handoff report could not be saved: '+repr(trace_error))
        finally:
            if metadata_finish is not None:
                try:metadata_finish()
                except BaseException as cleanup:
                    if failure is not None:raise BaseExceptionGroup('Action and metadata cleanup failed',[failure,cleanup])
                    raise
    if raw_recorded is not None:
        certificate=raw_mode.finish_worker(raw_recorded,driver,args.start_token,prefix_state)
        print('## RAW diagnostic worker cleaned; parent process/Job closure pending',certificate,flush=True)
        return certificate
    print('## FAST finite action window',args.action,result['phase_begin'],result['phase_end'],flush=True)


if __name__=='__main__': main()
