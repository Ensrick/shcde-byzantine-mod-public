"""Typed actual lance_walk phase0/explicit phase1 QA; no phase96 relabel or render path.

This adapter is inert at import. Only a previously parent-closed fresh bank can
be opened. Packet decoding is one CLY at a time, after closure/provenance passes.
The existing QualityRun owns comparator execution and fixed tool/runtime pins.
"""
from dataclasses import dataclass
import hashlib
import inspect
import json
from pathlib import Path
import re
import struct
import sys

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p/'runtime/cataphract-fast-export-20261102/bank_reference.py').is_file())
FAST = ROOT/'runtime/cataphract-fast-export-20261102'
WORK = ROOT/'_work/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import bank_reference as bank
import composition_quality_probe as quality
from native_packet_read import decode

ACTION, PHASE = 'lance_walk', 0
SCENARIOS = [dict(action=ACTION,phases=[PHASE],width=384,height=384,groundY=240)]
REFERENCE = ROOT/'_work/cataphract-full-variants-20261028/bank_measured_pilot_1/lance_walk'
CASE_ID = 'lance-walk-phase0-bank'
MAX_PACKET = 256*2**10


def need(value,message):
    if not value:raise ValueError(message)


def pinned(record,*,root=WORK):
    need(type(record) is dict and set(record)=={'path','bytes','sha256'}
         and type(record['bytes']) is int and 0<record['bytes']<=2**20
         and type(record['sha256']) is str and re.fullmatch('[0-9a-f]{64}',record['sha256']),
         'Exact bounded metadata pin required')
    path=Path(record['path']);quality.reject_reparse(path)
    need(path.resolve()==path and path.is_relative_to(root)
         and path.stat().st_size==record['bytes'] and quality.file_sha(path)==record['sha256'],
         'Owned metadata pin changed')
    return quality.read_json(path)


def pin(path):
    path=Path(path).resolve()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=quality.file_sha(path))


def phase0_prefixes(folder,keys,*,terminal,total_slots):
    """Authenticate first8 index rows against the selected immutable proof.

    Latest ClosedFastCheckpoint.load already authenticates every referenced
    packet. Every selected packet is authenticated again by reference.packet.
    This small bridge accepts the existing final CIX1 header without changing
    or relabeling the selected phase-zero prefix witness.
    """
    result={}
    for key in keys:
        path=folder/(key+('.bin.idx'if terminal else'.idx.partial'))
        with path.open('rb')as table:
            if terminal:need(table.read(8)==struct.pack('<4sI',b'CIX1',total_slots),'Final CIX slot count differs')
            raw=table.read(8*44);need(len(raw)==8*44,'Selected phase0 index truncated')
        end=0
        for offset in range(0,len(raw),44):
            start,length=struct.unpack('<qI',raw[offset:offset+12])
            need(start==end and 8<=length<=MAX_PACKET,'Selected phase0 index range differs')
            end+=length
        result[key]=dict(slots=8,data_bytes=end,index_sha256=hashlib.sha256(raw).hexdigest())
    return result


def phase0_exit(end,item,source_ref,policy_pin,guard):
    need(end.get('complete') is True and end.get('cleanup_errors')==[]
         and end.get('source_ref')==source_ref and end.get('action')==ACTION
         and type(end.get('phase_begin'))is int and end['phase_begin']==0
         and type(end.get('phase_end'))is int and end['phase_end']==1 and end.get('policy')==policy_pin
         and end.get('source_guard_after',{}).get(guard) is True
         and end.get('source_guard_after',{}).get('source')==item,
         'Actual phase0 exact exit identity, bounds and source guard required')


@dataclass(frozen=True)
class ActualPhaseCase:
    recipe_path: Path
    recipe_sha256: str
    bank_root: Path
    source_ref: str
    latest_pin: dict
    phase_pin: dict
    resident_window: object = None
    original_facing_groups: bool = False

    @classmethod
    def from_hold(cls,hold):
        authority=hold.get('qualityCase')
        need(hold.get('active') is False and type(authority)is dict
             and set(authority)=={'recipeId','sha256'} and authority['recipeId']==CASE_ID
             and type(authority['sha256'])is str and re.fullmatch('[0-9a-f]{64}',authority['sha256']),
             'Exact released actual phase0 case authority required')
        case=cls.read(WORK/'quality_recipes'/(CASE_ID+'-'+authority['sha256']+'.json'))
        need(case.recipe_sha256==authority['sha256'],'Approved actual phase0 recipe bytes changed')
        return case

    @classmethod
    def read(cls,path):
        path=Path(path);quality.reject_reparse(path)
        need(path.resolve()==path,'Canonical actual phase0 recipe path required')
        need(path.is_relative_to(WORK) and path.stat().st_size<=32768,'Owned phase0 recipe required')
        raw=quality.quality_case_recipe.bounded_bytes(path);value=quality.parse_json(raw)
        fields={'schema','recipeId','action','phase','sourceRef','candidateBank','latestClosedProof','phase0ClosedProof'}
        need(type(value) is dict and set(value) in (fields,fields|{'residentWindow'},fields|{'originalFacingGroups'},
             fields|{'residentWindow','originalFacingGroups'}) and value['schema']=='cat-actual-phase-quality-case/1'
             and value['recipeId']==CASE_ID and value['action']==ACTION and type(value['phase']) is int
             and value['phase']==PHASE and type(value['sourceRef']) is str
             and re.fullmatch('[0-9a-f]{40}',value['sourceRef']),'Exact actual phase0 case required')
        window=None
        if 'residentWindow' in value:
            from action_pilot import ResidentWindow
            window=ResidentWindow.read(value['residentWindow'])
            need(window.action==ACTION and window.max_phases<=2,'Explicit resident phase0 QA ceiling at most2 required')
        groups=value.get('originalFacingGroups',False)
        need(type(groups) is bool and (not groups or window is not None),
             'Original facing groups require an exact bool and resident phase0 QA window')
        return cls(path,hashlib.sha256(raw).hexdigest(),Path(value['candidateBank']).resolve(),
                   value['sourceRef'],dict(value['latestClosedProof']),dict(value['phase0ClosedProof']),window,groups)

    @property
    def identity(self):
        result=dict(recipeId=CASE_ID,sha256=self.recipe_sha256,file=str(self.recipe_path),
                    action=ACTION,phase=PHASE,sourceRef=self.source_ref)
        if self.resident_window is not None:result['residentWindow']=self.resident_window.record
        if self.original_facing_groups:result['originalFacingGroups']=True
        return result

    @property
    def coverage(self):
        return dict(fresh_color_packets=592,fresh_shadow_packets=48,reused_companions=0,
                    reference_packets=640,total_packet_pairs=640,total_compositions=13248,
                    actual_phase=PHASE,all_faces=list(range(8)))

    def bookend(self):
        raw=quality.quality_case_recipe.bounded_bytes(self.recipe_path)
        need(hashlib.sha256(raw).hexdigest()==self.recipe_sha256,'Actual phase0 recipe changed')
        value=quality.parse_json(raw)
        need(value['latestClosedProof']==self.latest_pin and value['phase0ClosedProof']==self.phase_pin
             and value['candidateBank']==str(self.bank_root) and value['sourceRef']==self.source_ref,
             'Validated actual-phase case values changed')
        need(value.get('residentWindow')==(None if self.resident_window is None else self.resident_window.record),
             'Validated resident QA ceiling changed')
        groups=value.get('originalFacingGroups',False)
        need(type(groups) is bool and type(self.original_facing_groups) is bool
             and groups is self.original_facing_groups and (not groups or self.resident_window is not None),
             'Validated original-facing-group QA mode changed')

    def renew(self,hold):
        need(hold.get('active') is False and hold.get('qualityCase')==
             dict(recipeId=CASE_ID,sha256=self.recipe_sha256),'Actual phase0 authority changed')
        self.bookend()

    def closed_inputs(self,checkpoint,*,api=None):
        from action_pilot import ClosedFastCheckpoint,committed
        import action_export as driver
        api=ClosedFastCheckpoint if api is None else api
        self.bookend();checkpoint()
        options={} if self.resident_window is None else dict(resident_window=self.resident_window)
        if self.original_facing_groups:options['original_facing_groups']=True
        latest=api.load(self.latest_pin,bank=self.bank_root,action=ACTION,source_ref=self.source_ref,**options)
        need(type(latest.done) is int and latest.done>=1,'At least one actual closed fresh phase required')
        body=pinned(self.phase_pin)
        resident=self.resident_window is not None
        fields={'schema','mode','bank','action','source_ref','worker_sha256','supervision',
             'progress_snapshot','policy','completion','recipe','prefixes'}
        need(set(body)==fields|({'resident_window'} if resident else set())
             and body.get('schema')==ClosedFastCheckpoint.SCHEMA
             and body.get('mode')==('resident-closed-window' if resident else 'closed-window')
             and body.get('bank')==str(self.bank_root) and body.get('action')==ACTION
             and body.get('source_ref')==self.source_ref and body.get('worker_sha256')==driver.sha(driver.HERE/'action_export.py'),
             'Actual phase0 closed-window identity differs')
        progress=pinned(body['progress_snapshot']);policy=pinned(body['policy']);end=pinned(body['completion'])
        snapshot=Path(body['progress_snapshot']['path'])
        need(not snapshot.is_relative_to(self.bank_root) and snapshot!=Path(self.phase_pin['path'])
             and snapshot.stat().st_nlink==1,'Private selected immutable phase0 snapshot required')
        need(progress.get('schema')=='cat-fast-action-progress/1' and type(progress.get('phases_done'))is int and progress['phases_done']==1
             and progress.get('action')==ACTION and progress.get('source_frame')==0
             and progress.get('producer_commit')==self.source_ref and progress.get('fast_policy')==body['policy']
             and progress.get('fast_completion')==body['completion'] and progress.get('prefixes')==body['prefixes'],
             'Selected proof must describe actual phase0 only')
        report=pinned(body['supervision'])
        retired_options={}
        if resident:
            from action_pilot import ResidentWindow
            recorded=ResidentWindow.read(body['resident_window'])
            need(recorded.action==ACTION and recorded.max_phases<=self.resident_window.max_phases,
                 'Selected resident proof exceeds approved QA ceiling')
            retired_options['resident_window']=recorded
        if self.original_facing_groups:retired_options['original_facing_groups']=True
        attempt=ClosedFastCheckpoint._retired(report,self.source_ref,self.bank_root,ACTION,committed,**retired_options)
        need(attempt.is_relative_to(Path(body['supervision']['path']).parent)
             and attempt!=Path(body['supervision']['path']).parent
             and Path(body['policy']['path']).parent==attempt and Path(body['completion']['path']).parent==attempt,
             'Selected policy/END belongs to another attempt')
        latest_policy=pinned(latest.progress['fast_policy'])
        need(type(policy.get('original_facing_groups',False)) is bool
             and policy.get('original_facing_groups',False) is self.original_facing_groups
             and type(latest_policy.get('original_facing_groups',False)) is bool
             and latest_policy.get('original_facing_groups',False) is self.original_facing_groups,
             'Selected/latest original-facing-group policy mode differs')
        need(policy.get('source_files')==latest_policy.get('source_files')
             and policy.get('recipe')==body['recipe']==latest_policy.get('recipe')
             and policy.get('schema')=='cat-fast-action-policy/1' and policy.get('frozen_recipe')==latest_policy.get('frozen_recipe')
             and policy.get('source_ref')==self.source_ref and policy.get('representation')=='pbr2x'
             and policy.get('compression_level')==1,
             'Actual phase0 guarded policy/END differs')
        item=driver.catalog_action(driver.read(driver.FROZEN/'inputs.json'),ACTION)
        need(progress.get('phases_total')==item['phases'] and progress.get('complete') is False
             and progress.get('frozen_recipe_producer')==driver.CORE,'Exact first-phase FAST progress required')
        phase0_exit(end,item,self.source_ref,body['policy'],driver.GUARD)
        if resident:
            mode_options={} if not self.original_facing_groups else dict(original_facing_groups=True)
            extra=resident_phase0_inputs(self,latest,body,progress,policy,end,report,attempt,recorded,**mode_options)
            latest.files=[*latest.files,*(Path(row['path']) for row in extra)]
        keys=tuple(bank.parts(bank.read_json(bank.FROZEN/'inputs.json'),bank.read_json(bank.EXCEPTIONS)))
        need(set(body['prefixes'])==set(keys) and all(v.get('slots')==8 for v in body['prefixes'].values()),
             'Selected phase0 must bind all80 eight-slot prefixes')
        need(phase0_prefixes(self.bank_root/ACTION,keys,terminal=latest.terminal,total_slots=latest.done*8)
             ==body['prefixes'],'Selected phase0 index prefix changed')
        ref=reference_inputs()
        self.bookend();checkpoint()
        return latest,keys,ref



PHASE1_CASE_ID = 'lance-walk-phase1-resident-bank'


def reference_inputs():
    """Renew the existing immutable source bank; never reinterpret its phase."""
    recipe=bank.read_json(REFERENCE/'recipe.json');original=bank.read_json(REFERENCE/'progress.json')
    need(quality.file_sha(REFERENCE/'recipe.json')==bank.RECIPE_SHA
         and quality.file_sha(REFERENCE/'progress.json')==bank.PROGRESS_SHA
         and recipe.get('producer_commit')==bank.CORE and original.get('phases_done')==103
         and original.get('action')==ACTION,'Protected R112A/CORE103-phase reference metadata changed')
    ref=bank.load_reference();ref.frozen_sources(recipe)
    return ref


@dataclass(frozen=True)
class ActualPhaseOneCase(ActualPhaseCase):
    """Exactly source frame1 from a natural resident2 window in one process.

    The complete existing ClosedFastCheckpoint loader owns source, parent exit,
    all index/payload hashes and both provisional proofs before any packet is
    opened here. A first-prefix, resume, yielded window or phase96 is not this
    case. The inherited pin attribute names are generic; its JSON field is
    explicitly phase1ClosedProof. No source/quality/native authority is granted.
    """
    phase = 1

    @classmethod
    def from_hold(cls,hold):
        authority=hold.get('qualityCase')
        need(hold.get('active') is False and type(authority)is dict
             and set(authority)=={'recipeId','sha256'} and authority['recipeId']==PHASE1_CASE_ID
             and type(authority['sha256'])is str and re.fullmatch('[0-9a-f]{64}',authority['sha256']),
             'Exact released actual phase1 case authority required')
        case=cls.read(WORK/'quality_recipes'/(PHASE1_CASE_ID+'-'+authority['sha256']+'.json'))
        need(case.recipe_sha256==authority['sha256'],'Approved actual phase1 recipe bytes changed')
        return case

    @classmethod
    def read(cls,path):
        from action_pilot import ResidentWindow
        path=Path(path);quality.reject_reparse(path)
        need(path.resolve()==path and path.is_relative_to(WORK) and path.stat().st_size<=32768,
             'Owned canonical actual phase1 recipe required')
        raw=quality.quality_case_recipe.bounded_bytes(path);value=quality.parse_json(raw)
        need(type(value)is dict and set(value)=={'schema','recipeId','action','phase','sourceRef',
             'candidateBank','latestClosedProof','phase1ClosedProof','residentWindow','originalFacingGroups'}
             and value['schema']=='cat-actual-phase1-resident-quality-case/1'
             and value['recipeId']==PHASE1_CASE_ID and value['action']==ACTION
             and type(value['phase'])is int and value['phase']==1
             and type(value['sourceRef'])is str and re.fullmatch('[0-9a-f]{40}',value['sourceRef']),
             'Exact actual phase1 case required; phase0/96 cannot be relabeled')
        window=ResidentWindow.read(value['residentWindow'])
        need(window.action==ACTION and window.max_phases==2 and value['originalFacingGroups'] is True
             and value['latestClosedProof']==value['phase1ClosedProof'],
             'Phase1 requires one exact complete original-facing resident2 proof')
        return cls(path,hashlib.sha256(raw).hexdigest(),Path(value['candidateBank']).resolve(),
            value['sourceRef'],dict(value['latestClosedProof']),dict(value['phase1ClosedProof']),window,True)

    @property
    def identity(self):
        return dict(recipeId=PHASE1_CASE_ID,sha256=self.recipe_sha256,file=str(self.recipe_path),
            action=ACTION,phase=1,sourceRef=self.source_ref,residentWindow=self.resident_window.record,
            originalFacingGroups=True)

    @property
    def coverage(self):
        return dict(fresh_color_packets=592,fresh_shadow_packets=48,reused_companions=0,
            reference_packets=640,total_packet_pairs=640,total_compositions=13248,
            actual_phase=1,source_frame=1,all_faces=list(range(8)))

    def bookend(self):
        renewed=type(self).read(self.recipe_path)
        need(renewed==self,'Validated actual phase1 case values changed')

    def renew(self,hold):
        need(hold.get('active') is False and hold.get('qualityCase')==
             dict(recipeId=PHASE1_CASE_ID,sha256=self.recipe_sha256),'Actual phase1 authority changed')
        self.bookend()

    def closed_inputs(self,checkpoint,*,api=None):
        from action_pilot import ClosedFastCheckpoint
        import action_export as driver
        self.bookend();checkpoint()
        api=ClosedFastCheckpoint if api is None else api
        latest=api.load(self.latest_pin,bank=self.bank_root,action=ACTION,source_ref=self.source_ref,
            resident_window=self.resident_window,original_facing_groups=True)
        need(self.latest_pin==self.phase_pin and type(latest.done)is int and latest.done==2
             and latest.terminal is False,'Phase1 requires its natural closed two-phase bank')
        body=pinned(self.phase_pin)
        progress=pinned(body['progress_snapshot']);policy=pinned(body['policy']);end=pinned(body['completion'])
        need(body.get('mode')=='resident-closed-window' and body.get('bank')==str(self.bank_root)
             and body.get('action')==ACTION and body.get('source_ref')==self.source_ref
             and body.get('resident_window')==self.resident_window.record
             and progress==latest.progress,'Phase1 selected proof differs from latest closed resident2')
        item=driver.catalog_action(driver.read(driver.FROZEN/'inputs.json'),ACTION)
        phase1_context(progress,policy,end,item,body['policy'],self.source_ref,self.resident_window,driver.GUARD)
        attempt=Path(body['completion']['path']).parent
        rows=end['provisional_phases'];selected=rows[1]
        need(selected.get('path')==str(attempt/'PHASE_000001.json'),
             'Phase1 provisional belongs to another phase/attempt')
        provisional=pinned(selected)
        need(provisional.get('schema')=='cat-fast-resident-phase-provisional/1'
             and provisional.get('phase_complete') is True
             and type(provisional.get('phase_end'))is int and provisional['phase_end']==2
             and type(provisional.get('source_frame'))is int and provisional['source_frame']==item['frames'][1]==1
             and provisional.get('policy')==body['policy'] and provisional.get('prefixes')==body['prefixes']==progress['prefixes']
             and provisional.get('caller_resources_closed') is False
             and provisional.get('parent_completion_proof_required') is True,
             'Phase1 provisional frame/context/prefix differs')
        keys=tuple(bank.parts(bank.read_json(bank.FROZEN/'inputs.json'),bank.read_json(bank.EXCEPTIONS)))
        need(set(body['prefixes'])==set(keys) and all(type(row.get('slots'))is int and row['slots']==16
             for row in body['prefixes'].values()),'Phase1 requires all80 exact16-slot prefixes')
        # Existing loader has authenticated every payload, both provisional cuts
        # and actual natural process closure. Retain all its bookend inputs.
        latest.files=[*latest.files,Path(selected['path'])]
        ref=reference_inputs();self.bookend();checkpoint()
        return latest,keys,ref


def phase1_context(progress,policy,end,item,policy_pin,source_ref,window,guard):
    """Pure selected-phase boundary after the existing full checkpoint loader."""
    need(window.action==ACTION and window.max_phases==2 and item.get('action')==ACTION
         and item['frames'][1]==1 and type(item['frames'][1])is int,
         'Exact lance_walk frame1 resident2 recipe required')
    need(progress.get('action')==ACTION and progress.get('producer_commit')==source_ref
         and type(progress.get('phases_done'))is int and progress['phases_done']==2
         and type(progress.get('source_frame'))is int and progress['source_frame']==1
         and progress.get('fast_policy')==policy_pin and progress.get('complete') is False,
         'Phase1 progress must bind real frame1, not phase0/96')
    need(end.get('complete') is True and end.get('cleanup_errors')==[]
         and end.get('source_ref')==source_ref and end.get('action')==ACTION
         and type(end.get('phase_begin'))is int and end['phase_begin']==0
         and type(end.get('phase_end'))is int and end['phase_end']==2
         and end.get('policy')==policy_pin and end.get('requested_window_complete') is True
         and end.get('yielded_for_memory',False) is False
         and end.get('resident_window')==policy.get('resident_window')==window.record
         and type(policy.get('original_facing_groups'))is bool and policy['original_facing_groups'] is True
         and type(end.get('provisional_phases'))is list and len(end['provisional_phases'])==2,
         'Phase1 requires natural same-process window0to2, not resume/yield/relabel')
    need(end.get('source_guard_after',{}).get('source')==item
         and end.get('source_guard_after',{}).get(guard) is True,
         'Phase1 exact final source/frame context guard required')

def zero_prefix_predecessor(case,record,policy,resume,ceiling,*,original_facing_groups=False):
    """Authenticate one historical empty closed prefix; never read its tails."""
    from action_pilot import ClosedFastCheckpoint,ResidentWindow,committed
    import action_export as driver
    need(type(original_facing_groups) is bool
         and original_facing_groups is getattr(case,'original_facing_groups',False),
         'Zero predecessor original-facing-group selection differs')
    body=pinned(record)
    need(set(body)=={'schema','mode','bank','action','source_ref','worker_sha256','supervision',
         'progress_snapshot','policy','completion','recipe','prefixes','resident_window'}
         and body['schema']==ClosedFastCheckpoint.SCHEMA and body['mode']=='resident-zero-credit-yield'
         and body['bank']==str(case.bank_root) and body['action']==ACTION and body['source_ref']==case.source_ref
         and body['worker_sha256']==driver.sha(driver.HERE/'action_export.py') and body['recipe']==policy['recipe'],
         'Exact same-source resident zero predecessor required')
    window=ResidentWindow.read(body['resident_window'])
    need(window.action==ACTION and window.max_phases<=ceiling.max_phases,'Zero predecessor exceeds resident ceiling')
    progress=pinned(body['progress_snapshot']);before=pinned(body['policy']);end=pinned(body['completion'])
    report=pinned(body['supervision']);snapshot=Path(body['progress_snapshot']['path'])
    need(snapshot!=Path(record['path']) and not snapshot.is_relative_to(case.bank_root)
         and snapshot.stat().st_nlink==1,'Private immutable zero snapshot required')
    mode_options={} if not original_facing_groups else dict(original_facing_groups=True)
    attempt=ClosedFastCheckpoint._retired(report,case.source_ref,case.bank_root,ACTION,committed,
        yielded=True,resident_window=window,**mode_options)
    need(attempt.is_relative_to(Path(body['supervision']['path']).parent)
         and attempt!=Path(body['supervision']['path']).parent
         and Path(body['policy']['path']).parent==Path(body['completion']['path']).parent==attempt,
         'Zero predecessor metadata belongs to another attempt')
    keys=tuple(bank.parts(bank.read_json(bank.FROZEN/'inputs.json'),bank.read_json(bank.EXCEPTIONS)))
    empty={key:dict(slots=0,data_bytes=0,index_sha256=hashlib.sha256(b'').hexdigest()) for key in keys}
    need(body['prefixes']==empty and all(type(row.get('slots')) is int and type(row.get('data_bytes')) is int
         for row in body['prefixes'].values()) and type(progress.get('phases_done')) is int
         and progress==dict(phases_done=0,prefixes=empty,
         fast_policy=body['policy'],fast_completion=body['completion']) and resume.get('prefixes')==empty,
         'Zero predecessor must contain exactly eighty empty prefixes')
    need(before.get('schema')==policy.get('schema')=='cat-fast-action-policy/1'
         and type(before.get('original_facing_groups',False)) is bool
         and before.get('original_facing_groups',False) is original_facing_groups
         and type(policy.get('original_facing_groups',False)) is bool
         and policy.get('original_facing_groups',False) is original_facing_groups
         and before.get('source_ref')==case.source_ref and before.get('source_files')==policy.get('source_files')
         and before.get('recipe')==policy['recipe'] and before.get('frozen_recipe')==policy.get('frozen_recipe')
         and before.get('keys')==policy.get('keys') and type(before.get('keys')) is list
         and len(before['keys'])==len(set(before['keys']))==80 and set(before['keys'])==set(keys)
         and before.get('representation')==policy.get('representation')=='pbr2x'
         and before.get('compression_level')==policy.get('compression_level')==1
         and before.get('resident_window')==end.get('resident_window')==window.record
         and before.get('source_guard_before',{}).get(driver.GUARD) is True
         and before.get('source_guard_before',{}).get('source')==policy.get('source_guard_before',{}).get('source'),
         'Zero predecessor guarded source policy differs')
    witness=end.get('final_source_witness',{})
    need(end.get('complete') is False and end.get('yielded_for_memory') is True and end.get('cleanup_errors')==[]
         and type(end.get('phase_begin')) is int and end['phase_begin']==0
         and type(end.get('phase_end')) is int and end['phase_end']==0 and end.get('provisional_phases')==[]
         and end.get('source_ref')==case.source_ref and end.get('action')==ACTION
         and witness.get('schema')=='cat-fast-action-source-witness/1' and witness.get('complete') is True
         and witness.get('construction_verified') is True
         and witness.get('source_files')==before.get('source_files')
         and witness.get('source_ref')==case.source_ref and witness.get('stage')=='final-close',
         'Zero predecessor requires clean zero-credit END and final source bookend')
    ClosedFastCheckpoint._sources(witness.get('source_files'),case.source_ref,committed)
    if before.get('qualified_metadata_reference',{}).get('enabled') is True:
        need(end.get('qualified_metadata_images',{}).get('preserved') is True,
             'Zero predecessor protected image bookend failed')
    cap=report.get('bankCapabilityBeforeStart',{});content={k:v for k,v in cap.items() if k!='sha256'}
    need(type(cap.get('original_facing_groups',False)) is bool
         and cap.get('original_facing_groups',False) is original_facing_groups
         and cap.get('source_ref')==case.source_ref and cap.get('bank')==str(case.bank_root) and cap.get('action')==ACTION
         and cap.get('resident_window')==window.record and cap.get('max_phases')==window.max_phases
         and cap.get('bank_proof')==dict(mode='fresh',phase_begin=0,phase_end=window.max_phases)
         and cap.get('sha256')==hashlib.sha256(json.dumps(content,sort_keys=True,separators=(',',':')).encode()).hexdigest()
         and report.get('startToken',{}).get('bankCapabilitySha256')==cap['sha256'],
         'Exactly one zero predecessor must originate from a fresh bank')
    initial=pinned(before['resume'])
    need(initial==dict(progress=None,recipe=policy['recipe'],prefixes=empty),'Zero predecessor initial prefix differs')
    ack_pin=pin(Path(body['supervision']['path']).parent/'MEMORY_QUIESCED.json');ack=pinned(ack_pin)
    adaptive=report.get('adaptiveMemory',{})
    need(ack==adaptive.get('acknowledgment') and ack_pin['sha256']==adaptive.get('acknowledgmentSha256')
         and ack.get('session')==adaptive.get('session') and ack.get('pid')==report['pid']
         and ack.get('checkpoint') is None and ack.get('cleanup_report')==
         dict(complete=True,remaining_owned_resources=0,errors=[]),'Zero predecessor cleanup acknowledgment differs')
    return [record,body['progress_snapshot'],body['policy'],body['completion'],body['supervision'],before['resume'],ack_pin]


def resident_phase0_inputs(case,latest,body,progress,policy,end,report,attempt,window,*,original_facing_groups=False):
    """Historical first-prefix closure, followed by at most one closed resume.

    The shared loader has already authenticated the latest live bank. Its
    historical first proof is separately immutable and still binds slots0..7;
    it must not be checked against the newer mutable progress file.
    """
    need(type(original_facing_groups) is bool
         and original_facing_groups is getattr(case,'original_facing_groups',False)
         and type(policy.get('original_facing_groups',False)) is bool
         and policy.get('original_facing_groups',False) is original_facing_groups,
         'Selected resident original-facing-group policy differs')
    need(policy.get('resident_window')==end.get('resident_window')==window.record,
         'Selected resident phase0 window differs')
    cap=report.get('bankCapabilityBeforeStart',{});content={k:v for k,v in cap.items() if k!='sha256'}
    need(type(cap.get('original_facing_groups',False)) is bool
         and cap.get('original_facing_groups',False) is original_facing_groups
         and cap.get('resident_window')==window.record and cap.get('max_phases')==window.max_phases
         and cap.get('action')==ACTION and cap.get('bank')==str(case.bank_root) and cap.get('source_ref')==case.source_ref
         and cap.get('bank_proof',{}).get('mode') in ('fresh','parent-closed-fast-checkpoint')
         and cap['bank_proof'].get('phase_begin')==0 and cap['bank_proof'].get('phase_end')==window.max_phases
         and cap.get('sha256')==hashlib.sha256(json.dumps(content,sort_keys=True,separators=(',',':')).encode()).hexdigest()
         and report.get('startToken',{}).get('bankCapabilitySha256')==cap['sha256'],
         'Selected resident fresh-prefix preSTART binding differs')
    need(end.get('requested_window_complete') is (window.max_phases==1),'Selected requested-window completion differs')
    resume=pinned(policy['resume']);need(resume.get('progress') is None and resume.get('recipe')==policy['recipe'],
         'Fresh phase0 cannot originate from an existing copied prefix')
    provisional=end.get('provisional_phases');need(type(provisional) is list and len(provisional)==1,
         'One selected resident provisional phase required')
    row=provisional[0];need(row.get('path')==str(attempt/'PHASE_000000.json'),'Selected provisional belongs to another attempt')
    phase=pinned(row)
    need(phase.get('schema')=='cat-fast-resident-phase-provisional/1' and phase.get('phase_complete') is True
         and phase.get('phase_end')==1 and phase.get('source_frame')==0 and phase.get('policy')==body['policy']
         and phase.get('prefixes')==body['prefixes'] and phase.get('caller_resources_closed') is False
         and phase.get('parent_completion_proof_required') is True,'Selected resident provisional differs')
    live_pin=dict(body['progress_snapshot'],path=str(case.bank_root/ACTION/'progress.json'))
    files=[policy['resume'],row]
    if cap['bank_proof']['mode']=='parent-closed-fast-checkpoint':
        mode_options={} if not original_facing_groups else dict(original_facing_groups=True)
        files.extend(zero_prefix_predecessor(case,cap['bank_proof'].get('parent_closed_proof'),policy,resume,window,**mode_options))
    cooperative=report.get('state')=='YIELDED_FOR_MEMORY'
    need(cooperative is (end.get('yielded_for_memory') is True) and (cooperative or window.max_phases==1),
         'Selected resident closed completion differs')
    if cooperative:
        ack_pin=pin(Path(body['supervision']['path']).parent/'MEMORY_QUIESCED.json');ack=pinned(ack_pin)
        adaptive=report.get('adaptiveMemory',{})
        need(ack==adaptive.get('acknowledgment') and ack_pin['sha256']==adaptive.get('acknowledgmentSha256')
             and ack.get('session')==adaptive.get('session') and ack.get('pid')==report['pid']
             and ack.get('checkpoint')==live_pin
             and ack.get('cleanup_report')==dict(complete=True,remaining_owned_resources=0,errors=[]),
             'Historical resident cleanup acknowledgment differs')
        files.append(ack_pin)
    if latest.done>1:
        latest_cap=latest.supervision.get('bankCapabilityBeforeStart',{})
        need(latest_cap.get('bank_proof',{}).get('parent_closed_proof')==case.phase_pin,
             'Latest resident attempt must resume the selected first closed proof')
        latest_policy=pinned(latest.progress['fast_policy']);latest_end=pinned(latest.progress['fast_completion'])
        resumed=pinned(latest_policy['resume']);previous=latest_end.get('parent_closed_progress_before')
        need(latest_end.get('phase_begin')==1 and resumed.get('progress')==live_pin
             and type(previous) is dict and all(previous.get(k)==body['progress_snapshot'][k] for k in ('bytes','sha256'))
             and previous.get('path')==str(Path(latest.progress['fast_completion']['path']).parent/'PREVIOUS_PROGRESS.json')
             and pinned(previous)==progress,'Latest resident resume does not retain the selected first-prefix bytes')
        files.extend([latest_policy['resume'],previous])
    else:need(case.latest_pin==case.phase_pin,'Latest phase0-only proof must be the selected first proof')
    return files


class ActualPhaseOverlay:
    def __init__(self,recipe,np,*,checkpoint_api=None):
        self.recipe,self.np,self.api=recipe,np,checkpoint_api
        # Only the explicit additive case opts in; legacy phase attributes stay ignored.
        self.phase=1 if isinstance(recipe,ActualPhaseOneCase) else PHASE
        need(type(self.phase)is int and self.phase in (0,1),'Typed actual phase0 or phase1 required')
        self.proofs={};self.files={};self.coverage=recipe.coverage

    def load(self,checkpoint=lambda:None):
        self.latest,self.keys,self.reader=self.recipe.closed_inputs(checkpoint,api=self.api)
        self.sources=(REFERENCE,self.recipe.bank_root/ACTION)
        self.closed=(False,self.latest.terminal)
        self.raw=dict(rawOriginExtentChanges=0,rawAlphaChanges=0,rawTeamChanges=0,
                      rawDepthChanges=0,maximumRawDepthMillimetres=0,color_packet_pairs=0,shadow_packet_pairs=0)
        # Metadata/index identities bookend the read-only banks. Selected payloads
        # are individually authenticated by reference.packet at every read.
        watched=[self.recipe.recipe_path]
        self.metadata_pins=[]
        for file in getattr(self.latest,'files',()):
            if Path(file).suffix=='.json':self.metadata_pins.append(pin(file))
        if isinstance(self.recipe,ActualPhaseCase):
            selected=pinned(self.recipe.phase_pin)
            self.metadata_pins.extend([self.recipe.latest_pin,self.recipe.phase_pin,
                *(selected[key]for key in ('progress_snapshot','policy','completion','supervision','recipe'))])
        for folder,closed in zip(self.sources,self.closed):
            watched.extend(folder/name for name in ('recipe.json','progress.json'))
            for key in self.keys:watched.extend(folder/(key+suffix) for suffix in
                (('.bin','.bin.idx')if closed else('.bin.partial','.idx.partial')))
        self.states={str(p):(p.stat().st_dev,p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)for p in watched}
        self.proofs=dict(recipe_sha256=self.recipe.recipe_sha256,latest_closed_proof=self.recipe.latest_pin,
                         **{('phase0_closed_proof' if self.phase==0 else 'phase1_closed_proof'):self.recipe.phase_pin},reference_recipe_sha256=bank.RECIPE_SHA,
                         reference_progress_sha256=bank.PROGRESS_SHA)
        return self

    def packet(self,arm,key,face):
        folder=self.sources[arm];closed=self.closed[arm]
        data=folder/(key+('.bin'if closed else'.bin.partial'))
        index=folder/(key+('.bin.idx'if closed else'.idx.partial'))
        value=self.reader.packet(data,index,self.phase*8+face,closed=closed)
        need(8<=len(value)<=MAX_PACKET and value[:4]==(b'CSH1'if key.startswith('shadow_')else b'CLY1'),
             f'Bounded actual phase{self.phase} packet required')
        return value

    def raw_pair(self,left,right):
        np=self.np;ha,a=decode(left);hb,b=decode(right)
        self.raw['rawOriginExtentChanges']+=int(ha!=hb)
        if ha!=hb:return
        aa=np.frombuffer(a,dtype=np.dtype([('fields','<u2',(5,)),('depth','<u2')]))
        bb=np.frombuffer(b,dtype=aa.dtype)
        for pixels in (aa,bb):
            # Exact existing NativeLayer.Read validity, including float32
            # arithmetic for its alpha/team constants and valid depth zero.
            values=pixels['fields'].view('<f2').astype(np.float32)
            alpha=values[:,3];team=values[:,4];covered=alpha>0
            need(np.isfinite(values).all() and ((values>=0)&(values<=64)).all()
                 and (alpha<=np.float32(1.001)).all() and (team<=alpha+np.float32(.002)).all()
                 and (pixels['depth'][covered]!=65535).all(),
                 'Stored native half/team/covered-depth validity failed')
        for key,column in (('rawAlphaChanges',3),('rawTeamChanges',4)):
            self.raw[key]+=int(np.count_nonzero(aa['fields'][:,column]!=bb['fields'][:,column]))
        different=aa['depth']!=bb['depth'];self.raw['rawDepthChanges']+=int(different.sum())
        if different.any():
            delta=np.abs(aa['depth'].astype(np.int32)-bb['depth'].astype(np.int32))
            self.raw['maximumRawDepthMillimetres']=max(self.raw['maximumRawDepthMillimetres'],int(delta.max()))

    def materialize(self,output,checkpoint=lambda:None):
        manifests=[];records=[[],[]];total=0
        for label in ('left','right'):(output/label).mkdir()
        for face in range(8):
            for key in self.keys:
                checkpoint();values=[self.packet(arm,key,face)for arm in(0,1)]
                if key.startswith('shadow_'):self.raw['shadow_packet_pairs']+=1
                else:self.raw_pair(*values);self.raw['color_packet_pairs']+=1
                for arm,label in enumerate(('left','right')):
                    value=values[arm];total+=len(value);need(total<=60*2**20,'Actual phase0 packet outputs exceed60MiB')
                    name=f'p{self.phase}_f{face}_{key}'+('.csh'if key.startswith('shadow_')else'.cly')
                    path=output/label/name
                    with path.open('xb')as stream:stream.write(value)
                    records[arm].append(dict(action=ACTION,phase=self.phase,face=face,part=key,file=name,
                        bytes=len(value),sha256=hashlib.sha256(value).hexdigest()))
        for label,rows in zip(('left','right'),records):
            need(len(rows)==640,'Exact80x8 actual phase0 domain required')
            path=output/label/'manifest.json';quality.publish(path,dict(schema='cat-low-memory-packets/1',
                synthetic=False,directory=str(path.parent.resolve()),
                scenarios=[dict(action=ACTION,phases=[self.phase],width=384,height=384,groundY=240)],packets=rows))
            manifests.append(path)
        self.link_receipt=dict(scope=f'Actual phase{self.phase} authenticated bank materialization; paths/bytes retained',
            copied_encoded_bytes=total,owned_packet_names=1280,shared_sources_written=False,raw=self.raw)
        return manifests

    def bookend(self,checkpoint=lambda:None):
        self.recipe.bookend()
        for record in self.metadata_pins:
            checkpoint();pinned(record,root=ROOT)
        for name,before in self.states.items():
            checkpoint();p=Path(name);s=p.stat()
            need((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==before,'Read-only actual phase bank metadata changed')

    def validate_comparison(self,report,manifests):
        validate_comparison(report,manifests,phase=self.phase)
        need(self.raw['color_packet_pairs']==592 and self.raw['shadow_packet_pairs']==48
             and all(self.raw[k]==0 for k in ('rawOriginExtentChanges','rawAlphaChanges','rawTeamChanges')),
             f'Independent streaming phase{self.phase} raw origin/alpha/team gate failed')
        return True


def validate_comparison(report,manifests,*,phase=PHASE):
    need(type(phase)is int and phase in (0,1),'Exact typed phase0/1 comparison required')
    scenarios=[dict(action=ACTION,phases=[phase],width=384,height=384,groundY=240)]
    need(report.get('schema')=='cat-low-memory-comparison/1' and report.get('synthetic') is False
         and report.get('actualProductionDecoderCompositorAndShadow') is True
         and report.get('productionSourceCommit')==quality.PRODUCTION_SOURCE
         and report.get('productionSourceHashes')==quality.PRODUCTION_HASHES
         and report.get('scenarios')==scenarios and report.get('packetPairs')==640
         and report.get('compositions')==13248,f'Actual unchanged phase{phase} production comparator required')
    for label,path in zip(('left','right'),manifests):
        need(Path(report['manifests'][label]['path']).resolve()==path.resolve()
             and report['manifests'][label]['sha256']==quality.file_sha(path),'Phase0 manifest binding changed')
    exact=('rawOriginExtentChanges','rawAlphaChanges','rawTeamChanges','extentChanges',
           'changedColourAlphaBytes','changedMaskBytes','changedShadowBytes')
    need(all(type(report.get(k))is int and report[k]==0 for k in exact)
         and type(report.get('maximumColourByteDifference'))is int
         and 0<=report['maximumColourByteDifference']<=1 and report.get('passed') is True,
         'Phase0 gates failed: exact alpha/origin/mask/extents/shadows/team and finalRGBmax1')
    return True


def make_run(case,output,checkpoint,*,np,permit,runner=None):
    runner=quality.QualityRun if runner is None else runner
    need('comparison_validator'in inspect.signature(runner).parameters,
         'Reviewed default-unchanged QualityRun validator seam is required')
    overlay=ActualPhaseOverlay(case,np)
    return runner(overlay,output,checkpoint,permit=permit,comparison_validator=overlay.validate_comparison)
