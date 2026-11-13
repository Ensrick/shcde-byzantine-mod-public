"""Explicit capability for one isolated1..4-phase FAST bank pilot; no bulk mode.

The existing supervisor still owns Job/START/affinity/resource monitoring. Its
default bank-argument refusal changes only for this exact validated capability.
No command here installs art, opens the desktop or qualifies rendering quality.
"""
import argparse
import ast
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import resource_safety
assert Path(resource_safety.__file__).resolve()==HERE/'resource_safety.py'
ROOT=HERE.parents[1]
WORK=ROOT/'_work/cataphract-fast-export-20261102'
NATIVE=ROOT/'_work/cataphract-full-variants-20261028'
PILOT_BANKS=NATIVE/'fast_pilot_banks'
PILOT_SCRATCH=NATIVE/'fast_pilot_scratch'
WORKER=HERE/'action_export.py'
MAX_JOB_BYTES=21*2**28  #5.25GiB, including owned shadow descendants.
ADAPTIVE_EXPORT_JOB_BYTES=6*2**30  # Explicit cooperative export role only.


def need(ok,message):
    if not ok:raise ValueError(message)


def committed(path,source_ref):
    raw=path.read_bytes();relative=path.relative_to(ROOT).as_posix()
    canonical=subprocess.check_output(['git','-C',str(ROOT),'show',source_ref+':'+relative],
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=20)
    need(raw.replace(b'\r\n',b'\n')==canonical,'Uncommitted finite pilot source: '+relative)
    return dict(path=str(path),source_ref=source_ref,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


class CommittedBlobBatch:
    MAX_REQUESTS = 32
    MAX_BLOB = 256 * 1024
    MAX_TOTAL = 8 * 1024 * 1024
    MAX_STDERR = 64 * 1024

    def __init__(self, root, paths, source_ref, *, git='git', environment=None):
        import re
        self.root = Path(root).resolve()
        if type(source_ref) is not str or re.fullmatch('[0-9a-f]{40}', source_ref) is None:
            raise ValueError('Full immutable source reference required')
        self.source_ref = source_ref
        paths = tuple(Path(value) for value in paths)
        if not 1 <= len(paths) <= self.MAX_REQUESTS:
            raise ValueError('Finite explicit committed-source domain required')
        relatives = tuple(self._relative(path) for path in paths)
        query = b''.join((source_ref + ':' + name + '\n').encode('utf-8') for name in relatives)
        if len(query) > 16384:
            raise ValueError('Bounded Git request bytes required')
        self.proof = dict(gitInvocations=0, requestedObjects=len(paths), payloadBytes=0,
                          terminal=False, pipesClosed=False, processHandleClosed=False,
                          readerThreadsJoined=False, cleanupErrors=[],
                          outerGuardianRequired=True, fullProcessTreeClosureClaim=False)
        self._blobs = self._read(git, environment, query, relatives)

    def _relative(self, path):
        if not path.is_absolute():
            raise ValueError('Absolute current-source path required')
        relative = path.relative_to(self.root).as_posix()
        if '..' in Path(relative).parts or any(character in relative for character in ('\n', '\r', '\0')):
            raise ValueError('One unambiguous Git request per source path required')
        return relative

    def verify_source(self, path, source_ref):
        path = Path(path)
        relative = self._relative(path)
        if type(source_ref) is not str or source_ref != self.source_ref or relative not in self._blobs:
            raise ValueError('Exact immutable batch reference/domain required')
        # Actual current bytes are read NOW at each former committed() call,
        # including repeated paths. No remembered hash/stat can admit them.
        with path.open('rb') as stream:
            raw = stream.read(self.MAX_BLOB + 1)
        if len(raw) > self.MAX_BLOB or raw.replace(b'\r\n', b'\n') != self._blobs[relative]:
            raise ValueError('Uncommitted finite pilot source: ' + relative)
        return dict(path=str(path), source_ref=source_ref, bytes=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest())

    def _read(self, git, environment, query, relatives):
        import re
        import threading
        import time
        blobs, errors, stderr = {}, [], bytearray()
        failed = threading.Event()
        process, threads = None, []
        pending = None
        started = time.perf_counter()

        def problem(error):
            if len(errors) < 4:
                errors.append(error)
            failed.set()

        def exact(stream, count):
            chunks, remaining = [], count
            while remaining:
                block = stream.read(min(65536, remaining))
                if not block:
                    raise ValueError('Truncated immutable Git object')
                chunks.append(block)
                remaining -= len(block)
            return b''.join(chunks)

        def output():
            try:
                total = 0
                for relative in relatives:
                    header = process.stdout.readline(4097)
                    if len(header) > 4096 or not header.endswith(b'\n'):
                        raise ValueError('Bounded complete Git batch header required')
                    fields = header[:-1].split(b' ')
                    if (len(fields) != 3 or re.fullmatch(b'[0-9a-f]{40}', fields[0]) is None
                            or fields[1] != b'blob' or re.fullmatch(b'0|[1-9][0-9]{0,8}', fields[2]) is None):
                        raise ValueError('Exact existing blob type/size required; missing/tree/ref refused')
                    size = int(fields[2])
                    total += size
                    if size > self.MAX_BLOB or total > self.MAX_TOTAL:
                        raise ValueError('Immutable source blob byte cap exceeded')
                    value = exact(process.stdout, size)
                    if exact(process.stdout, 1) != b'\n':
                        raise ValueError('Exact Git object framing required')
                    if relative in blobs and blobs[relative] != value:
                        raise ValueError('Immutable duplicate object changed within batch')
                    blobs[relative] = value
                if process.stdout.read(1):
                    raise ValueError('Unexpected extra Git batch output')
                self.proof['payloadBytes'] = total
            except BaseException as error:
                problem(error)

        def diagnostic():
            try:
                while block := process.stderr.read(4096):
                    if len(stderr) + len(block) > self.MAX_STDERR:
                        raise ValueError('Bounded Git diagnostic output required')
                    stderr.extend(block)
            except BaseException as error:
                problem(error)

        def input_data():
            try:
                remaining = memoryview(query)
                while remaining:
                    written = process.stdin.write(remaining)
                    if type(written) is not int or not 0 < written <= len(remaining):
                        raise OSError('Git batch stdin did not accept finite request')
                    remaining = remaining[written:]
                process.stdin.close()
            except BaseException as error:
                problem(error)

        try:
            # Same native Git and repository; no shell, filters, history walker,
            # replacement environment or new Job. Only immutable object reads.
            process = subprocess.Popen([str(git), '-C', str(self.root), 'cat-file', '--batch'],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                bufsize=0, env=environment,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.proof['gitInvocations'] = 1
            threads = [threading.Thread(target=output), threading.Thread(target=diagnostic),
                       threading.Thread(target=input_data)]
            for thread in threads:
                thread.start()
            while process.poll() is None:
                if failed.wait(.01):
                    raise errors[0]
                if time.perf_counter() - started >= 20.:
                    raise subprocess.TimeoutExpired(process.args, 20.)
            if process.wait(0) != 0:
                raise subprocess.CalledProcessError(process.returncode, process.args, stderr=bytes(stderr))
        except BaseException as error:
            pending = error
        finally:
            if process is not None:
                # Close only this created Git process. Failure cannot skip any
                # independent terminal/pipe/handle cleanup attempt.
                try:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=1.5)
                    self.proof['terminal'] = True
                except BaseException as error:
                    self.proof['cleanupErrors'].append(repr(error))
                join_deadline = time.perf_counter() + 2.
                for thread in threads:
                    try:
                        if thread.ident is not None:
                            thread.join(max(0., join_deadline - time.perf_counter()))
                    except BaseException as error:
                        self.proof['cleanupErrors'].append(repr(error))
                joined = all(not thread.is_alive() for thread in threads) and time.perf_counter() <= join_deadline
                self.proof['readerThreadsJoined'] = joined
                if joined:
                    pipe_errors = []
                    for stream in (process.stdin, process.stdout, process.stderr):
                        try:
                            stream.close()
                        except BaseException as error:
                            pipe_errors.append(repr(error))
                    self.proof['cleanupErrors'].extend(pipe_errors)
                    self.proof['pipesClosed'] = not pipe_errors
                else:
                    self.proof['cleanupErrors'].append('Unjoined Git I/O; no close beneath live pipe reader')
                if self.proof['terminal']:
                    try:
                        if hasattr(process, '_handle'):
                            process._handle.Close()
                        self.proof['processHandleClosed'] = True
                    except BaseException as error:
                        self.proof['cleanupErrors'].append(repr(error))
        if pending is None and errors:
            pending = errors[0]
        if pending is None and self.proof['cleanupErrors']:
            pending = RuntimeError('Git batch cleanup failed')
        self.proof['elapsedSeconds'] = time.perf_counter() - started
        self.proof['stderrBytes'] = len(stderr)
        self.proof['stderrTailUtf8'] = bytes(stderr[-4096:]).decode('utf-8', 'replace')
        self.proof['ioErrors'] = [repr(error)[:512] for error in errors]
        if pending is None and self.proof['elapsedSeconds'] > 20.:
            pending = subprocess.TimeoutExpired(process.args, 20.)
        if pending is not None:
            pending.stderr = bytes(stderr)
            pending.batch_proof = dict(self.proof)
            for error in errors[:4]:
                if error is not pending:
                    pending.add_note('Git batch I/O: ' + repr(error)[:512])
            for error in self.proof['cleanupErrors'][:4]:
                pending.add_note(error)
            raise pending
        return blobs


def state(path):
    value=path.stat()
    return dict(bytes=value.st_size,mtime_ns=value.st_mtime_ns,inode=value.st_ino,device=value.st_dev,links=value.st_nlink)


@dataclass(frozen=True)
class ResidentWindow:
    """Explicit finite window within one canonical action; never live credit."""
    action:str
    max_phases:int

    def __post_init__(self):
        from action_export import COUNTS
        need(type(self.action)is str and self.action in COUNTS and type(self.max_phases)is int
             and 1<=self.max_phases<=COUNTS[self.action],'Resident window must fit one frozen action')

    @property
    def record(self):return dict(action=self.action,maxPhases=self.max_phases)

    @classmethod
    def read(cls,record):
        need(type(record)is dict and set(record)=={'action','maxPhases'},'Exact resident window descriptor required')
        return cls(record['action'],record['maxPhases'])

    def authorize(self,hold):
        ceiling=ResidentWindow.read(hold.get('residentWindow'))
        need(ceiling.action==self.action and self.max_phases<=ceiling.max_phases,
             'Resident request exceeds its exact released action/window ceiling')
        return ceiling


class ClosedFastCheckpoint:
    """Parent-only closed credit; snapshots never point at mutable progress.

    SUPERVISION is existing supervisor evidence, not caller-supplied booleans.
    Loading is read-only; only the frozen Writer may truncate generated tails.
    """
    SCHEMA='cat-fast-parent-closed-checkpoint/1'

    @property
    def supervision(self):
        return deepcopy(self._supervision)

    @staticmethod
    def _layout(policy,original_facing_groups):
        declared=policy.get('original_facing_groups',False)
        need(type(original_facing_groups)is bool and type(declared)is bool
             and declared is original_facing_groups,'Closed FAST original-facing layout differs')

    @staticmethod
    def _sources(rows,source_ref,verify_source):
        need(type(rows) is dict and rows,'Complete FAST execution sources required')
        for relative,row in rows.items():
            path=(ROOT/relative).resolve()
            need(path.is_relative_to(ROOT) and type(row) is dict,'Owned source identity required')
            actual=verify_source(path,source_ref)
            need(all(actual.get(k)==row.get(k) for k in ('bytes','sha256')),'Closed FAST source bytes changed')

    @staticmethod
    def _retired(report,source_ref,bank,action,verify_source,*,yielded=False,resident_window=None,
                 original_facing_groups=False):
        need(report.get('schema')=='cat-fast-pilot-supervision/1'
             and type(report.get('pid')) is int and report['pid']>0
             and type(report.get('exitCode')) is int and report['exitCode']==0
             and report.get('ownedJobCloseCompleted') is True
             and report.get('error') is None and report.get('cleanupErrors')==[],
             'Actual clean process exit and owned Job closure evidence required')
        normal=report.get('state')=='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED' and report.get('reason') is None
        pending=(report.get('state')=='UNACKNOWLEDGED_PAUSE_REQUIRES_COMPLETION_PROOF'
                 and report.get('reason')=='parent-natural-completion-proof-required'
                 and report.get('parentCompletionProofRequired') is True and report.get('adaptiveYielded') is False)
        cooperative=(report.get('state')=='YIELDED_FOR_MEMORY' and report.get('reason')=='adaptive-memory-yield'
                     and report.get('adaptiveYielded') is True)
        need(cooperative if yielded else normal or pending or resident_window is not None and cooperative,
             'Exact natural completion or explicit verified cooperative yield required')
        need(report.get('bankWriter') is True and report.get('workerRuntime')=='blender'
             and report.get('blenderThreads')==2 and report.get('hardJobCommitLimitBytes')==ADAPTIVE_EXPORT_JOB_BYTES
             and report.get('workEnvelope',{}).get('stage')=='adaptive-export-phase',
             'Exact adaptive export supervisor role required')
        argv=report.get('argv');need(type(argv) is list and str(WORKER) in argv,'Exact supervised FAST worker required')
        maximum=1 if resident_window is None else resident_window.max_phases
        for flag,value in (('--source-ref',source_ref),('--bank',str(bank)),('--action',action),('--max-phases',str(maximum))):
            need(argv.count(flag)==1 and argv[argv.index(flag)+1]==value,'Supervised FAST arguments changed')
        need(argv.count('--resident-phase-commits')==(0 if resident_window is None else 1),
             'Explicit resident supervision flag differs')
        need(type(original_facing_groups)is bool
             and argv.count('--original-facing-groups')==(1 if original_facing_groups else 0),
             'Explicit original-facing supervision flag differs')
        if original_facing_groups:
            need(action=='lance_walk' and resident_window is not None and argv.count('--action-readback')==1
                 and type(report.get('admissionResidentEstimateBytes'))is int
                 and report['admissionResidentEstimateBytes']==4*2**30,
                 'Original-facing supervision requires resident readback and4GiB estimate')
        need(argv.count('--cooperative-memory')==1 and argv.count('--out')==1,'Cooperative one-phase worker required')
        sources=report.get('sources');need(type(sources) is list,'Supervisor source pins required')
        by_path={row['path']:row for row in sources}
        need(len(by_path)==len(sources) and {str(WORKER),str(HERE/'supervise.py')}<=set(by_path),
             'Supervisor and worker source witnesses required')
        for path,row in by_path.items():
            actual=verify_source(Path(path),source_ref)
            need(all(actual.get(k)==row.get(k) for k in ('bytes','sha256')),'Supervisor execution bytes changed')
        return Path(argv[argv.index('--out')+1]).resolve()

    @classmethod
    def _zero(cls,bank,action,source_ref,supervision,verify_source,*,resident_window=None,
              original_facing_groups=False):
        import action_export as driver
        bank=Path(bank).resolve();folder=bank/action
        need(bank.is_relative_to(PILOT_BANKS) and bank!=PILOT_BANKS
             and set(p.name for p in bank.iterdir())=={action} and not (folder/'progress.json').exists(),
             'Zero-credit yield requires no progress or unknown bank files/lock')
        report=driver.pinned(supervision)
        layout={} if not original_facing_groups else dict(original_facing_groups=True)
        attempt=cls._retired(report,source_ref,bank,action,verify_source,yielded=True,resident_window=resident_window,**layout)
        supervisor_root=Path(supervision['path']).parent
        need(attempt.is_relative_to(supervisor_root) and attempt!=supervisor_root,
             'Worker output must belong below its actual supervisor root')
        adaptive=report.get('adaptiveMemory',{});ack_pin=driver.pin(supervisor_root/'MEMORY_QUIESCED.json')
        ack=driver.pinned(ack_pin)
        need(ack==adaptive.get('acknowledgment') and ack_pin['sha256']==adaptive.get('acknowledgmentSha256')
             and ack.get('session')==adaptive.get('session') and ack.get('pid')==report['pid']
             and ack.get('checkpoint') is None and ack.get('cleanup_report')==
             dict(complete=True,remaining_owned_resources=0,errors=[]),'Actual zero-owner zero-credit acknowledgment required')
        recipe_pin=driver.pin(folder/'recipe.json');recipe=driver.pinned(recipe_pin)
        policy_pin=driver.pin(attempt/'POLICY.json');policy=driver.pinned(policy_pin)
        cls._layout(policy,original_facing_groups)
        completion_pin=driver.pin(attempt/'END.json');completion=driver.pinned(completion_pin)
        if resident_window is not None:
            need(policy.get('resident_window')==completion.get('resident_window')==resident_window.record,
                 'Zero-credit resident window differs')
        item=driver.catalog_action(driver.read(driver.FROZEN/'inputs.json'),action)
        frozen=driver.pinned(recipe['frozen_recipe']);keys=tuple(recipe.get('keys',()))
        need(recipe.get('schema')=='cat-fast-destination-recipe/1' and len(keys)==len(set(keys))==80
             and all(re.fullmatch('[A-Za-z0-9_]+',k) for k in keys) and frozen.get('producer_commit')==driver.CORE
             and frozen.get('action')==item,'Canonical owned zero-prefix recipe required')
        need(policy.get('schema')=='cat-fast-action-policy/1' and policy.get('source_ref')==source_ref
             and policy.get('recipe')==recipe_pin and policy.get('frozen_recipe')==recipe['frozen_recipe']
             and policy.get('keys')==list(keys) and policy.get('representation')==recipe.get('representation')=='pbr2x'
             and policy.get('compression_level')==recipe.get('compression_level')==1
             and policy.get('source_guard_before',{}).get(driver.GUARD) is True,'Zero-credit policy differs')
        cls._sources(policy.get('source_files'),source_ref,verify_source)
        need(completion.get('complete') is False and completion.get('yielded_for_memory') is True
             and completion.get('cleanup_errors')==[] and completion.get('source_ref')==source_ref
             and completion.get('action')==action and completion.get('phase_begin')==completion.get('phase_end')==0,
             'Closed zero-credit worker unwind required')
        allowed={'recipe.json'}|{key+suffix for key in keys for suffix in ('.bin.partial','.idx.partial')}
        domain={p.name for p in folder.iterdir()}
        need(domain<=allowed,'Unknown zero-prefix action files')
        files=[Path(supervision['path']),supervisor_root/'MEMORY_QUIESCED.json',folder/'recipe.json',
               Path(recipe['frozen_recipe']['path']),attempt/'POLICY.json',attempt/'END.json']
        prefixes={key:dict(slots=0,data_bytes=0,index_sha256=hashlib.sha256(b'').hexdigest()) for key in keys}
        for key in keys:
            pair=[folder/(key+s) for s in ('.bin.partial','.idx.partial')]
            need(pair[0].exists()==pair[1].exists(),'Incomplete zero-prefix stream pair')
            if pair[0].exists():
                need(all(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 for p in pair),
                     'Private canonical zero-prefix tails required')
                files.extend(pair)
        progress=dict(phases_done=0,prefixes=prefixes,fast_policy=policy_pin,fast_completion=completion_pin)
        return dict(progress=progress,done=0,terminal=False,files=files,file_domain=sorted(domain),recipe=recipe_pin)

    @staticmethod
    def _streams(folder,keys,done,prefixes,terminal):
        files=[]
        for key in keys:
            data=folder/(key+('.bin' if terminal else '.bin.partial'))
            index=folder/(key+('.bin.idx' if terminal else '.idx.partial'))
            need(data.is_file() and index.is_file() and data.resolve()==data and index.resolve()==index
                 and data.stat().st_nlink==index.stat().st_nlink==1,
                 'Private complete native streams required')
            with index.open('rb') as table,data.open('rb') as payload:
                if terminal:need(table.read(8)==struct.pack('<4sI',b'CIX1',done*8),'Final CIX header differs')
                raw=table.read(done*8*44);need(len(raw)==done*8*44,'Closed native index prefix truncated')
                end=0
                for offset in range(0,len(raw),44):
                    row=raw[offset:offset+44];start,length=struct.unpack('<qI',row[:12])
                    need(start==end and 8<=length<=64*1024**2,'Closed native index range differs')
                    packet=payload.read(length)
                    need(len(packet)==length and hashlib.sha256(packet).digest()==row[12:]
                         and packet[:4]==(b'CSH1' if key.startswith('shadow_') else b'CLY1'),
                         'Closed native packet digest or magic differs')
                    end+=length
                expected=dict(slots=done*8,data_bytes=end,index_sha256=hashlib.sha256(raw).hexdigest())
                need(prefixes[key]==expected,'Closed native prefix fingerprint differs')
                need(data.stat().st_size>=end and (not terminal or
                     data.stat().st_size==end and not table.read(1)),'Native stream extent differs')
            files.extend((data,index))
        return files

    @staticmethod
    def _prefixes(folder,keys,cuts,done,terminal):
        """Read index rows once for all provisional cuts; payloads verify later."""
        cuts=set(cuts);result={cut:{}for cut in cuts}
        for key in keys:
            path=folder/(key+('.bin.idx'if terminal else'.idx.partial'))
            with path.open('rb')as stream:
                if terminal:need(stream.read(8)==struct.pack('<4sI',b'CIX1',done*8),'Resident final CIX count differs')
                digest=hashlib.sha256();end=0
                if 0 in cuts:result[0][key]=dict(slots=0,data_bytes=0,index_sha256=digest.hexdigest())
                for slot in range(done*8):
                    row=stream.read(44);need(len(row)==44,'Resident index prefix truncated')
                    offset,length=struct.unpack('<qI',row[:12])
                    need(offset==end and 8<=length<=64*1024**2,'Resident index range differs')
                    end+=length;digest.update(row)
                    cut=(slot+1)//8
                    if (slot+1)%8==0 and cut in cuts:
                        result[cut][key]=dict(slots=slot+1,data_bytes=end,index_sha256=digest.hexdigest())
        return result

    @classmethod
    def _resident(cls,folder,keys,item,progress,policy,completion,report,supervision,attempt,window,
                  original_facing_groups=False):
        import action_export as driver
        done=progress['phases_done'];begin=completion.get('phase_begin')
        need(type(begin)is int and 0<=begin<done and done-begin<=window.max_phases
             and window.action==item['action'] and policy.get('resident_window')==completion.get('resident_window')==window.record,
             'Exact resident requested/closed window required')
        stop=min(begin+window.max_phases,item['phases'])
        need(completion.get('requested_window_complete')is(done==stop),'Resident requested-window completion differs')
        cap=report.get('bankCapabilityBeforeStart')
        need(type(cap)is dict and type(cap.get('original_facing_groups',False))is bool
             and cap.get('original_facing_groups',False)is original_facing_groups,
             'Resident preSTART original-facing layout differs')
        need(type(cap)is dict and cap.get('resident_window')==window.record
             and cap.get('source_ref')==policy['source_ref'] and cap.get('action')==item['action']
             and cap.get('bank')==str(folder.parent) and cap.get('max_phases')==window.max_phases
             and cap.get('bank_proof',{}).get('phase_begin')==begin
             and cap.get('bank_proof',{}).get('phase_end')==stop,
             'Resident begin/end must match actual preSTART capability')
        content={k:v for k,v in cap.items()if k!='sha256'}
        need(cap.get('sha256')==hashlib.sha256(json.dumps(content,sort_keys=True,separators=(',',':')).encode()).hexdigest()
             and report.get('startToken',{}).get('bankCapabilitySha256')==cap['sha256'],
             'Resident preSTART capability hash binding differs')
        resume_pin=policy.get('resume');resume=driver.pinned(resume_pin)
        need(Path(resume_pin['path'])==attempt/'RESUME.json' and set(resume)=={'progress','recipe','prefixes'}
             and resume['recipe']==policy['recipe'],'Exact resident starting-prefix receipt required')
        need((begin==0 and resume['progress']is None) or
             (begin>0 and type(resume['progress'])is dict and resume['progress'].get('path')==str(folder/'progress.json')),
             'Resident starting progress identity differs')
        receipts=cls._prefixes(folder,keys,range(begin,done+1),done,done==item['phases'])
        need(resume['prefixes']==receipts[begin] and progress['prefixes']==receipts[done],
             'Resident closed/start prefix differs from native indices')
        rows=completion.get('provisional_phases')
        need(type(rows)is list and len(rows)==done-begin,'All resident provisional phase receipts required')
        files=[Path(resume_pin['path'])]
        for phase,record in zip(range(begin,done),rows):
            path=attempt/('PHASE_'+str(phase).zfill(6)+'.json')
            need(record.get('path')==str(path),'Resident provisional receipt belongs to another attempt')
            row=driver.pinned(record)
            need(row.get('schema')=='cat-fast-resident-phase-provisional/1' and row.get('phase_complete')is True
                 and row.get('phase_end')==phase+1 and row.get('source_frame')==item['frames'][phase]
                 and row.get('policy')==progress['fast_policy'] and row.get('prefixes')==receipts[phase+1]
                 and row.get('caller_resources_closed')is False and row.get('parent_completion_proof_required')is True,
                 'Resident provisional observation differs; no live credit')
            files.append(path)
        cooperative=report.get('state')=='YIELDED_FOR_MEMORY'
        need(cooperative is(completion.get('yielded_for_memory')is True),'Resident cooperative completion status differs')
        need(cooperative or done==stop,'Natural resident completion must close the whole requested window')
        if cooperative:
            supervisor_root=Path(supervision['path']).parent
            ack_path=supervisor_root/'MEMORY_QUIESCED.json';ack_pin=driver.pin(ack_path);ack=driver.pinned(ack_pin)
            adaptive=report.get('adaptiveMemory',{})
            need(ack==adaptive.get('acknowledgment') and ack_pin['sha256']==adaptive.get('acknowledgmentSha256')
                 and ack.get('session')==adaptive.get('session') and ack.get('pid')==report['pid']
                 and ack.get('checkpoint')==driver.pin(folder/'progress.json') and ack.get('cleanup_report')==
                 dict(complete=True,remaining_owned_resources=0,errors=[]),
                 'Actual resident closed-prefix cleanup acknowledgment required')
            files.append(ack_path)
        return files

    @classmethod
    def _inspect(cls,bank,action,source_ref,supervision,verify_source,*,resident_window=None,
                 original_facing_groups=False):
        import action_export as driver
        bank=Path(bank).resolve();folder=bank/action
        need(bank.is_relative_to(PILOT_BANKS) and bank!=PILOT_BANKS
             and set(p.name for p in bank.iterdir())=={action},'Unknown bank files or writer lock; refuse closed credit')
        item=driver.catalog_action(driver.read(driver.FROZEN/'inputs.json'),action)
        need((folder/'progress.json').is_file(),'Natural closed credit requires completed FAST progress')
        progress=driver.pinned(driver.pin(folder/'progress.json'))
        need(progress.get('schema')=='cat-fast-action-progress/1' and progress.get('action')==action
             and progress.get('producer_commit')==source_ref and progress.get('frozen_recipe_producer')==driver.CORE,
             'Explicit FAST progress provenance required')
        done=progress.get('phases_done')
        need(type(done) is int and 0<done<=item['phases'] and progress.get('phases_total')==item['phases']
             and progress.get('source_frame')==item['frames'][done-1],'Closed phase/frame domain differs')
        terminal=done==item['phases'];keys=tuple(progress['prefixes'])
        need(len(keys)==len(set(keys))==80 and all(re.fullmatch('[A-Za-z0-9_]+',k) for k in keys),
             'All80 closed native streams required')
        recipe_pin=driver.pin(folder/'recipe.json');recipe=driver.pinned(recipe_pin)
        need(recipe.get('schema')=='cat-fast-destination-recipe/1' and recipe.get('keys')==list(keys),
             'Wrapped immutable FAST recipe required')
        frozen=driver.pinned(recipe['frozen_recipe'])
        need(frozen.get('producer_commit')==driver.CORE and frozen.get('action')==item,'Frozen action recipe differs')
        policy=driver.pinned(progress['fast_policy']);completion=driver.pinned(progress['fast_completion'])
        cls._layout(policy,original_facing_groups)
        need(policy.get('schema')=='cat-fast-action-policy/1' and policy.get('source_ref')==source_ref
             and policy.get('recipe')==recipe_pin and policy.get('frozen_recipe')==recipe['frozen_recipe']
             and policy.get('keys')==list(keys) and policy.get('representation')==recipe.get('representation')=='pbr2x'
             and policy.get('compression_level')==recipe.get('compression_level')==1,'Closed FAST policy differs')
        cls._sources(policy.get('source_files'),source_ref,verify_source)
        need(completion.get('complete') is True and completion.get('cleanup_errors')==[]
             and completion.get('source_ref')==source_ref and completion.get('action')==action
             and completion.get('phase_end')==done
             and (resident_window is not None or completion.get('phase_begin')==done-1)
             and completion.get('policy')==progress['fast_policy'],'Complete guarded one-phase END required')
        guard=completion.get('source_guard_after',{})
        need(guard.get(driver.GUARD) is True and guard.get('source')==item,'Closed native source guard required')
        report=driver.pinned(supervision)
        layout={} if not original_facing_groups else dict(original_facing_groups=True)
        attempt=cls._retired(report,source_ref,bank,action,verify_source,resident_window=resident_window,**layout)
        supervisor_root=Path(supervision['path']).parent
        need(attempt.is_relative_to(supervisor_root) and attempt!=supervisor_root,
             'Worker output must belong below its actual supervisor root')
        need(Path(progress['fast_completion']['path']).parent==attempt
             and Path(progress['fast_policy']['path']).parent==attempt,'Progress belongs to another supervised attempt')
        resident_files=[]
        if resident_window is not None:
            resident_files=cls._resident(folder,keys,item,progress,policy,completion,report,supervision,attempt,resident_window,**layout)
        allowed={'recipe.json','progress.json'}|{key+suffix for key in keys for suffix in
            (('.bin','.bin.idx') if terminal else ('.bin.partial','.idx.partial'))}
        if terminal:
            allowed.add('receipt.json');receipt=driver.pinned(driver.pin(folder/'receipt.json'))
            need(progress.get('complete') is True and receipt.get('fast_completion')==progress['fast_completion']
                 and receipt.get('fast_policy')==progress['fast_policy'] and receipt.get('partial') is False,
                 'Final action receipt differs')
        else:need(progress.get('complete') is False,'Incomplete phase progress must remain partial')
        need({p.name for p in folder.iterdir()}==allowed,'Unknown or half-finalized native action domain')
        files=cls._streams(folder,keys,done,progress['prefixes'],terminal)
        files.extend(resident_files)
        files.extend(Path(row['path']) for row in (supervision,recipe_pin,recipe['frozen_recipe'],
            progress['fast_policy'],progress['fast_completion']))
        if terminal:files.append(folder/'receipt.json')
        return dict(progress=progress,done=done,terminal=terminal,files=files,file_domain=sorted(allowed),recipe=recipe_pin)

    @classmethod
    def mint(cls,path,*,bank,action,source_ref,supervision,verify_source=committed,resident_window=None,
             original_facing_groups=False):
        need(type(original_facing_groups)is bool,'Original-facing proof selection must be an exact bool')
        layout={} if not original_facing_groups else dict(original_facing_groups=True)
        return cls._mint(path,bank=bank,action=action,source_ref=source_ref,supervision=supervision,
                         verify_source=verify_source,zero=False,resident_window=resident_window,**layout)

    @classmethod
    def mint_yield(cls,path,*,bank,action,source_ref,supervision,verify_source=committed,resident_window=None,
                   original_facing_groups=False):
        need(type(original_facing_groups)is bool,'Original-facing proof selection must be an exact bool')
        layout={} if not original_facing_groups else dict(original_facing_groups=True)
        return cls._mint(path,bank=bank,action=action,source_ref=source_ref,supervision=supervision,
                         verify_source=verify_source,zero=True,resident_window=resident_window,**layout)

    @classmethod
    def _mint(cls,path,*,bank,action,source_ref,supervision,verify_source,zero,resident_window,
              original_facing_groups=False):
        import action_export as driver
        path=Path(path).resolve();bank=Path(bank).resolve();supervision=driver.pin(supervision)
        need(path.is_relative_to(WORK) and path!=WORK and not path.is_relative_to(bank),
             'Fresh parent proof must live outside its mutable bank')
        need(resident_window is None or type(resident_window)is ResidentWindow and resident_window.action==action,
             'Typed resident proof window/action required')
        options={} if resident_window is None else dict(resident_window=resident_window)
        if original_facing_groups:options['original_facing_groups']=True
        inspected=(cls._zero if zero else cls._inspect)(bank,action,source_ref,supervision,verify_source,**options)
        snapshot=path.with_name(path.name+'.progress.json')
        with snapshot.open('xb') as stream:
            stream.write(json.dumps(inspected['progress'],indent=2,allow_nan=False).encode() if zero
                         else (bank/action/'progress.json').read_bytes());stream.flush();os.fsync(stream.fileno())
        need(driver.read(snapshot)==inspected['progress'],'Progress changed while snapshotting')
        progress=inspected['progress']
        body=dict(schema=cls.SCHEMA,mode='zero-credit-yield' if zero else 'closed-window',bank=str(bank),action=action,source_ref=source_ref,
            worker_sha256=driver.sha(WORKER),supervision=supervision,progress_snapshot=driver.pin(snapshot),
            policy=progress['fast_policy'],completion=progress['fast_completion'],recipe=inspected['recipe'],
            prefixes=progress['prefixes'])
        if resident_window is not None:
            body.update(mode='resident-zero-credit-yield' if zero else'resident-closed-window',
                        resident_window=resident_window.record)
        driver.save(path,body,exclusive=True)
        return driver.pin(path)

    @classmethod
    def load(cls,proof,*,bank,action,source_ref,verify_source=committed,resident_window=None,
             original_facing_groups=False):
        need(type(original_facing_groups)is bool,'Original-facing proof selection must be an exact bool')
        import action_export as driver
        need(resident_window is None or type(resident_window)is ResidentWindow,'Typed resident proof acceptance required')
        proof=driver.pin(proof) if not isinstance(proof,dict) else proof
        body=driver.pinned(proof);bank=Path(bank).resolve()
        resident=body.get('mode')in ('resident-closed-window','resident-zero-credit-yield')
        recorded=None
        if resident:
            recorded=ResidentWindow.read(body.get('resident_window'))
            need(type(resident_window)is ResidentWindow and recorded.action==resident_window.action==action
                 and recorded.max_phases<=resident_window.max_phases,'Explicit bounded resident proof acceptance required')
        need(set(body)=={'schema','mode','bank','action','source_ref','worker_sha256','supervision','progress_snapshot',
             'policy','completion','recipe','prefixes'}|({'resident_window'}if resident else set())
             and body['schema']==cls.SCHEMA and body['bank']==str(bank)
             and body['action']==action and body['source_ref']==source_ref and body['worker_sha256']==driver.sha(WORKER),
             'Parent closed FAST checkpoint identity differs')
        snapshot=Path(body['progress_snapshot']['path'])
        need(Path(proof['path']).is_relative_to(WORK) and not Path(proof['path']).is_relative_to(bank)
             and snapshot.is_relative_to(WORK) and not snapshot.is_relative_to(bank)
             and snapshot!=Path(proof['path']) and snapshot.resolve()==snapshot and snapshot.stat().st_nlink==1,
             'Separate private immutable progress snapshot outside mutable bank required')
        progress=driver.pinned(body['progress_snapshot'])
        need(body['mode'] in ('closed-window','zero-credit-yield','resident-closed-window','resident-zero-credit-yield'),
             'Explicit closed-checkpoint mode required')
        zero=body['mode']in ('zero-credit-yield','resident-zero-credit-yield')
        if not zero:
            need(Path(body['progress_snapshot']['path']).read_bytes()==(bank/action/'progress.json').read_bytes(),
                 'Live progress differs from immutable last-closed snapshot')
        options={} if recorded is None else dict(resident_window=recorded)
        if original_facing_groups:options['original_facing_groups']=True
        inspected=(cls._zero if zero else cls._inspect)(bank,action,source_ref,body['supervision'],verify_source,**options)
        need(progress==inspected['progress'] and body['prefixes']==progress['prefixes']
             and body['policy']==progress['fast_policy'] and body['completion']==progress['fast_completion']
             and body['recipe']==inspected['recipe'],'Parent proof checkpoint bindings differ')
        self=cls();self.pin=dict(proof);self.progress=progress;self.prefixes=progress['prefixes'];self.mode=body['mode']
        self._supervision=driver.pinned(body['supervision'])
        self.done,self.terminal=inspected['done'],inspected['terminal']
        self.files=[Path(proof['path']),Path(body['progress_snapshot']['path']),*inspected['files']]
        if not zero:self.files.append(bank/action/'progress.json')
        self.bank_proof=dict(mode='parent-closed-fast-checkpoint',parent_closed_proof=self.pin,
            phase_begin=self.done,phase_end=self.done+1,file_domain=inspected['file_domain'])
        return self


class FiniteBankCapability:
    """Canonical worker args and read-only admission proof, rechecked pre-START."""
    def __init__(self,run_root,*,bank,out,scratch,cache,dll,build_manifest,python,source_ref,action,max_phases,
                 prefix_copy_manifest=None,verify_source=committed,action_readback=False,
                 cooperative_memory=False,closed_checkpoint_proof=None,metadata_oracle=None,resident_window=None,
                 original_facing_groups=False,raw_float_witness_spec=None,raw_a0_authority=None):
        self.raw_a0_authority=self._raw_a0_selection=raw_a0_authority
        if raw_a0_authority is not None:resource_safety.require_released_hold(raw_a0_authority)
        need(type(source_ref) is str and re.fullmatch('[0-9a-f]{40}',source_ref),'Full committed source reference required')
        need(resident_window is None or type(resident_window)is ResidentWindow,'Typed resident window required')
        need(type(original_facing_groups)is bool and (not original_facing_groups or
             cooperative_memory is True and resident_window is not None and action_readback is True and action=='lance_walk'),
             'Original-facing groups require cooperative lance_walk resident readback')
        self.original_facing_groups=self._original_selection=original_facing_groups
        self.raw_float_witness_spec=(Path(raw_float_witness_spec).resolve() if raw_float_witness_spec is not None else None)
        self._raw_spec_selection=self.raw_float_witness_spec;self._raw_spec_pin=None
        need(self.raw_float_witness_spec is None or (action=='lance_walk' and max_phases==1
             and cooperative_memory is True and action_readback is True and original_facing_groups is True
             and resident_window is not None and metadata_oracle is not None
             and prefix_copy_manifest is None and closed_checkpoint_proof is None),
             'Raw witness capability requires fresh original one-phase readback')
        self.resident_window=resident_window
        self._resident_ceiling=None
        if resident_window is None:
            need(type(max_phases) is int and 1<=max_phases<=4,'Only an explicit1..4-phase pilot is permitted')
        else:need(type(max_phases)is int and action==resident_window.action and max_phases==resident_window.max_phases,
                  'Resident capability must match its exact action/window')
        need(type(action_readback) is bool and (not action_readback or action=='lance_walk'),
             'Opt-in action readback is restricted to the existing finite lance_walk gate')
        self.action_readback=action_readback
        self.metadata_oracle=Path(metadata_oracle).resolve() if metadata_oracle is not None else None
        self._metadata_proof=None
        need(type(cooperative_memory) is bool and (not cooperative_memory or max_phases==1 or resident_window is not None)
             and (resident_window is None or cooperative_memory),
             'Cooperative export requires exactly one phase')
        need(closed_checkpoint_proof is None or cooperative_memory and prefix_copy_manifest is None,
             'Closed FAST proof requires explicit cooperative mode, separate from original copy')
        self.cooperative_memory=cooperative_memory
        self.closed_checkpoint_proof=(dict(closed_checkpoint_proof) if isinstance(closed_checkpoint_proof,dict)
            else Path(closed_checkpoint_proof).resolve() if closed_checkpoint_proof is not None else None)
        self.run=Path(run_root).resolve();self.source_ref=source_ref
        self.paths={name:Path(value).resolve() for name,value in dict(bank=bank,out=out,scratch=scratch,
            cache=cache,dll=dll,build_manifest=build_manifest,python=python).items()}
        self.action,self.maximum,self.verify_source=action,max_phases,verify_source
        self.copy_manifest=Path(prefix_copy_manifest).resolve() if prefix_copy_manifest is not None else None
        self._states=None;self._bank_proof=None
        self.args=tuple(value for name in ('bank','out','scratch','cache','dll','build_manifest','python')
                        for value in ('--'+name.replace('_','-'),str(self.paths[name])))
        self.args+=('--source-ref',source_ref,'--action',action,'--max-phases',str(max_phases))
        if self.copy_manifest is not None:self.args+=('--prefix-copy-manifest',str(self.copy_manifest))
        if self.action_readback:self.args+=('--action-readback',)
        if self.cooperative_memory:self.args+=('--cooperative-memory',)
        if self.resident_window is not None:self.args+=('--resident-phase-commits',)
        if self.metadata_oracle is not None:self.args+=('--metadata-oracle',str(self.metadata_oracle))
        if self.original_facing_groups:self.args+=('--original-facing-groups',)
        if self.raw_float_witness_spec is not None:self.args+=('--raw-float-witness-spec',str(self.raw_float_witness_spec))
        if raw_a0_authority is not None:
            approval=raw_a0_authority.authority_pin
            self.args+=('--raw-a0-authority',approval['path'],'--raw-a0-sha',approval['sha256'],
                '--raw-a0-nonce',raw_a0_authority.nonce,'--raw-a0-run-root',raw_a0_authority.run_root)
        self._raw_a0_args=self.args

    def _bank(self,driver,item):
        bank=self.paths['bank']
        need(bank.is_relative_to(PILOT_BANKS) and bank!=PILOT_BANKS,'Explicit isolated fast_pilot_banks destination required')
        if self.closed_checkpoint_proof is not None:
            layout={} if not self.original_facing_groups else dict(original_facing_groups=True)
            closed=ClosedFastCheckpoint.load(self.closed_checkpoint_proof,bank=bank,action=self.action,
                source_ref=self.source_ref,verify_source=self.verify_source,
                resident_window=self._resident_ceiling if self.resident_window is not None else None,**layout)
            need(not closed.terminal,'Terminal action proof cannot authorize another worker')
            proof=deepcopy(closed.bank_proof)
            if self.resident_window is not None:proof['phase_end']=min(closed.done+self.maximum,item['phases'])
            return proof,closed.files
        if not bank.exists() or (bank.is_dir() and not any(bank.iterdir())):
            need(self.copy_manifest is None,'A copy manifest requires its existing verified destination')
            return dict(mode='fresh',phase_begin=0,phase_end=min(self.maximum,item['phases'])),[]
        need(self.copy_manifest is not None,'An existing pilot bank requires an explicit verified-copy manifest')
        manifest=driver.pinned(driver.pin(self.copy_manifest))
        need(manifest.get('schema')=='cat-fast-verified-prefix-copy/1' and manifest['destination_bank']==str(bank)
             and Path(manifest['source_bank']).resolve()==driver.PROTECTED_BANK
             and manifest['action']==self.action,'Copy capability identity differs from protected source/owned destination')
        done=manifest['phases_done'];need(type(done) is int and 0<done<item['phases'],'Finite incomplete copied checkpoint required')
        source=driver.PROTECTED_BANK/self.action;folder=(bank/self.action).resolve()
        need(folder.parent==bank and set(p.name for p in bank.iterdir())=={self.action},'Only one copied pilot action may be present')
        progress=driver.pinned(manifest['source_progress']);recipe=driver.pinned(manifest['source_recipe'])
        need(progress['producer_commit']==driver.CORE and progress['action']==self.action and progress['phases_done']==done
             and recipe['producer_commit']==driver.CORE and recipe['action']==item,'Original copied action/frame identity changed')
        need((folder/'progress.json').read_bytes()==Path(manifest['source_progress']['path']).read_bytes()
             and (folder/'recipe.json').read_bytes()==Path(manifest['source_recipe']['path']).read_bytes(),
             'Copied recipe/progress must retain exact original bytes')
        keys=tuple(manifest['prefixes']);need(len(keys)==len(set(keys))==80,'All80 copied native streams required')
        allowed={'recipe.json','progress.json'}|{key+suffix for key in keys for suffix in ('.bin.partial','.idx.partial')}
        need({p.name for p in folder.iterdir()}==allowed,'Copied pilot file domain is incomplete or contains unrelated files')
        driver.prefix_state(folder,keys,done*8,expected=manifest['prefixes'],strict=True)
        driver.prefix_state(source,keys,done*8,expected=manifest['prefixes'])
        files=[self.copy_manifest,folder/'recipe.json',folder/'progress.json',source/'recipe.json',source/'progress.json']
        for key in keys:
            data,index=folder/(key+'.bin.partial'),folder/(key+'.idx.partial')
            with data.open('rb') as payload,index.open('rb') as table:
                for slot in range(done*8):
                    row=table.read(44);offset,length=struct.unpack('<qI',row[:12]);packet=payload.read(length)
                    need(len(packet)==length and hashlib.sha256(packet).digest()==row[12:]
                         and packet[:4]==(b'CSH1' if key.startswith('shadow_') else b'CLY1'),
                         'Copied native packet digest or magic changed')
            files.extend((data,index,source/(key+'.bin.partial'),source/(key+'.idx.partial')))
        return dict(mode='verified-separate-copy',manifest=driver.pin(self.copy_manifest),phase_begin=done,
                    phase_end=min(done+self.maximum,item['phases']),file_domain=sorted(allowed)),files

    def validate(self,run_root,worker,args,budget,timeout):
        need(self.raw_a0_authority is self._raw_a0_selection,'A0 capability authority cannot change')
        if self.raw_a0_authority is not None:need(self.args==self._raw_a0_args,'A0 worker argument snapshot cannot change')
        hold=resource_safety.require_released_hold(self.raw_a0_authority)
        if self.raw_a0_authority is not None:
            need(self.raw_a0_authority.role=='controller' and self.action=='lance_walk' and self.maximum==1
                 and self.raw_float_witness_spec==Path(self.raw_a0_authority.spec_pin['path']),
                 'Exact one-A0 controller capability/spec required')
        need(self.raw_float_witness_spec==self._raw_spec_selection,'Raw witness selection changed')
        raw_flag='--raw-float-witness-spec'
        need((self.raw_float_witness_spec is None and raw_flag not in self.args) or
             (self.raw_float_witness_spec is not None and self.raw_float_witness_spec.is_relative_to(WORK)
              and self.args.count(raw_flag)==1 and self.args[self.args.index(raw_flag)+1]==str(self.raw_float_witness_spec)),
             'Raw witness spec differs from canonical capability arguments')
        if self.raw_float_witness_spec is not None:
            from raw_float_mode import authorize_spec
            safety=resource_safety
            if self.raw_a0_authority is not None:
                from raw_a0_authority import BoundA0Safety
                safety=BoundA0Safety(resource_safety,self.raw_a0_authority)
            _,_,_,raw_pin=authorize_spec(self.raw_float_witness_spec,safety,self.source_ref)
            need(self._raw_spec_pin is None or self._raw_spec_pin==raw_pin,'Raw witness spec changed during admission')
            self._raw_spec_pin=raw_pin
        declared=hold.get('originalFacingGroups',False)
        need(type(self.original_facing_groups)is bool and self.original_facing_groups is self._original_selection
             and type(declared)is bool and declared is self.original_facing_groups,
             'Original-facing CLI/HOLD selection differs or changed')
        if self.cooperative_memory:
            need(type(budget)is int and budget==ADAPTIVE_EXPORT_JOB_BYTES,
                 'Exact adaptive-export6GiB Job budget required')
            authority=resource_safety.load_work_envelope(hold)
            need(authority.profile.schema=='cat-adaptive-export-phase-work-envelope/1',
                 'Exact adaptive export role required')
            authority.validate_pilot(WORKER.relative_to(ROOT).as_posix(),hashlib.sha256(WORKER.read_bytes()).hexdigest(),
                budget=budget,resident=(4 if self.original_facing_groups else 3)*2**30,
                timeout=timeout,blender_threads=2,bank_capability=self,cycles_allocation_log=True)
            if self.resident_window is not None:
                ceiling=self.resident_window.authorize(hold)
                need(self._resident_ceiling is None or self._resident_ceiling==ceiling,
                     'Resident action/window ceiling changed during admission')
                self._resident_ceiling=ceiling
        need(Path(run_root).resolve()==self.run and Path(worker).resolve()==WORKER and tuple(args)==self.args,
             'Finite capability authorizes only its exact action_export worker and canonical arguments')
        need(self.args.count('--original-facing-groups')==(1 if self.original_facing_groups else 0),
             'Original-facing selection differs from canonical worker arguments')
        metadata_flag='--metadata-oracle'
        need((self.metadata_oracle is None and metadata_flag not in self.args) or
             (isinstance(self.metadata_oracle,Path) and self.metadata_oracle.resolve()==self.metadata_oracle
              and self.args.count(metadata_flag)==1
              and self.args[self.args.index(metadata_flag)+1]==str(self.metadata_oracle)),
             'Qualified metadata path differs from its canonical worker argument')
        need((self.resident_window is None and '--resident-phase-commits'not in self.args) or
             (type(self.resident_window)is ResidentWindow and self.resident_window.action==self.action
              and self.resident_window.max_phases==self.maximum and self.args.count('--resident-phase-commits')==1
              and self.args[self.args.index('--max-phases')+1]==str(self.resident_window.max_phases)),
             'Resident window differs from canonical worker arguments')
        maximum=ADAPTIVE_EXPORT_JOB_BYTES if self.cooperative_memory else MAX_JOB_BYTES
        need(type(budget) is int and 0<budget<=maximum and type(timeout) in (int,float)
             and math.isfinite(timeout) and 0<timeout<=600,'Finite bank pilot exceeds its role Job/time bound')
        need(all(path.resolve()==path for path in self.paths.values()),'Finite-pilot input/output paths changed resolution')
        def verify_source(path,source_ref):
            # Existing injected verifiers can replace the attribute between calls.
            return self.verify_source(path,source_ref)
        if self.raw_a0_authority is not None and self.verify_source is committed:
            # Raw's resident window already imports this stdlib-only module.
            # One immutable Git read; live reads stay at every old call below.
            import action_export as source_driver
            source_paths = [HERE/'action_pilot.py',WORKER,HERE/'supervise.py',HERE/'resource_safety.py',
                HERE/'shadow_service.py',HERE/'material_probe.py',HERE/'hybrid_batch_probe.py']
            if self.action_readback:
                source_paths.extend(HERE/name for name in ('action_export_readback.py','action_readback.py',
                    'pool_readback.py','cycles_readback.py','image_residency.py','view_probe.py','phase_export.py'))
            if self.cooperative_memory:
                source_paths.extend(HERE/name for name in ('work_envelope.py','adaptive_memory.py','pressure_gate.py'))
            if self.original_facing_groups:
                source_paths.extend(HERE/name for name in ('original_facing_group.py','hybrid_batch.py'))
            source_paths.extend(HERE/name for name in ('raw_a0_authority.py','raw_a0_executable_lease.py'))
            if self.metadata_oracle is not None:
                source_paths.extend(HERE/name for name in ('metadata_option.py','native_image_metadata.py',
                    'image_headers.py','view_probe.py','image_residency.py'))
            source_paths.extend((source_driver.FROZEN/'inputs.json',source_driver.FROZEN/'export_action.py'))
            verify_source = CommittedBlobBatch(ROOT,source_paths,self.source_ref).verify_source
        sources=[verify_source(path,self.source_ref) for path in
                 (HERE/'action_pilot.py',WORKER,HERE/'supervise.py',HERE/'resource_safety.py',HERE/'shadow_service.py',
                  HERE/'material_probe.py',HERE/'hybrid_batch_probe.py')]
        if self.action_readback:
            sources.extend(verify_source(HERE/name,self.source_ref) for name in (
                'action_export_readback.py','action_readback.py','pool_readback.py','cycles_readback.py',
                'image_residency.py','view_probe.py','phase_export.py'))
        if self.cooperative_memory:
            sources.extend(verify_source(HERE/name,self.source_ref) for name in
                ('work_envelope.py','adaptive_memory.py','pressure_gate.py'))
        if self.original_facing_groups:
            sources.extend(verify_source(HERE/name,self.source_ref) for name in
                ('original_facing_group.py','hybrid_batch.py'))
        if self.raw_a0_authority is not None:
            sources.extend(verify_source(HERE/name,self.source_ref) for name in
                ('raw_a0_authority.py','raw_a0_executable_lease.py'))
        metadata_proof=None
        if self.metadata_oracle is not None:
            from metadata_option import MetadataOption
            option=MetadataOption(self.metadata_oracle,work_root=ROOT/'_work')
            metadata_proof=option.report()
            if self._metadata_proof is None:self._metadata_proof=deepcopy(metadata_proof)
            else:need(metadata_proof==self._metadata_proof,'Admitted qualified metadata oracle bytes changed before START')
            sources.extend(verify_source(HERE/name,self.source_ref) for name in
                ('metadata_option.py','native_image_metadata.py','image_headers.py','view_probe.py','image_residency.py'))
        import action_export as driver  #stdlib-only; no actor, NumPy or Blender import.
        catalog_path=driver.FROZEN/'inputs.json';sources.append(verify_source(catalog_path,self.source_ref))
        need(self.action in driver.COUNTS,'Exact frozen action name required')
        item=driver.catalog_action(driver.read(catalog_path),self.action)
        out,scratch,cache,dll,manifest,python=(self.paths[k] for k in ('out','scratch','cache','dll','build_manifest','python'))
        need(self.run.is_relative_to(WORK) and self.run!=WORK and out.is_relative_to(self.run) and out!=self.run
             and not out.exists(),'Fresh worker output inside its owned pilot run required')
        driver.validate_scratch(scratch,self.paths['bank'])
        need(scratch.is_relative_to(PILOT_SCRATCH) and scratch!=PILOT_SCRATCH,'Dedicated fresh pilot scratch required')
        need(cache.is_file() and cache.is_relative_to(WORK/'prepared') and 0<cache.stat().st_size<=32*1024**2,
             'Existing bounded verified-preparation cache path required')
        from shadow_service import verify_build
        build=verify_build(dll,manifest)
        export=driver.FROZEN/'export_action.py';sources.append(verify_source(export,self.source_ref))
        assignment=next(n for n in ast.parse(export.read_bytes()).body if isinstance(n,ast.Assign)
                        and any(isinstance(t,ast.Name) and t.id=='PYTHON' for t in n.targets))
        need(python.is_file() and python==Path(ast.literal_eval(assignment.value)).resolve(),
             'The frozen shadow Python executable is required')
        if self._states is None:
            proof,files=self._bank(driver,item)
            files.extend((cache,dll,manifest,python))
            self._states={str(path):state(path) for path in files};self._bank_proof=proof
        else:
            need(all(state(Path(path))==before for path,before in self._states.items()),
                 'Admitted finite-pilot inputs changed before START')
            if self._bank_proof['mode']=='fresh':
                bank=self.paths['bank'];need(not bank.exists() or (bank.is_dir() and not any(bank.iterdir())),
                                            'Fresh pilot destination changed before START')
            else:
                need(set(p.name for p in self.paths['bank'].iterdir())=={self.action}
                     and {p.name for p in (self.paths['bank']/self.action).iterdir()}==set(self._bank_proof['file_domain']),
                     'Copied pilot bank ownership/domain changed before START')
        body=dict(schema='cat-finite-bank-capability/1',source_ref=self.source_ref,sources=sources,
            worker=str(WORKER),args=list(self.args),bank=str(self.paths['bank']),action=self.action,
            max_phases=self.maximum,bank_proof=self._bank_proof,hardJobCommitLimitBytes=budget,
            source_frames=item['frames'][self._bank_proof['phase_begin']:self._bank_proof['phase_end']],
            timeoutSeconds=timeout,native_build=[value.hex() for value in build],
            quality_equivalence_verified=False,full45minute_qualified=False,installed=False)
        if metadata_proof is not None:body['qualified_metadata']=metadata_proof
        if self.resident_window is not None:
            body.update(resident_window=self.resident_window.record,resident_window_ceiling=self._resident_ceiling.record)
        if self.original_facing_groups:body['original_facing_groups']=True
        body['sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return body


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('run-root','bank','out','scratch','cache','dll','build-manifest','python'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True);parser.add_argument('--action',required=True)
    parser.add_argument('--max-phases',type=int,required=True)
    parser.add_argument('--prefix-copy-manifest',type=Path)
    parser.add_argument('--action-readback',action='store_true')
    parser.add_argument('--cooperative-memory',action='store_true')
    parser.add_argument('--closed-checkpoint-proof',type=Path)
    parser.add_argument('--metadata-oracle',type=Path)
    parser.add_argument('--resident-phase-commits',action='store_true')
    parser.add_argument('--original-facing-groups',action='store_true')
    parser.add_argument('--job-gib',type=float);parser.add_argument('--timeout',type=float)
    args=parser.parse_args(argv)
    resource_safety.require_released_hold()
    from supervise import PilotSupervisor
    options={name:getattr(args,name) for name in ('bank','out','scratch','cache','dll','build_manifest','python',
                'source_ref','action','max_phases','prefix_copy_manifest','action_readback',
                'cooperative_memory','closed_checkpoint_proof','metadata_oracle')}
    if args.resident_phase_commits:options['resident_window']=ResidentWindow(args.action,args.max_phases)
    if args.original_facing_groups:options['original_facing_groups']=True
    capability=FiniteBankCapability(args.run_root,**options)
    timeout=args.timeout if args.timeout is not None else 300. if args.cooperative_memory else 600.
    modes={} if not args.cooperative_memory else dict(adaptive_memory=True,resident_gib=4 if args.original_facing_groups else 3,
        blender_threads=2,cycles_allocation_log=True)
    job_gib=args.job_gib if args.job_gib is not None else (6. if args.cooperative_memory else 5.25)
    result=PilotSupervisor(args.run_root,WORKER,capability.args,job_gib=job_gib,timeout=timeout,
                           bank_capability=capability,**modes).run_pilot()
    print(json.dumps(dict(state=result['state'],reason=result['reason'],bankWriter=result['bankWriter'])))
    return 0 if result['state']=='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED' else 1


if __name__=='__main__':
    # Canonical import keeps the exact capability class identity when this file
    # is invoked as a script rather than imported by the shared supervisor.
    from action_pilot import main as canonical_main
    raise SystemExit(canonical_main())
