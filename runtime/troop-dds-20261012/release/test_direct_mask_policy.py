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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--shader-proof', required=True)
    parser.add_argument('--baseline-transaction', help='Preserved pre-correction transaction.py for actual RED')
    args = parser.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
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
