"""Separately qualified speed policy over the pinned native bank controller.

The original native qualification remains authoritative for its capture inputs.
This additive receipt proves only the selected cleanup/affinity/EXR transport;
neither a source build nor this module can manufacture native qualification.
"""
import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
H = ROOT/'runtime/cataphract-low-memory-pilot-20261029'
BASE_REF = 'e9210c0c928fecb132ffac1bead78d7116cf19d7'
RUNS = ROOT/'_work/cataphract-full-variants-20261028/speed_audit_20261029'
IMPLEMENTATION = 'frozen-all-tiles-bulk-temporary-cleanup-v1'
LEGAL_COMPARATOR_SHA256 = '2a6292bea9e58805bdca6b11b2b30d41b254b850a6d5bac5c8f47716f9d4d2bb'
STRICT_SPEED_FAILURE_SHA256 = '6a053013a10c06c8b7de6fa6afb62165669aba2de70fba18f769a41ec00835f5'
LEGAL_REFERENCE_KIND = 'legal-original-field-reference-v1'
SPEED_SOURCE_NAMES = ('continue_speed.py', 'speed_driver.py', 'speed_capture.py', 'profile_run.py', 'system_probe.py')
SCENARIOS = [dict(action='lance_walk', phases=[96,97], width=384, height=384, groundY=240)]
GIB = 2**30
OVERALL_SECONDS = 72*3600
MAX_STALLED_GUARDS = 3
RECOVERABLE_GUARDS = ('memory-reserve','game-or-renderer','action-timeout')
sys.path.insert(0, str(H))
control = importlib.import_module('continue_bank')
reference = importlib.import_module('reference')
legacy = importlib.import_module('supervise')
assert Path(control.__file__).resolve() == H/'continue_bank.py'
assert Path(reference.__file__).resolve() == H/'reference.py'
assert Path(legacy.__file__).resolve() == H/'supervise.py'
sys.path.insert(0, str(HERE))
import profile_run
from system_probe import MemoryProbe


def _need(condition, message):
    if not condition:
        raise ValueError(message)


def _finite(value, *, positive=False):
    return type(value) in (int,float) and math.isfinite(value) and (not positive or value > 0)


def selected_capture_names(policy):
    _need(policy['capturePolicy'] in ('bulk','efficient') and policy.get('shadowPolicy','original') in ('original','grouped-union'),
          'Only explicit reviewed capture/shadow modules may be selected')
    result=['speed_capture.py']
    if policy['capturePolicy']=='efficient': result+=['efficient_capture.py','redundant_writes.py']
    if policy.get('shadowPolicy','original')=='grouped-union': result+=['shadow_union.py','shadow_union_worker.py']
    return tuple(result)


def implementation_for(policy):
    selected_capture_names(policy)
    if policy['capturePolicy']=='bulk' and policy.get('shadowPolicy','original')=='original': return IMPLEMENTATION
    return 'frozen-all-tiles-'+policy['capturePolicy']+'-'+policy.get('shadowPolicy','original')+'-v1'


def speed_source_pins(source_ref, policy=None, *, root=ROOT):
    _need(bool(re.fullmatch('[0-9a-f]{40}', source_ref)), 'Full committed continuation source required')
    result = {}
    names=tuple(dict.fromkeys(SPEED_SOURCE_NAMES+(selected_capture_names(policy) if policy is not None else ())))
    for name in names:
        path = root/'runtime/cataphract-export-speed-20261029'/name
        relative = path.relative_to(root).as_posix()
        canonical = subprocess.check_output(['git','-C',str(root),'show',source_ref+':'+relative])
        _need(path.read_bytes().replace(b'\r\n',b'\n') == canonical, 'Uncommitted speed continuation: '+name)
        result[relative] = hashlib.sha256(canonical).hexdigest()
    return result


def _retained_pin(row, root):
    target = Path(row['path']).resolve()
    _need(target.is_relative_to((root/'_work').resolve()), 'Retain speed evidence outside disposable review storage')
    _need(control.pin(target) == {key:row[key] for key in ('path','bytes','sha256')}, 'Speed evidence pin changed')
    return target


def _retained(row, root):
    return control.read(_retained_pin(row,root))


def _committed_row(row, root):
    path = Path(row['path']).resolve()
    _need(path.is_relative_to(root), 'Executed source outside repository')
    ref = row['source_ref']
    _need(bool(re.fullmatch('[0-9a-f]{40}',ref)), 'Executed source ref missing')
    canonical = subprocess.check_output(['git','-C',str(root),'show',ref+':'+path.relative_to(root).as_posix()])
    # Native controls can use an earlier committed harness. Preserve that exact
    # historical source identity while current production sources are checked
    # separately by speed_source_pins/baseQ3; do not require a timer to stay old.
    representations=(canonical,canonical.replace(b'\n',b'\r\n'))
    _need(any(len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256'] for data in representations),
          'Executed source hash/size is not the declared committed blob')
    return hashlib.sha256(canonical).hexdigest()


def _manifest_gate(manifest, capture_policy, root):
    _need(manifest['schema'] == 'cat-low-memory-packets/1' and manifest['core'] == control.CORE and
          manifest['scenarios'] == SCENARIOS and manifest['capture_policy'] == capture_policy, 'Native speed manifest domain differs')
    packets = manifest['packets']
    identities = [(row['action'],row['phase'],row['face'],row['part']) for row in packets]
    _need(len(identities) == len(set(identities)) == 1280, 'Full two-phase native packet coverage required')
    for phase in (96,97):
        for face in range(8):
            _need(sum(a=='lance_walk' and p==phase and f==face for a,p,f,_ in identities) == 80,
                  'All80 parts/eight facings required')
    expected = next(item for item in reference.read(reference.FROZEN/'inputs.json')['actions'] if item['action']=='lance_walk')
    for key in ('source_guard_before','source_guard'):
        guard=manifest[key]
        _need(guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True and
              guard['source'] == expected and _finite(guard['maximum_snapshot_error_m']) and
              0 <= guard['maximum_snapshot_error_m'] < 4e-6, 'Complete native source/pose guard required')
    capture_names=[] if capture_policy=='original' else list(selected_capture_names(
        dict(capturePolicy=capture_policy,shadowPolicy='original')))
    if manifest.get('shadow_policy','original')=='grouped-union': capture_names+=['shadow_union.py','shadow_union_worker.py']
    expected_paths={root/'runtime/cataphract-export-speed-20261029'/name for name in ['profile_phase.py']+capture_names}
    expected_paths|={root/'runtime/cataphract-low-memory-pilot-20261029'/name for name in ('cache_capture.py','policy.py','reference.py')}
    executed=manifest['executed']
    _need(len(executed)==len(expected_paths) and {Path(row['path']).resolve() for row in executed}==expected_paths,
          'Native manifest source domain differs')
    for row in executed:
        expected_ref=BASE_REF if Path(row['path']).resolve().parent==root/'runtime/cataphract-low-memory-pilot-20261029' else manifest['source_ref']
        _need(row['source_ref']==expected_ref,'Native source ref differs from executed recipe')
        _committed_row(row, root)
    quality=manifest['quality']
    _need(type(quality['samples']) is int and quality['samples']==64 and quality['device']=='GPU' and
          type(quality['threads']) is int and quality['threads']==2, 'Native quality/thread settings differ')
    return set(identities)


def _strict_gate(value, root):
    comparison=value['comparison']; report=_retained(comparison,root)
    _need(comparison['passed'] is True and report['schema']=='cat-low-memory-comparison/1' and
          report['passed'] is True and report['synthetic'] is False and
          report['actualProductionDecoderCompositorAndShadow'] is True, 'Actual strict production comparison must pass')
    _need(report['productionSourceCommit']==control.PRODUCTION_SOURCE and
          report['productionSourceHashes']==control.PRODUCTION_HASHES and report['scenarios']==SCENARIOS,
          'Pinned production decoder/compositor source required')
    _need(type(report['packetPairs']) is int and report['packetPairs']==1280 and
          type(report['compositions']) is int and report['compositions']==26496, 'Strict speed comparison coverage differs')
    for key in ('rawOriginExtentChanges','rawAlphaChanges','extentChanges','changedColourAlphaBytes',
                'changedMaskBytes','changedShadowBytes','maximumMaskByteDifference'):
        _need(type(report[key]) is int and report[key]==0, 'Strict speed identity failed: '+key)
    _need(type(report['maximumColourByteDifference']) is int and 0 <= report['maximumColourByteDifference'] <= 1,
          'Strict final RGB bound exceeded')
    for role,row in zip(('left','right'),value['manifests']):
        _need(report['manifests'][role]=={key:row[key] for key in ('path','sha256')}, 'Strict manifest role differs')
    binary=control._binary_pin(comparison['binary'],control.STRICT_COMPARATOR_SHA256)
    _retained(value['comparisonInvocation'],root)
    control._invocation(value['comparisonInvocation'],comparison['binary'],
        [binary,'--left',value['manifests'][0]['path'],'--right',value['manifests'][1]['path'],'--out',comparison['path']],0)


def _timing_gate(value, manifests):
    timing=value['timing']; baseline,candidate=manifests[0]['phase_seconds'],manifests[-1]['phase_seconds']
    _need(timing['passed'] is True and timing['baselinePhaseSeconds']==baseline and
          timing['candidatePhaseSeconds']==candidate, 'Timing must bind actual native phases')
    floor=timing['minimumImprovementFraction']
    _need(_finite(floor) and .15 <= floor < 1, 'Predeclared15percent aggregate speed improvement required')
    for rows in (baseline,candidate):
        _need([row['phase'] for row in rows]==[96,97] and all(_finite(row['seconds'],positive=True) for row in rows),
              'Two finite complete phase timings required')
    _need(all(c['seconds'] < b['seconds'] for b,c in zip(baseline,candidate)) and
          sum(row['seconds'] for row in candidate) <= (1-floor)*sum(row['seconds'] for row in baseline),
          'Measured candidate speed did not improve both phases and aggregate')


def _supervision_gate(value, manifests, root):
    _need(value['memory']['passed'] is True and len(value['memory']['evidence'])==len(manifests), 'All native resource jobs required')
    for index,(pin,manifest) in enumerate(zip(value['memory']['evidence'],manifests)):
        job=_retained(pin,root); policy=value['policy']; baseline=index<len(manifests)-1
        _need(job['schema']=='cat-native-speed-supervision/1' and job['state']=='CLOSED' and
              type(job['exit_code']) is int and job['exit_code']==0 and job['reason'] is None and job['error'] is None and
              job['executedUnchanged'] is True and job['closedProfileManifest'] is True, 'Native profile did not close cleanly')
        _need(job['affinity']==(49152 if baseline else policy['affinity']) and
              job['initialMemory']['scopeProcessCount']>=100, 'Measured affinity/host scope differs')
        for name in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
            _need(type(job['minimum_'+name]) is int and job['minimum_'+name]>=4*GIB, 'Native reserve exceeded: '+name)
        _need(job['floorsBytes']==dict(physical=4*GIB,processCommit=4*GIB,systemCommit=4*GIB) and
              job['admissionBytes']==dict(physical=10*GIB,processCommit=13*GIB,systemCommit=13*GIB), 'Native resource policy differs')
        _need(Path(job['evidence']).resolve()==Path(value['manifests'][index]['path']).parent and
              Path(job['output']).resolve()==Path(manifest['directory']).resolve(), 'Measured output/evidence differs')
        command=[str(profile_run.BLENDER),'--background','--factory-startup','-t','2','--python-exit-code','1',
                 '--python',str(HERE/'profile_phase.py'),'--','--action','lance_walk','--phases','96,97',
                 '--out',job['output'],'--evidence',job['evidence'],'--source-ref',manifest['source_ref'],
                 '--exr-codec','ZIP' if baseline else policy['exrCodec'],'--capture-policy','original' if baseline else policy['capturePolicy']]
        shadow='original' if baseline else policy.get('shadowPolicy','original')
        _need(manifest.get('shadow_policy','original')==shadow, 'Measured shadow selection differs')
        # Historical original controls predate this explicit default flag. The
        # exact committed harness and invocation stay pinned in either form.
        _need(job['argv']==command+['--shadow-policy',shadow] or (shadow=='original' and job['argv']==command),
              'Native profile invocation differs')
        expected_paths={root/'runtime/cataphract-export-speed-20261029'/name for name in ('profile_run.py','profile_phase.py','system_probe.py')}
        expected_paths.add(root/'runtime/cataphract-low-memory-pilot-20261029/supervise.py')
        _need(len(job['executed'])==4 and {Path(row['path']).resolve() for row in job['executed']}==expected_paths,
              'Native supervisor source domain differs')
        for row in job['executed']:
            name=Path(row['path']).name
            expected_ref={'profile_phase.py':manifest['source_ref'],'supervise.py':BASE_REF,
                          'system_probe.py':profile_run.PROBE_REF}.get(name,row['source_ref'])
            _need(row['source_ref']==expected_ref,'Native supervisor source ref differs: '+name)
            _committed_row(dict(row,source_ref=row['source_ref']),root)


def _archive_gate(value, manifests, root):
    rows=value['proofArchives']
    _need(len(rows)==len(manifests), 'Retain all native proof archives')
    for index,(row,manifest) in enumerate(zip(rows,manifests)):
        _retained_pin(row['archive'],root)
        _need(row['manifest']==value['manifests'][index], 'Proof archive role differs')
        proof=_retained(row['verification'],root)
        expected=sorted(({key:item[key] for key in ('file','bytes','sha256')} for item in manifest['packets']),key=lambda item:item['file'])
        _need(proof['schema']=='cat-native-proof-archive/1' and proof['passed'] is True and
              proof['archive']==row['archive'] and proof['manifest']==row['manifest'] and
              type(proof['memberCount']) is int and proof['memberCount']==1280 and
              type(proof['totalBytes']) is int and proof['totalBytes']==sum(item['bytes'] for item in expected) and
              sorted(proof['entries'],key=lambda item:item['file'])==expected and
              isinstance(proof['verifiedUtc'],str) and bool(proof['verifiedUtc']), 'Native archive verification differs')


def measured_action_admission(candidate_supervision_pin, candidate_manifest_pin, *, root=ROOT):
    """Derive one action's physical admission from its closed native raw trace.

    This is an optional calibration, not a different stop reserve. Historical
    profile jobs still use10/13/13 admission and4/4/4 floors; the full receipt
    validator verifies those jobs before accepting this additional derivation.
    """
    job=_retained(candidate_supervision_pin,root)
    manifest=_retained(candidate_manifest_pin,root)
    _need(job['schema']=='cat-native-speed-supervision/1' and job['state']=='CLOSED' and
          type(job['exit_code']) is int and job['exit_code']==0 and job['reason'] is None and job['error'] is None and
          job['executedUnchanged'] is True and job['closedProfileManifest'] is True,
          'Measured admission requires a complete successful native candidate')
    _need(job['action']=='lance_walk' and job['phases']==[96,97] and
          manifest['schema']=='cat-low-memory-packets/1' and manifest['scenarios']==SCENARIOS and
          Path(job['evidence']).resolve()==Path(candidate_manifest_pin['path']).parent and
          Path(job['output']).resolve()==Path(manifest['directory']).resolve(),
          'Measured admission action/domain/evidence differs')
    _need(type(job['samples']) is int and 0<job['samples']<=20000 and
          type(job['maximum_peak_ws']) is int and job['maximum_peak_ws']>0,
          'Measured native sample count/peak missing')
    path=Path(candidate_supervision_pin['path']).resolve().parent/'samples.jsonl'
    samples=control.pin(path);_retained_pin(samples,root)
    _need(0<samples['bytes']<=64*1024*1024,'Measured admission trace must remain bounded')
    count,peak=0,0
    with path.open('r',encoding='utf-8-sig') as stream:
        for line in stream:
            _need(len(line)<=128*1024,'Measured native sample line exceeds bound')
            sample=json.loads(line);value=sample['child']['peak_ws']
            _need(type(value) is int and value>0,'Measured resident peak must be positive integer bytes')
            count+=1;peak=max(peak,value)
            _need(count<=20000,'Measured native sample count exceeds bound')
    _need(count==job['samples'] and peak==job['maximum_peak_ws'],'Raw resident peak/count differs from native summary')
    _need(control.pin(path)==samples,'Measured native samples changed during derivation')
    quantum=GIB//2
    required=((peak+4*GIB+GIB+quantum-1)//quantum)*quantum
    return dict(action='lance_walk',peakResidentBytes=peak,physicalReserveGiB=4,extraMarginGiB=1,
                roundingGiB=.5,admissionPhysicalGiB=required/GIB,samples=samples)


def _measured_admission_gate(value,root):
    selected=value['memory'].get('measuredActionAdmission')
    if selected is None: return
    _need(isinstance(selected,dict) and type(selected['peakResidentBytes']) is int and
          all(_finite(selected[key],positive=True) for key in
              ('physicalReserveGiB','extraMarginGiB','roundingGiB','admissionPhysicalGiB')),
          'Measured admission requires typed finite derivation values')
    expected=measured_action_admission(value['memory']['evidence'][-1],value['manifests'][-1],root=root)
    _need(selected==expected,'Measured action admission does not match pinned native derivation')


def physical_admission_gib(quality,action):
    """Use a previously validated calibration only for its measured action."""
    selected=quality.get('memory',{}).get('measuredActionAdmission')
    return selected['admissionPhysicalGiB'] if selected and action==selected['action']=='lance_walk' else 10


def action_admission_ready(sample,conflicts,action,quality):
    return (sample['scopeProcessCount']>=100 and not conflicts and
            sample['availablePhysical']>=physical_admission_gib(quality,action)*GIB and
            sample['processAvailableCommit']>=13*GIB and sample['systemAvailableCommit']>=13*GIB)


def _legal_arm(arm):
    """A separate reference predicate; the model's raw-RGB verdict stays intact.

    The pinned model retains original RGB/alpha and propagates only validated
    one-step depth/team into a legal reference. Its actual production composer
    checks every target pixel against that reference. No mask exception or new
    raw-RGB ULP allowance is introduced here.
    """
    for key,expected in (('packetPairs',1280),('compositions',26496)):
        _need(type(arm[key]) is int and arm[key]==expected, 'Legal-reference coverage differs: '+key)
    for key in ('rawOriginExtentChanges','rawAlphaChanges','rawTeamUlpViolations','constantTeamChanges',
                'coveredDepthViolations','illegalCrossings','extentChanges','changedColourAlphaBytes',
                'changedMaskBytes','changedShadowBytes','maximumMaskByteDifference'):
        _need(type(arm[key]) is int and arm[key]==0, 'Legal-reference identity/legality failed: '+key)
    for key in ('maximumTeamUlpDistance','maximumDepthDifferenceMm','maximumCrossingOriginalGapMm','maximumColourByteDifference'):
        _need(type(arm[key]) is int and 0<=arm[key]<=1, 'Legal-reference native/output bound exceeded: '+key)
    for key in ('rawTeamChanges','validatedTeamPropagations','rawRgbUlpViolations','maximumRgbUlpDistance',
                'rawRgbChanges','coveredDepthChanges','pairCrossings','ambiguousCompositions',
                'normalExtentChanges','normalChangedColourBytes','normalChangedMaskBytes',
                'normalMaximumColourByteDifference','normalMaximumMaskByteDifference'):
        _need(type(arm[key]) is int and arm[key]>=0, 'Typed nonnegative native diagnostic required: '+key)
    _need(arm['validatedTeamPropagations']==arm['rawTeamChanges'], 'Every changed team sample must be legally propagated')
    rgb_passed=arm['rawRgbUlpViolations']==0
    _need(type(arm['passed']) is bool and arm['passed'] is rgb_passed and
          ((arm['maximumRgbUlpDistance']<=1) is rgb_passed), 'Preserve the model raw-RGB diagnostic verdict')


def _strict_diagnostic(row, invocation, left, right, root):
    """Retain an ordinary strict result, including its honest failure status."""
    report=_retained(row,root)
    _need(report['schema']=='cat-low-memory-comparison/1' and report['synthetic'] is False and
          report['actualProductionDecoderCompositorAndShadow'] is True and
          report['productionSourceCommit']==control.PRODUCTION_SOURCE and report['productionSourceHashes']==control.PRODUCTION_HASHES and
          report['scenarios']==SCENARIOS, 'Actual strict diagnostic production source/domain required')
    _need(type(report['packetPairs']) is int and report['packetPairs']==1280 and
          type(report['compositions']) is int and report['compositions']==26496, 'Strict diagnostic coverage differs')
    for key in ('rawOriginExtentChanges','rawAlphaChanges','extentChanges','changedColourAlphaBytes','changedShadowBytes'):
        _need(type(report[key]) is int and report[key]==0, 'Strict diagnostic native identity failed: '+key)
    for key in ('changedColourBytes','changedMaskBytes','maximumColourByteDifference','maximumMaskByteDifference'):
        _need(type(report[key]) is int and report[key]>=0, 'Typed strict output diagnostic required: '+key)
    expected=report['changedMaskBytes']==0 and report['maximumMaskByteDifference']==0 and report['maximumColourByteDifference']<=1
    _need(type(report['passed']) is bool and row['passed'] is report['passed'] and report['passed'] is expected,
          'Preserve the ordinary strict diagnostic status')
    for role,pin in (('left',left),('right',right)):
        _need(report['manifests'][role]=={key:pin[key] for key in ('path','sha256')}, 'Strict diagnostic role differs')
    binary=control._binary_pin(row['binary'],control.STRICT_COMPARATOR_SHA256)
    _retained(invocation,root)
    control._invocation(invocation,row['binary'],[binary,'--left',left['path'],'--right',right['path'],'--out',row['path']],
                        0 if report['passed'] else 1)
    return report


def _legal_gate(value,root):
    comparison=value['comparison'];report=_retained(comparison,root)
    _need(comparison['kind']==LEGAL_REFERENCE_KIND and comparison['qualityPassed'] is True and
          report['schema']=='cat-native-variation-comparison/2' and report['synthetic'] is False and
          report['actualProductionDecoderCompositorAndShadow'] is True and
          report['productionSourceCommit']==control.PRODUCTION_SOURCE and report['productionSourceHashes']==control.PRODUCTION_HASHES and
          report['scenarios']==SCENARIOS, 'Actual pinned legal-reference model required')
    rows=value['manifests']
    for role,pin in zip(('original','repeat','candidate'),rows):
        _need(report['manifests'][role]=={key:pin[key] for key in ('path','sha256')}, 'Legal-reference manifest role differs')
    repeat,candidate=report['originalRepeat'],report['originalCandidate']
    _legal_arm(repeat);_legal_arm(candidate)
    _need(comparison['originalRepeatPassed'] is repeat['passed'] and comparison['candidatePassed'] is candidate['passed'] and
          type(report['passed']) is bool and comparison['passed'] is report['passed'] and
          report['passed'] is (repeat['passed'] and candidate['passed']), 'Preserve model overall/arm diagnostic statuses')
    binary=control._binary_pin(comparison['binary'],LEGAL_COMPARATOR_SHA256)
    _retained(value['comparisonInvocation'],root)
    control._invocation(value['comparisonInvocation'],comparison['binary'],
        [binary,'--original',rows[0]['path'],'--repeat',rows[1]['path'],'--candidate',rows[2]['path'],'--out',comparison['path']],
        0 if report['passed'] else 1)
    ordinary=_strict_diagnostic(value['strictComparison'],value['strictComparisonInvocation'],rows[0],rows[2],root)
    for ordinary_key,normal_key in (('extentChanges','normalExtentChanges'),('changedColourBytes','normalChangedColourBytes'),
        ('changedMaskBytes','normalChangedMaskBytes'),('maximumColourByteDifference','normalMaximumColourByteDifference'),
        ('maximumMaskByteDifference','normalMaximumMaskByteDifference')):
        _need(ordinary[ordinary_key]==candidate[normal_key], 'Legal model ordinary output differs from strict diagnostic')
    historical=value['strictHistoricalComparison']
    _need(historical['sha256']==STRICT_SPEED_FAILURE_SHA256 and historical['passed'] is False,
          'Preserve the fixed first strict speed failure')
    old=_retained(historical,root)
    historical_right=control.pin(old['manifests']['right']['path'])
    _need(historical_right['sha256']==old['manifests']['right']['sha256'], 'Historical strict manifest changed')
    _retained_pin(historical_right,root)
    _strict_diagnostic(historical,value['strictHistoricalInvocation'],rows[0],historical_right,root)


def validate_speed_receipt(value, base_qualification, source_ref, *, root=ROOT):
    base=control.qualified(base_qualification['path'],base_qualification['sha256'],root=root)
    _need(base['schema']=='cat-low-memory-native-qualification/3' and control.pin(base_qualification['path'])==base_qualification,
          'Keep the complete original baseQ3 qualification')
    policy=value['policy']
    legal=value['schema']=='cat-native-speed-qualification/2'
    _need(value['schema'] in ('cat-native-speed-qualification/1','cat-native-speed-qualification/2') and value['passed'] is True and
          value['core']==control.CORE and value['implementation']==implementation_for(policy) and
          value['baseQualification']==base_qualification and value['sourceRef']==source_ref, 'Unselected speed qualification')
    _need(value['continuationSources']==speed_source_pins(source_ref,policy,root=root), 'Speed continuation source changed')
    captures=['runtime/cataphract-export-speed-20261029/'+name for name in selected_capture_names(policy)]
    _need(value['captureSources']=={capture:value['continuationSources'][capture] for capture in captures}, 'Qualified speed capture closure changed')
    expected_policy=dict(affinity=20480,exrCodec=policy['exrCodec'],capturePolicy=policy['capturePolicy'],threads=2,samples=64)
    if 'shadowPolicy' in policy: expected_policy['shadowPolicy']=policy['shadowPolicy']
    _need(policy==expected_policy and
          policy['exrCodec'] in ('ZIP','NONE'), 'Unselected speed policy')
    rows=value['manifests'];expected_count=3 if legal else 2
    _need(len(rows)==expected_count and len({row['path'] for row in rows})==expected_count, 'Independent original/control/candidate roots required')
    manifests=[_retained(row,root) for row in rows]
    original_domain=_manifest_gate(manifests[0],'original',root)
    for index,manifest in enumerate(manifests[1:],1):
        _need(original_domain==_manifest_gate(manifest,policy['capturePolicy'] if index==len(manifests)-1 else 'original',root),
              'Native packet domains differ')
    _need(len({Path(item['directory']).resolve() for item in manifests})==expected_count, 'Cannot compare a corpus with itself')
    a,b=dict(manifests[0]['quality']),dict(manifests[-1]['quality'])
    _need(a.pop('exr_codec')=='ZIP' and b.pop('exr_codec')==policy['exrCodec'] and a==b, 'Native settings changed beyond selected lossless transport')
    if legal: _need(manifests[1]['quality']==manifests[0]['quality'], 'Unchanged original repeat settings differ')
    tested={Path(row['path']).resolve():row for row in manifests[-1]['executed']}
    _need(all((root/capture).resolve() in tested and
              _committed_row(tested[(root/capture).resolve()],root)==value['captureSources'][capture] and
              hashlib.sha256((root/capture).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==value['captureSources'][capture] for capture in captures),
          'Candidate capture was not executed by native proof')
    (_legal_gate if legal else _strict_gate)(value,root)
    _timing_gate(value,manifests); _supervision_gate(value,manifests,root); _archive_gate(value,manifests,root)
    _measured_admission_gate(value,root)
    qualifier=value['qualificationSources']
    _need(len(qualifier)==1 and Path(qualifier[0]['path']).resolve()==root/'runtime/cataphract-export-speed-20261029/qualify_speed.py',
          'Committed speed qualifier required')
    _committed_row(dict(qualifier[0],source_ref=value['qualificationSourceRef']),root)
    control.source_pins(BASE_REF)
    return value


def qualified_speed(path, expected_sha, base_qualification, source_ref):
    _need(control.sha(path)==expected_sha, 'Speed qualification receipt changed')
    return validate_speed_receipt(control.read(path),base_qualification,source_ref)


def retry_allowed(record):
    """Only a positively recorded, clean owned guard termination may recover.

    Closing our Windows Job can return exit0. It is not native success, and a
    partial startup has no checkpoint yet; neither prevents a bounded retry.
    Bare exit0, native crashes and legacy records without ownership refuse.
    """
    before,after=record.get('phase_count_before'),record.get('phase_count_after')
    owned=record.get('owned_termination',{})
    return (type(record.get('exit_code')) is int and record.get('reason') in RECOVERABLE_GUARDS and
            record.get('error') is None and not record.get('cleanupErrors') and
            type(before) is int and type(after) is int and 0<=before<=after and
            isinstance(owned,dict) and
            all(owned.get(key) is True for key in ('requested','childWasRunning','jobAssigned','jobClosed')))


class ControllerHalt(Exception):
    """A requested or finite waiting stop, distinct from a production failure."""
    def __init__(self,state,message):
        super().__init__(message)
        self.state=state


class SpeedController:
    """One bank lock and finite supervised action attempts; no legacy mutation."""
    def __init__(self,args):
        self.args=args
        self.minimum_free_gib=getattr(args,'minimum_free_gib',0.)
        _need(_finite(self.minimum_free_gib) and self.minimum_free_gib>=0,
              'Minimum free GiB must be finite and nonnegative; it may only raise admission')
        self.bank,self.run_root=Path(args.bank).resolve(),Path(args.run_root).resolve()
        self.base_pin=control.pin(args.qualification)
        _need(self.base_pin['sha256']==args.qualification_sha256, 'Base qualification launch pin changed')
        self.speed_pin=control.pin(args.speed_qualification)
        self.quality=qualified_speed(args.speed_qualification,args.speed_qualification_sha256,self.base_pin,args.source_ref)
        self.sources=speed_source_pins(args.source_ref,self.quality['policy'])
        self.environment=dict(os.environ,PYTHONHASHSEED='0',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',
            DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        self.api,self.probe=legacy.Windows(),MemoryProbe()
        self.state=dict(schema='cat-speed-continuation/1',state='STARTING',source_ref=args.source_ref,
            base_source_ref=BASE_REF,core=control.CORE,source_files=control.source_pins(BASE_REF),speed_source_files=self.sources,
            native_qualification=self.base_pin,speed_qualification=self.speed_pin,started=time.time(),bank=str(self.bank),
            attempts=[],installed=False,implementation=self.quality['implementation'],
            speed_qualification_schema=self.quality['schema'],
            speed_quality_strategy=(LEGAL_REFERENCE_KIND if self.quality['schema']=='cat-native-speed-qualification/2' else 'strict-final-output'))

    def _owned_stop(self):
        return (self.run_root/'STOP').exists() or time.time()-self.state['started']>=OVERALL_SECONDS

    def _halt_if_requested(self):
        if self._owned_stop():
            raise ControllerHalt('OWNED_STOP_OR_72H','Owned STOP or overall72h reached')

    def _protected(self):
        _need(control.pin(self.bank/'STOP')==self.state['legacy_stop'] and
              control.pin(self.bank/'execution_policy_ledger.json')==self.state['legacy_policy_ledger'],
              'Preserve old producer STOP and execution ledger')

    def _storage(self,log_root=None):
        log_root=self.run_root if log_root is None else Path(log_root).resolve()
        _need(log_root.is_relative_to(self.run_root),'Storage evidence must stay in the owned run')
        log_root.mkdir(parents=True,exist_ok=True)
        seen=set()
        for index,target in enumerate((self.bank,self.run_root)):
            anchor=target.anchor.casefold()
            if anchor in seen: continue
            seen.add(anchor)
            command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
                str(ROOT.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'),'-Mode','FreeSpace',
                '-ProtectPath',str(target),'-RequiredGiB','55']
            with (log_root/f'storage_{index}.log').open('xb') as output:
                result=subprocess.run(command,env=self.environment,stdout=output,stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            _need(result.returncode==0,'55GiB output and working storage reserve unavailable')

    def _admission_threshold(self,item):
        return max(physical_admission_gib(self.quality,item['action']),self.minimum_free_gib)

    def _ready(self,sample,busy,item):
        return (action_admission_ready(sample,busy,item['action'],self.quality) and
                sample['availablePhysical']>=self._admission_threshold(item)*GIB)

    def _admit(self,item):
        began,stable=time.monotonic(),0
        threshold=self._admission_threshold(item)
        self.state.update(state='WAITING_FOR_RESOURCE_ADMISSION',waitingAction=item['action'],
                          admissionPhysicalGiB=threshold)
        control.save(self.run_root/'STATE.json',self.state)
        while True:
            self._protected()
            sample=self.probe.snapshot();busy=legacy.conflicts(self.api.processes())
            _need(sample['scopeProcessCount']>=100,'Unrestricted host scope required; no action launched')
            stable=stable+1 if self._ready(sample,busy,item) else 0
            control.save(self.run_root/'ADMISSION.json',dict(memory=sample,conflicts=busy,stableSamples=stable,
                action=item['action'],admissionPhysicalGiB=threshold,
                qualifiedAdmissionPhysicalGiB=physical_admission_gib(self.quality,item['action']),
                requestedMinimumFreeGiB=self.minimum_free_gib,waitSeconds=time.monotonic()-began,
                admissionTimeoutSeconds=self.args.admission_timeout))
            self._halt_if_requested()  # STOP wins even when the third ready sample arrives.
            if time.monotonic()-began>=self.args.admission_timeout:
                raise ControllerHalt('ADMISSION_WAIT_EXPIRED','Configured resource admission wait expired')
            if stable==3: return sample
            time.sleep(2)

    def _recover(self,item,record,stalled):
        """Yield after a known owned interruption; no foreign process control."""
        seconds=30*2**min(stalled,2)
        self.state.update(state='WAITING_AFTER_OWNED_GUARD',recovery=dict(action=item['action'],
            reason=record['reason'],checkpoint=record['phase_count_after'],stalledGuards=stalled,
            maximumStalledGuards=MAX_STALLED_GUARDS,cooldownSeconds=seconds))
        control.save(self.run_root/'STATE.json',self.state)
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            self._halt_if_requested()
            self._protected()
            time.sleep(max(0.,min(2,deadline-time.monotonic())))
        self._halt_if_requested()

    def _attempt(self,folder,item,items):
        admission_round=0
        while True:
            self._admit(item)
            qualified_speed(self.args.speed_qualification,self.args.speed_qualification_sha256,self.base_pin,self.args.source_ref)
            _need(speed_source_pins(self.args.source_ref,self.quality['policy'])==self.sources,'Speed source changed before action')
            admission_round+=1
            evidence=folder/('prelaunch_'+str(admission_round).zfill(4))
            self._storage(evidence)  # The initial check may be hours old after admission wait.
            self._halt_if_requested()
            sample=self.probe.snapshot();busy=legacy.conflicts(self.api.processes())
            _need(sample['scopeProcessCount']>=100,'Unrestricted host scope required before launch')
            ready=self._ready(sample,busy,item)
            control.save(folder/('PRELAUNCH_'+str(admission_round).zfill(4)+'.json'),dict(memory=sample,
                conflicts=busy,ready=ready,admissionPhysicalGiB=self._admission_threshold(item),
                storageEvidence=str(evidence)))
            self._halt_if_requested()  # STOP also wins during expensive prelaunch checks.
            if ready: break
        command=[str(profile_run.BLENDER),'--background','--factory-startup','-t','2','--python-exit-code','1',
            '--python',str(HERE/'speed_driver.py'),'--','--bank',str(self.bank),'--run-root',str(self.run_root),
            '--attempt-root',str(folder),'--action',item['action'],'--source-ref',self.args.source_ref,
            '--qualification',str(Path(self.args.qualification).resolve()),'--qualification-sha256',self.args.qualification_sha256,
            '--speed-qualification',str(Path(self.args.speed_qualification).resolve()),
            '--speed-qualification-sha256',self.args.speed_qualification_sha256]
        record=dict(schema='cat-native-speed-action-supervision/1',action=item['action'],argv=command,
            source_ref=self.args.source_ref,native_qualification=self.base_pin,speed_qualification=self.speed_pin,
            started=time.time(),reason=None,error=None,exit_code=None,phase_count_before=control.completed(self.bank,items),
            affinity=self.quality['policy']['affinity'],counterScope='Blender parent counters; physical/caller/system budgets separately sampled')
        child,job,assigned=None,None,False
        try:
            with (folder/'stdout.log').open('xb') as stdout,(folder/'stderr.log').open('xb') as stderr:
                job=profile_run.OwnedJob()
                child=subprocess.Popen(command,cwd=ROOT,env=self.environment,stdin=subprocess.DEVNULL,
                    stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                record['pid']=child.pid;job.assign(child);assigned=True
                _need(bool(self.api.k.SetProcessAffinityMask(int(child._handle),self.quality['policy']['affinity'])),
                      'Owned action processor affinity unavailable')
                self.state.update(state='RUNNING_NATIVE_ACTION',activeNative=dict(action=item['action'],
                    pid=child.pid,attempt=str(folder)))
                self.state.pop('waitingAction',None)
                control.save(self.run_root/'STATE.json',self.state)
                began,next_census=time.monotonic(),0.
                with (folder/'samples.jsonl').open('x',encoding='utf-8') as samples:
                    while child.poll() is None:
                        tick=time.monotonic();memory=self.probe.snapshot();counters=self.api.counters(child)
                        if counters is None: break
                        samples.write(json.dumps(dict(seconds=tick-began,memory=memory,child=counters))+'\n');samples.flush()
                        for key in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
                            record['minimum_'+key]=min(record.get('minimum_'+key,memory[key]),memory[key])
                        for key in ('peak_ws','private','peak_commit'):
                            record['maximum_'+key]=max(record.get('maximum_'+key,0),counters[key])
                        if profile_run.reserve_reasons(memory): record['reason']='memory-reserve'
                        elif memory['scopeProcessCount']<100: record['reason']='host-scope-lost'
                        elif tick-began>=4*3600: record['reason']='action-timeout'
                        elif self._owned_stop(): record['reason']='owned-stop-or-72h'
                        if tick>=next_census:
                            conflicts=legacy.conflicts(self.api.processes(),child.pid)
                            if conflicts and not record['reason']:
                                record['reason']='game-or-renderer'
                                record['conflicts']=conflicts
                            self._protected()
                            for target,reserve in ((Path('C:/'),200.25*GIB),(self.bank,20.25*GIB)):
                                if shutil.disk_usage(target).free<reserve and not record['reason']: record['reason']='disk-reserve'
                            next_census=tick+1
                        if record['reason']: break
                        time.sleep(max(0.,.5-(time.monotonic()-tick)))
        except BaseException as error:
            record.update(error=repr(error),reason=record['reason'] or 'supervisor-error')
        finally:
            errors=[]
            record['owned_termination']=dict(requested=False,childWasRunning=False,
                                             jobAssigned=assigned,jobClosed=False)
            if job is not None:
                try:
                    running=child is not None and child.poll() is None
                    record['owned_termination'].update(childWasRunning=running,
                        requested=bool(running and assigned and record['reason'] in RECOVERABLE_GUARDS and
                                       record['error'] is None))
                    job.close()
                    record['owned_termination']['jobClosed']=True
                except BaseException as error: errors.append(repr(error))
            if child is not None:
                try:
                    if child.poll() is None: child.terminate()
                    record['exit_code']=child.wait(timeout=30)
                except BaseException as error: errors.append(repr(error))
            if errors:
                record.update(cleanupErrors=errors,reason=record['reason'] or 'cleanup-failure')
            self.state.pop('activeNative',None)
            record.update(finished=time.time(),phase_count_after=control.completed(self.bank,items))
            progress=self.bank/item['action']/'progress.json'
            record['action_checkpoint']=control.read(progress) if progress.exists() else None
            control.save(folder/'SUPERVISION.json',record,exclusive=True)
        return record

    def _verify_closed(self,item):
        proof=control.verify_closed(self.bank,item,self.base_pin)
        if 'speed_qualification' in proof['receipt']:
            _need(proof['receipt']['speed_qualification']==self.speed_pin,'Closed speed action belongs to a different policy')
        return proof

    def run(self):
        _need(self.bank.is_relative_to(control.WORK.resolve()) and self.run_root.is_relative_to(RUNS.resolve()) and
              self.run_root!=RUNS.resolve() and not self.run_root.is_relative_to(self.bank), 'Owned speed bank/run paths required')
        _need(type(self.args.admission_timeout) is int and 0<=self.args.admission_timeout<=OVERALL_SECONDS and
              (self.bank/'STOP').is_file(), 'Keep original producer stopped; admission wait must be0..72h')
        items=reference.read(reference.FROZEN/'inputs.json')['actions'];_need(len(items)==17,'Full17-action source catalog required')
        self.run_root.mkdir(parents=True,exist_ok=False)
        lock=self.bank/'LOW_MEMORY_WRITER_LOCK.json';acquired=False
        try:
            self.state.update(legacy_stop=control.pin(self.bank/'STOP'),legacy_policy_ledger=control.pin(self.bank/'execution_policy_ledger.json'))
            control.save(lock,dict(pid=os.getpid(),run=str(self.run_root),source_ref=self.args.source_ref,qualification=self.base_pin,
                speed_qualification=self.speed_pin,legacy_stop=self.state['legacy_stop']),exclusive=True)
            acquired=True
            control.save(self.run_root/'STARTUP.json',self.probe.startup,exclusive=True)
            _need(self.probe.snapshot()['scopeProcessCount']>=100,'Unrestricted host scope required')
            verified={item['action']:self._verify_closed(item) for item in items if (self.bank/item['action']/'receipt.json').exists()}
            self.state['retained_closed_actions']=[proof['receipt_pin'] for proof in verified.values()]
            self._storage()
            budget=(sum(item['phases'] for item in items)-control.completed(self.bank,items)+len(items))*MAX_STALLED_GUARDS
            stalled_checkpoint,stalled=None,0
            for index in range(1,budget+1):
                if self._owned_stop(): self.state['state']='OWNED_STOP_OR_72H';break
                self._protected()
                item=next((item for item in items if item['action'] not in verified),None)
                if item is None: break
                folder=self.run_root/('attempt_'+str(index).zfill(4));folder.mkdir()
                record=self._attempt(folder,item,items)
                self.state['attempts'].append(control.attempt_pins(folder))
                recoverable=retry_allowed(record)
                if (record['exit_code']==0 and record['reason'] is None) or (recoverable and
                        (self.bank/item['action']/'receipt.json').exists()):
                    verified[item['action']]=self._verify_closed(item)
                    stalled_checkpoint,stalled=None,0
                elif not recoverable:
                    self.state['state']=('OWNED_STOP_OR_72H' if record['reason']=='owned-stop-or-72h'
                                         else 'UNKNOWN_OR_ZERO_PROGRESS_STOPPED');break
                else:
                    checkpoint=(item['action'],record['phase_count_after'])
                    if record['phase_count_after']==record['phase_count_before']:
                        stalled=stalled+1 if stalled_checkpoint==checkpoint else 1
                        stalled_checkpoint=checkpoint
                    else:
                        stalled_checkpoint,stalled=None,0
                    if stalled>=MAX_STALLED_GUARDS:
                        self.state.update(state='GUARD_RETRY_LIMIT_REVIEW_REQUIRED',
                                          stalledCheckpoint=checkpoint,stalledGuards=stalled)
                        break
                    self._recover(item,record,stalled)
                self.state['state']='CONTINUING_VERIFIED_PROGRESS';control.save(self.run_root/'STATE.json',self.state)
            else: self.state['state']='FINITE_ATTEMPT_BUDGET_EXHAUSTED'
            if len(verified)==len(items):
                self.state['state']='ALL_ACTIONS_CLOSED_RELEASE_INTEGRATION_PENDING'
                ledger=self.run_root/'POLICY_LEDGER.json';control.save(ledger,self.state,exclusive=True)
                control.seal_closed(self.bank,items,verified,ledger,self.base_pin)
                control.save(self.bank/'SPEED_CLOSED.json',dict(state='CLOSED_NATIVE_SPEED_BANK_NOT_INSTALLED',
                    native_qualification=self.base_pin,speed_qualification=self.speed_pin,source_ref=self.args.source_ref,
                    execution_policy_ledger=control.pin(ledger),release_gate_integration_pending=True,installed=False),exclusive=True)
        except ControllerHalt as stop:
            self.state.update(state=stop.state,waitReason=str(stop))
        except BaseException as error:
            self.state.update(state='FAILED_REVIEW_REQUIRED',error=repr(error));raise
        finally:
            self.state['finished']=time.time();control.save(self.run_root/'STATE.json',self.state)
            if not (self.run_root/'POLICY_LEDGER.json').exists(): control.save(self.run_root/'POLICY_LEDGER.json',self.state,exclusive=True)
            if acquired:
                _need(control.read(lock)['pid']==os.getpid(),'Do not release another controller lock')
                lock.unlink()


def main():
    parser=argparse.ArgumentParser()
    for name in ('bank','run-root','source-ref','qualification','qualification-sha256','speed-qualification','speed-qualification-sha256'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--admission-timeout',type=int,default=OVERALL_SECONDS)
    parser.add_argument('--minimum-free-gib',type=float,default=0.,
                        help='Additional physical admission floor; never lowers qualified or commit requirements')
    SpeedController(parser.parse_args()).run()


if __name__=='__main__': main()
