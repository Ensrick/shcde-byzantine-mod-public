"""Focused production admission checks using tiny, nondeployable file fixtures.

No encoder, image decoder, game, process census, installer or native fitter runs.
The real Windows immutable file closure and exact closed shader comparison are
used. The synthetic pixel hashes describe fixture metadata, not measured art.
"""
import argparse
import copy
import importlib.util
from pathlib import Path
import struct


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def corpus_supplemental_controls(args, out):
    """Real policy readers/gate functions; controlled decode and hash boundaries."""
    import hashlib,json,sys,types
    sys.dont_write_bytecode = True
    observed = {}
    def captured(path, name, **injected):
        path = Path(path).resolve(); raw = path.read_bytes()
        observed[path] = raw
        module = types.ModuleType(name); module.__file__ = str(path); module.__dict__.update(injected)
        exec(compile(raw, str(path), 'exec'), module.__dict__)
        return module
    conversion = Path(__file__).parent.parent / 'conversion'
    producer = captured(args.producer_source or conversion / 'corpus_producer.py', 'rg_corpus_producer')
    transaction = captured(args.transaction_source or Path(__file__).with_name('transaction.py'), 'rg_actual_transaction')
    guard = captured(args.native_guard_source or Path(__file__).with_name('corpus_native_guard.py'), 'rg_corpus_guard', t=transaction)
    selector_path = Path(args.selector_source or conversion / 'block_select.py')
    selector = captured(selector_path, 'rg_actual_selector')
    policy_path = Path(args.policy_source or selector_path.with_name('mask_policy.py'))
    policy = captured(policy_path, 'rg_actual_mask_policy')
    quality_path = Path(args.quality_source or selector_path.with_name('quality.py'))
    quality, settings, gate_sha = selector.load_quality(quality_path, policy_path)
    observed[quality_path.resolve()] = quality_path.read_bytes()
    shader = Path(args.shader_proof).resolve(); observed[shader] = shader.read_bytes()
    binding = policy.shader_policy(shader)
    old_producer = captured(args.baseline_producer, 'rg_preserved_old_producer') if args.baseline_producer else producer
    if args.baseline_native_guard:
        baseline_guard = Path(args.baseline_native_guard).resolve(); raw = baseline_guard.read_bytes(); observed[baseline_guard] = raw
        start = raw.index(b"    require(supplemental['schema'] == 'troop_dds_corpus_supplemental_gate/1'")
        end = raw.index(b"    computed = evidence.read('diskPlan')", start)
        # EOL conversion is disclosed; the selected new helper contains the whole old block otherwise unchanged.
        assert raw[start:end].replace(b'\r\n',b'\n') in observed[Path(guard.__file__)].replace(b'\r\n',b'\n')
    def metric(samples, value=0): return {'samples':samples,'mae':float(value),'p99':float(value),'max':float(value)}
    if args.recorded_fixture:
        path = Path(args.recorded_fixture).resolve(); raw = path.read_bytes(); observed[path] = raw
        assert args.recorded_fixture_sha256 and hashlib.sha256(raw).hexdigest()==args.recorded_fixture_sha256
        recorded = json.loads(raw); assert recorded['schema']=='canonical_rg_recorded_gate_fixture/1'
        mask, frame_rows, measured = recorded['maskRow'], recorded['frameRows'], recorded['recordedMaskQuality']
        assert recorded['initialRootCanonicalKeys']==[] and recorded['encoderMaskPolicy']==binding
        recorded_identity = recorded['provenance']
    else:
        mask = {'source':'fixture/page0_m.png','target':'fixture/page0_m.dds','role':'mask','format':'BC7_UNORM',
            'oldSHA256':'1'*64,'newSHA256':'2'*64,'logicalWidth':4,'logicalHeight':4,'logicalPixelSHA256':'3'*64,'paddingPreservesAllLogicalPixels':False}
        mask['maskEncoding'] = {**binding,'schema':'troop_dds_canonical_mask_encoding/1','originalSourceSHA256':mask['oldSHA256'],
            'originalLogicalRGBA_SHA256':'3'*64,'originalPaddedRGBA_SHA256':'4'*64,'originalLogicalRG_SHA256':'5'*64,
            'derivedLogicalRG_SHA256':'5'*64,'derivedLogicalRGBA_SHA256':'6'*64,'derivedPhysicalRGBA_SHA256':'7'*64,'derivedInputPNG_SHA256':'8'*64,
            'originalPaddingPreservesLogicalRGBA':True,'derivedBlue':0,'derivedAlpha':255,'encoderInputPreservesAllLogicalRGBA':False,'sourceArtChanged':False,'ddsHeaderPayloadUnmodified':True}
        frame_rows = [{'passed':True,'failures':[],'alpha':metric(16),'maskPolicySchema':binding['policy']['schema'],
            'maskUnreadChannelsDiagnosticOnly':['blue','alpha'],'maskVisibleWeighted':{k:metric(16,255 if k=='alpha' else 0)for k in ('redTeamTint','greenChop','blue','alpha')},
            'sevenCutoffAlphaCPU':{str(v):metric(16)for v in policy.CUTOFFS}}]
        measured = {scope:[metric(16),metric(16),metric(16),metric(16,255)]for scope in ('allPixels','nonzeroSourcePixels')}
        recorded_identity = None
    stage = out/'physical-stage'; (stage/'bundle').mkdir(parents=True)
    staged_policy = stage/'src'/transaction.REL/'conversion/mask_policy.py'; staged_policy.parent.mkdir(parents=True); staged_policy.write_bytes(policy_path.read_bytes())
    staged_shader = stage/'evidence/mask-channels/shader-proof.json'; staged_shader.parent.mkdir(parents=True); staged_shader.write_bytes(shader.read_bytes())
    tree = stage/'bundle'; baseline = out/'baseline'; baseline.mkdir()
    base_final = {'schema':'troop_dds_conversion/1','complete':True,'files':[mask], 'encoderEnvironment':{'maskPolicy':binding},
        'maskPolicy':binding['policy'],'maskPolicySource':binding['policySource'],'maskShaderProof':binding['shaderProof']}
    checks = []; folders = {}
    def passes(label, action): action(); checks.append({'name':label,'passed':True})
    def refuses(label, action):
        try: action()
        except (RuntimeError,ValueError,KeyError,TypeError,AssertionError): checks.append({'name':label,'passed':True,'expectedRefusal':True})
        else: raise AssertionError('Unexpected acceptance: '+label)
    def produce(label, module=producer, legacy=False, frames=None, mapping=None, page_metrics=None):
        folder=out/label; folder.mkdir(); folders[label]=folder
        frames=copy.deepcopy(frame_rows if frames is None else frames); final=copy.deepcopy(base_final if mapping is None else mapping)
        for name in ('frame-quality.jsonl','standing-frame-quality.jsonl'):
            (folder/name).write_text(''.join(json.dumps(row)+'\n'for row in frames),encoding='utf-8')
        initial={'schema':'troop_dds_conversion/1','complete':False,'files':final['files'],'encoderEnvironment':{'maskPolicy':binding}}
        assert not any(k in initial for k in ('maskPolicy','maskPolicySource','maskShaderProof'))
        def checked(path, expected):
            assert Path(path)==tree/final['files'][0]['target'] and expected==final['files'][0]['newSHA256']
            return Path(path)
        def validate(original, candidate, role):
            assert Path(original)==baseline/final['files'][0]['source'] and Path(candidate)==tree/final['files'][0]['target'] and role=='mask'
            return copy.deepcopy(measured if page_metrics is None else page_metrics)
        pipeline=types.SimpleNamespace(require_policy=policy.require_policy,require_encoding=policy.require_encoding,shader_policy=policy.shader_policy,validate_page=validate)
        module.check=checked  # Fixture-only DDS hash/decode boundary; no candidate bytes are opened.
        state={'selector':selector,'pipeline':pipeline,'quality':quality,'mapping':initial,'baseline':baseline,'gate_sha':gate_sha}
        result=module.final_supplemental_gate(state,folder,tree)if legacy else module.final_supplemental_gate(state,folder,tree,final)
        return folder,final,result
    class EvidenceFixture:
        def __init__(self, folder): self.folder=folder;self.bundle_root=tree
        def output(self, name, fingerprint):
            path=self.folder/name;assert hashlib.sha256(path.read_bytes()).hexdigest()==fingerprint;return name,path
    refuses('actual-old-producer-current-metrics-RED',lambda:produce('old-red',old_producer,True))
    old_receipt=json.loads((folders['old-red']/'SUPPLEMENTAL_RECEIPT.json').read_text());assert old_receipt['passed'] is False
    old_raw=[json.loads(x)for x in(folders['old-red']/'final-mask-raw-alpha.jsonl').read_text().splitlines()]
    assert old_raw and old_raw[0]['passed'] is False
    refuses('preserved-byte-exact-old-native-supplemental-block-RED',lambda:guard._legacy_corpus_supplemental(EvidenceFixture(folders['old-red']),base_final,old_receipt,{'gateSettingsSHA256':gate_sha}))
    folder,final,receipt=produce('current-green')
    assert receipt['schema']=='troop_dds_corpus_supplemental_gate/2' and receipt['passed'] is True and receipt['legacyDiagnostics']['rawAlphaFailedSourceGroups']==1
    passes('actual-current-policy-producer-and-physical-stage-reader-GREEN',lambda:guard._canonical_corpus_supplemental(EvidenceFixture(folder),final,receipt,{'gateSettingsSHA256':gate_sha}))
    raw_path=folder/'final-mask-raw-alpha.jsonl';raw_original=raw_path.read_bytes();raw_rows=[json.loads(x)for x in raw_original.splitlines()]
    assert raw_rows[0]['legacyRawAlphaPassed'] is False and 'passed'not in raw_rows[0] and raw_rows[0]['rawAlphaDiagnosticOnly'] is True
    checks.append({'name':'incomplete-initial0keys-to-explicit-final3keys-and-truthful-legacy-false','passed':True})
    for label,mutate in [('rg-limit',lambda f:f[0]['maskVisibleWeighted']['redTeamTint'].update(mae=4,p99=4,max=4)),
                          ('colour-alpha-RED',lambda f:f[0].update(passed=False,failures=['alphaMax'])),
                          ('missing-cutoff',lambda f:f[0]['sevenCutoffAlphaCPU'].pop(str(policy.CUTOFFS[-1]))),
                          ('cutoff-sample-coverage',lambda f:f[0]['sevenCutoffAlphaCPU'][str(policy.CUTOFFS[0])].update(samples=0)),
                          ('extra-mask-channel',lambda f:f[0]['maskVisibleWeighted'].update(unknown=metric(0)))]:
        changed=copy.deepcopy(frame_rows);mutate(changed)
        refuses('producer-'+label,lambda changed=changed,label=label:produce(label,frames=changed))
        path=folder/'frame-quality.jsonl';previous=path.read_bytes();path.write_text(''.join(json.dumps(r)+'\n'for r in changed),encoding='utf-8')
        altered=copy.deepcopy(receipt);altered['frameReports']['frame-quality.jsonl']=hashlib.sha256(path.read_bytes()).hexdigest()
        refuses('native-'+label,lambda:guard._canonical_corpus_supplemental(EvidenceFixture(folder),final,altered,{'gateSettingsSHA256':gate_sha}));path.write_bytes(previous)
    for key in ('maskPolicySource','maskShaderProof'):
        changed=copy.deepcopy(final);changed[key]['sha256']='0'*64
        refuses('producer-'+key,lambda changed=changed,key=key:produce('bad-'+key,mapping=changed))
        refuses('native-'+key,lambda changed=changed:guard._canonical_corpus_supplemental(EvidenceFixture(folder),changed,receipt,{'gateSettingsSHA256':gate_sha}))
    changed=copy.deepcopy(final);changed.pop('maskPolicySource')
    refuses('partial-global-policy-refused',lambda:produce('partial-policy',mapping=changed))
    altered=copy.deepcopy(raw_rows);altered[0]['legacyRawAlphaPassed']=True;raw_path.write_text(''.join(json.dumps(r)+'\n'for r in altered),encoding='utf-8')
    bad=copy.deepcopy(receipt);bad['maskRawAlphaReportSHA256']=hashlib.sha256(raw_path.read_bytes()).hexdigest()
    refuses('false-legacy-raw-alpha-PASS-refused',lambda:guard._canonical_corpus_supplemental(EvidenceFixture(folder),final,bad,{'gateSettingsSHA256':gate_sha}));raw_path.write_bytes(raw_original)
    evidence=EvidenceFixture(folder);evidence.bundle_root=None
    refuses('prestage-context-refused',lambda:guard._canonical_corpus_supplemental(evidence,final,receipt,{'gateSettingsSHA256':gate_sha}))
    good_frames=copy.deepcopy(frame_rows)
    for row in good_frames:
        for name in ('blue','alpha'): row['maskVisibleWeighted'][name]=metric(row['maskVisibleWeighted'][name]['samples'])
    zero_measured=copy.deepcopy(measured)
    for scope in ('allPixels','nonzeroSourcePixels'):zero_measured[scope][3]=metric(zero_measured[scope][3]['samples'])
    legacy_folder,legacy_final,legacy_receipt=produce('legacy-green',legacy=True,frames=good_frames,page_metrics=zero_measured)
    passes('legacy-schema1-body-stays-GREEN-on-legacy-metrics',lambda:guard._legacy_corpus_supplemental(EvidenceFixture(legacy_folder),legacy_final,legacy_receipt,{'gateSettingsSHA256':gate_sha}))
    assert all(path.read_bytes()==raw for path,raw in observed.items())
    result={'schema':'troop_dds_canonical_rg_corpus_gate_controls/1','passed':True,'checks':checks,'oldProducerRED':True,'currentProducerAndNativeSupplementalGREEN':True,
        'legacySchema1GREEN':True,'originalLegacyRawAlphaVerdict':False,'gateSettingsSHA256':gate_sha,'recordedFixture':recorded_identity,
        'capturedSources':{str(path):{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}for path,raw in observed.items()},'sourcesStable':True,
        'boundaries':['Actual captured old/new producer functions and preserved exact legacy native block/current native helper','Actual committed-policy/source/shader reader at a real private physical stage; current initial/final transition controlled explicitly','Recorded or manufactured scalar metrics; validate_page and candidate-byte checks are explicit metadata stubs','Controlled report slots do not prove standing/full-corpus coverage; no whole resource/corpus_closure/package acceptance','No image decode, payload, fitter, encoder, SDK, game, install or full-corpus acceptance']}
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('PASS: '+str(len(checks))+' focused actual policy/gate controls; no payload/full-corpus acceptance')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--shader-proof', required=True)
    parser.add_argument('--baseline-transaction', help='Preserved pre-correction transaction.py for actual RED')
    parser.add_argument('--corpus-supplemental-only', action='store_true')
    for name in ('producer-source','native-guard-source','transaction-source','selector-source','policy-source','quality-source','baseline-producer','baseline-native-guard','recorded-fixture','recorded-fixture-sha256'):
        parser.add_argument('--'+name)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.corpus_supplemental_only:
        return corpus_supplemental_controls(args, out)
    fixture = load(Path(__file__).with_name('test_transaction.py'), 'direct_mask_fixture')
    t = fixture.t
    _, stage, base, _, _, plan, mapping = fixture.fixture(out, 1)
    source = Path(__file__).parent.parent / 'conversion/mask_policy.py'
    policy_source = fixture.put(stage / 'src', t.REL + '/conversion/mask_policy.py', source.read_bytes())
    policy = load(policy_source, 'direct_mask_actual_policy')
    shader = Path(args.shader_proof).resolve()
    binding = policy.shader_policy(shader)
    fixture.put(stage, 'evidence/mask-channels/shader-proof.json', shader.read_bytes())
    mapping.update(maskPolicy=binding['policy'], maskPolicySource=binding['policySource'],
                   maskShaderProof=binding['shaderProof'])
    old = mapping['files'][0]
    mask_source = old['source'][:-4] + '_m.png'
    mask_target = old['target'][:-4] + '_m.dds'
    original = fixture.put(base / 'art', mask_source, fixture.png())
    opaque = bytearray(fixture.dds())
    struct.pack_into('<I', opaque, 144, 3)
    target = fixture.put(stage / 'bundle', mask_target, opaque)
    mask = dict(old, source=mask_source, target=mask_target, role='mask',
                oldSHA256=t.sha(original), newSHA256=t.sha(target), logicalPixelSHA256='1' * 64,
                paddingPreservesAllLogicalPixels=False)
    mask['maskEncoding'] = dict(binding, schema='troop_dds_canonical_mask_encoding/1',
        originalSourceSHA256=mask['oldSHA256'], originalLogicalRGBA_SHA256='1' * 64,
        originalPaddedRGBA_SHA256='2' * 64, originalLogicalRG_SHA256='3' * 64,
        derivedLogicalRG_SHA256='3' * 64, derivedLogicalRGBA_SHA256='4' * 64,
        derivedPhysicalRGBA_SHA256='5' * 64, derivedInputPNG_SHA256='6' * 64,
        originalPaddingPreservesLogicalRGBA=True, derivedBlue=0, derivedAlpha=255,
        encoderInputPreservesAllLogicalRGBA=False, sourceArtChanged=False,
        ddsHeaderPayloadUnmodified=True)
    # The descriptor spells its schema fields explicitly; the binding's names
    # become policy/policySource/shaderProof, exactly as the real converter does.
    mapping['files'].append(mask)
    t.write(stage / 'mapping.json', mapping)
    plan['conversionMapping']['sha256'] = t.sha(stage / 'mapping.json')
    art = t.read(base / 'art-inventory.json')
    art[mask_source] = {'sha256': mask['oldSHA256'], 'bytes': original.stat().st_size,
                        'width': 4, 'height': 4}
    supplemental = t.read(stage / plan['evidence']['maskChannels']['source'])
    supplemental.update(schema='troop_dds_mask_channels/2', policy=binding['policy'],
        unreadChannelsDiagnosticOnly=['blue', 'alpha'], thresholds={'visibleWeightedRG': {'mae': 3.0, 'p99': 24}})
    supplemental['bindings']['map'] = {'sha256': t.sha(stage / 'mapping.json'),
                                      'bytes': (stage / 'mapping.json').stat().st_size}
    supplemental['bindings'].update(shaderProof=binding['shaderProof'], maskPolicySource=binding['policySource'])
    supplemental['coverage']['maskPages'] = 1
    supplemental['maskBindings'] = {mask_source: {
        'original': {'sha256': mask['oldSHA256'], 'bytes': original.stat().st_size},
        'candidate': {'sha256': mask['newSHA256'], 'bytes': target.stat().st_size}}}
    receipt_path = stage / 'evidence/mask-channels/direct-receipt.json'

    def selected(receipt):
        t.write(receipt_path, receipt)
        result = copy.deepcopy(plan)
        result['evidence']['maskChannels'] = {'source': receipt_path.relative_to(stage).as_posix(),
                                               'sha256': t.sha(receipt_path)}
        return result

    def refuses(action):
        try:
            action()
        except (RuntimeError, ValueError):
            return
        raise AssertionError('Expected strict production refusal')

    controls = []
    if args.baseline_transaction:
        baseline = load(Path(args.baseline_transaction), 'direct_mask_original_transaction')
        refuses(lambda: baseline.check_dds(target, mask))
        refuses(lambda: baseline.check_mask_channels(stage, selected(supplemental), mapping, base, art))
        controls.append('Preserved original production reader rejects opaque3 and maskChannels/2: RED observed')
    t.check_mask_channels(stage, selected(supplemental), mapping, base, art)
    controls.append('Actual /2 receipt uses committed policy, exact closed shader and unchanged coverage/hash joins')
    t.check_dds(target, mask, canonical_mask=True)
    refuses(lambda: t.check_dds(target, mask))
    refuses(lambda: t.check_dds(target, dict(mask, role='colour'), canonical_mask=True))
    for mode in (2, 4, 5, 8):
        invalid = bytearray(opaque)
        struct.pack_into('<I', invalid, 144, mode)
        path = fixture.put(stage, 'invalid-alpha-' + str(mode) + '.dds', invalid)
        refuses(lambda: t.check_dds(path, mask, canonical_mask=True))
    controls.append('Opaque3 is mask-policy-only; default/colour/premultiplied/custom/reserved metadata refuse')
    for name, value in (('derivedLogicalRG_SHA256', '7' * 64), ('derivedBlue', 1),
                        ('derivedAlpha', 254), ('ddsHeaderPayloadUnmodified', False),
                        ('originalLogicalRGBA_SHA256', '8' * 64)):
        changed = copy.deepcopy(mapping)
        changed['files'][-1]['maskEncoding'][name] = value
        refuses(lambda: t.check_mask_channels(stage, selected(supplemental), changed, base, art))
    controls.append('R/G/source-RGBA/canonical-B/A/no-rewrite provenance mutations refuse')
    for key in ('policy', 'maskPolicySource', 'shaderProof'):
        changed = copy.deepcopy(supplemental)
        if key == 'policy':
            changed[key]['requiredChannels'] = ['redTeamTint']
        else:
            changed['bindings'][key]['sha256'] = '0' * 64
        refuses(lambda: t.check_mask_channels(stage, selected(changed), mapping, base, art))
    for key in ('coverage', 'maskBindings', 'thresholds'):
        changed = copy.deepcopy(supplemental)
        changed[key] = {}
        refuses(lambda: t.check_mask_channels(stage, selected(changed), mapping, base, art))
    changed = copy.deepcopy(supplemental)
    changed['schema'] = 'troop_dds_mask_channels/1'
    refuses(lambda: t.check_mask_channels(stage, selected(changed), mapping, base, art))
    controls.append('Policy/source/shader, full identities, candidate hashes, limits and old-schema substitutions refuse')
    failure = stage / 'evidence/mask-channels/failures.jsonl'
    failure.write_text('retained synthetic failure\n', encoding='utf-8')
    changed = copy.deepcopy(supplemental)
    changed['failureEvidence']['sha256'] = t.sha(failure)
    refuses(lambda: t.check_mask_channels(stage, selected(changed), mapping, base, art))
    controls.append('Nonempty failure evidence remains a hard refusal')
    t.write(out / 'RESULT.json', {'schema': 'troop_dds_direct_mask_admission_controls/1',
        'passed': True, 'controls': controls, 'productionSource': {
            'transaction': t.sha(Path(t.__file__)), 'maskPolicy': t.sha(source)},
        'actualClosedShaderProof': binding['shaderProof'], 'physicalFixtureDDSBytes': len(opaque),
        'boundaries': ['Actual production scalar admission and tiny Windows immutable file closure',
            'Synthetic pixels/reports; no decoder/native-payload/full-corpus/render/installation acceptance'],
        'nativePayloadAccepted': False, 'fullCorpusAccepted': False, 'gameOrInstallAction': False})
    print('PASS: ' + str(len(controls)) + ' bounded admission groups; no native/image/game/install execution')


if __name__ == '__main__':
    main()
