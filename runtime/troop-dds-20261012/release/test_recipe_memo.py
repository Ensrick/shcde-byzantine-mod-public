"""Focused real guard/closure controls over tiny synthetic files; no codec run.

An explicitly manufactured already-parsed stored-ZIP cache entry supplies the
worker rows. Actual stored_trace/check_batch pre-cache and selection checks,
actual JSON parsing/digests and real Windows read-sharing handles are exercised.
No ZIP/native/page/corpus/installation acceptance follows from this fixture.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import types
from unittest.mock import patch


def captured(path, **namespace):
    module = types.ModuleType('_recipe_memo_' + path.stem)
    module.__dict__.update(__file__=str(path), **namespace)
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


def require(value, message):
    if not value:
        raise AssertionError(message)


def main(args):
    output = Path(args.out).resolve()
    output.mkdir(parents=True, exist_ok=False)
    source_paths = [Path(args.guard).resolve(), Path(args.previous_guard).resolve(),
                    Path(args.transaction).resolve(), Path(__file__).resolve()]
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
    t = captured(source_paths[2])
    current, old = captured(source_paths[0], t=t), captured(source_paths[1], t=t)
    checks = []
    fixture_number = 0

    def material(module):
        nonlocal fixture_number
        fixture_number += 1
        root = output / ('case-' + str(fixture_number))
        root.mkdir()
        recipe = {'schema': 'troop_dds_corpus_repair_recipe/3',
                  'resourceMode': module.BATCH_RESOURCE_MODE, 'sourceCommit': 'a' * 40,
                  'sourceBindings': {'synthetic.py': 'b' * 64}, 'outputRoot': 'C:/synthetic-recipe',
                  'memoControl': 'original',
                  'syntheticParseWeight': {str(n): 'x' * 192 for n in range(1043)}}
        recipe_raw = (json.dumps(recipe, indent=2) + '\n').encode()
        recipe_path, alternate, archive = root / 'recipe.json', root / 'alternate.json', root / 'archive.bin'
        recipe_path.write_bytes(recipe_raw)
        alternate.write_bytes(recipe_raw)
        archive.write_bytes(b'Explicit already-parsed ZIP boundary only')
        paths = {'recipe': recipe_path, 'alternate': alternate, 'archive': archive}
        inputs = {name: {'sha256': t.sha(path), 'bytes': path.stat().st_size} for name, path in paths.items()}
        job = 'c' * 64
        prefix = 'fit-batches/batch-0'
        generic = {'recipe': 'recipe', 'outputs': {prefix + '/traces.zip': 'archive'},
                   'jobPrefix': 'jobs/' + job, 'outputRelativeRoot': 'conversion/corpus-repairs/synthetic'}
        budget = copy.deepcopy(module.BUDGETS[0])
        binding = {'dotnet': 'synthetic-dotnet', 'worker': 'synthetic-worker', 'binarySHA256': 'd' * 64}
        raw_pixels, payload, decoded = bytes(range(64)), b'\x20' + bytes(15), bytes(reversed(range(64)))
        identifier, input_sha, output_sha = 'e' * 64, '1' * 64, '2' * 64
        header = {'schema': 'troop_dds_fast_bc7_fit_batch/1', 'pixelOrder': 'native-bottom-up-x+4*y',
                  'records': 1, **budget}
        request = {'id': identifier, 'role': 'colour', 'rgbaHex': raw_pixels.hex()}
        result_header = {'schema': 'troop_dds_fast_bc7_fit_results/1', 'inputSHA256': input_sha,
                         'binarySHA256': binding['binarySHA256'], 'runtimeVersion': '9.0.13',
                         'jitPolicy': '0', 'records': 1, 'pixelOrder': header['pixelOrder'], **budget}
        result = {'id': identifier, 'sourceRGBA_SHA256': hashlib.sha256(raw_pixels).hexdigest(),
                  'pairedAlpha_SHA256': None, 'candidates': [{'payloadHex': payload.hex(), 'mode': 5,
                  'rotation': 0, 'indexSelector': 0, 'decodedNativeRGBAHex': decoded.hex()}]}
        footer = {'schema': 'troop_dds_fast_bc7_batch_complete/1', 'inputSHA256': input_sha,
                  'binarySHA256': binding['binarySHA256'], 'completed': 1}
        relative_root = recipe['outputRoot'] + '/' + generic['outputRelativeRoot']
        receipt = {'schema': 'troop_dds_corpus_fit_batch_receipt/1', 'inputSHA256': input_sha,
                   'outputSHA256': output_sha, 'binding': binding, 'completePageProof': False,
                   'command': [binding['dotnet'], 'exec', '--fx-version', '9.0.13', '--roll-forward',
                   'Disable', binding['worker'], 'fit', '--input', relative_root + '/' + prefix + '/input.jsonl',
                   '--output', relative_root + '/' + prefix + '/output.jsonl']}
        nonce, lease_id = 'f' * 32, 'f' * 32 + ':synthetic'
        manifest = {'leaseId': lease_id, 'ownerNonce': nonce}
        storage = {'schema': 'troop_dds_stored_fit_trace/1', 'source': prefix + '/traces.zip',
                   'sha256': inputs['archive']['sha256'], 'bytes': inputs['archive']['bytes'], 'manifestSHA256': '3' * 64}
        trace = {'pathBase': 'corpus_output', 'recordId': identifier}
        for kind, fingerprint in (('input', input_sha), ('output', output_sha), ('receipt', '4' * 64)):
            leaf = kind + ('.json' if kind == 'receipt' else '.jsonl')
            trace[kind] = {'source': prefix + '/' + leaf, 'sha256': fingerprint, 'bytes': 512,
                           'storage': dict(storage, member=leaf)}
        option = {'fitInputTrace': trace, 'fitRequestSHA256': identifier,
                  'sourceNativePixelSHA256': hashlib.sha256(raw_pixels).hexdigest(),
                  'originalAlphaBlockSHA256': [], 'budget': budget, 'configuration': [5, 0, 0]}
        parsed = [header, request], [result_header, result, footer], receipt, manifest
        resource = {'mode': module.BATCH_RESOURCE_MODE, 'header': {'bindings': {'ownerNonce': nonce}},
                    'leases': {lease_id: {'settle': {}, 'admit': {'phase': 'fit_batch', 'job': job, 'stage': 0}}}}
        return types.SimpleNamespace(paths=paths, inputs=inputs, package={'generic': generic}, recipe=recipe,
            recipe_raw=recipe_raw, binding=binding, option=option, parsed=parsed,
            resource=resource, payload=payload, decoded=decoded)

    def evidence(module, data):
        ev = module.Evidence(data.paths, copy.deepcopy(data.inputs), copy.deepcopy(data.package))
        ev.resource_cache = copy.deepcopy(data.resource)
        descriptors = [data.option['fitInputTrace'][name] for name in ('input', 'output', 'receipt')]
        # Explicit semantic adapter: emulate the existing one-slot parsed-ZIP
        # cache; production ZIP grammar is not replaced or claimed by this test.
        key = module.stamp(data.paths['archive']), t.digest(descriptors), t.digest(data.recipe), t.digest(data.binding)
        ev.stored_cache = key, copy.deepcopy(data.parsed)
        return ev

    def counted(action):
        counts = {'recipeReads': 0, 'recipeDigests': 0}
        read, digest = t.codec_read, t.digest
        def read_count(path):
            if Path(path).name in ('recipe.json', 'alternate.json'):
                counts['recipeReads'] += 1
            return read(path)
        def digest_count(value):
            if isinstance(value, dict) and 'syntheticParseWeight' in value:
                counts['recipeDigests'] += 1
            return digest(value)
        with patch.object(t, 'codec_read', read_count), patch.object(t, 'digest', digest_count):
            result = action()
        return result, counts

    def repeat(module):
        data = material(module)
        with t.codec_immutable_closure():
            ev = evidence(module, data)
            def calls():
                values = [module.check_batch(ev, data.option, data.payload, data.binding) for _ in range(8)]
                require(all(value == data.decoded for value in values), 'actual check_batch semantic output differs')
                return values
            values, counts = counted(calls)
            ev.close()
        return values, counts

    old_values, old_counts = repeat(old)
    new_values, new_counts = repeat(current)
    require(old_values == new_values and old_counts == {'recipeReads': 16, 'recipeDigests': 8}
            and new_counts == {'recipeReads': 1, 'recipeDigests': 1}, 'actual hot-path duplicate work RED/GREEN differs')
    checks.append({'name': 'actual-check_batch-old-duplicate-RED-new-one-slot-GREEN',
                   'passed': True, 'old': old_counts, 'new': new_counts, 'resultsExactlyEqual': True})

    data = material(current)
    ev = evidence(current, data)
    first = ev._trace_recipe()
    changed = copy.deepcopy(data.recipe)
    changed['memoControl'] = 'mutation'
    data.paths['recipe'].write_text(json.dumps(changed), encoding='utf-8')
    second = ev._trace_recipe()
    require(first[0]['memoControl'] == 'original' and second[0]['memoControl'] == 'mutation'
            and first[1] != second[1] and ev._trace_recipe_memo is None, 'no-closure fresh-read behavior changed')
    checks.append({'name': 'no-active-closure-fresh-read-observes-mutation', 'passed': True})

    data = material(current)
    with t.codec_immutable_closure():
        ev = evidence(current, data)
        first = ev._trace_recipe()
        external = ev.read('recipe')
        external['memoControl'] = 'public read object mutation'
        require(ev._trace_recipe()[0]['memoControl'] == 'original'
                and ev.read('recipe')['memoControl'] == 'original', 'public read leaked memo object')
        for field, replacement in (('sha256', '0' * 64), ('bytes', data.inputs['recipe']['bytes'] + 1)):
            saved = ev.inputs['recipe'][field]
            ev.inputs['recipe'][field] = replacement
            try:
                ev._trace_recipe()
            except RuntimeError:
                pass
            else:
                raise AssertionError('changed descriptor accepted after memo: ' + field)
            finally:
                ev.inputs['recipe'][field] = saved
        try:
            with data.paths['recipe'].open('r+b') as stream:
                stream.write(b'X')
        except PermissionError:
            pass
        else:
            raise AssertionError('actual held recipe allowed a write')
        ev.close()
    checks.append({'name': 'private-object-sha-length-and-real-write-sharing-refusals', 'passed': True})

    for field in ('role', 'path'):
        data = material(current)
        with t.codec_immutable_closure():
            ev = evidence(current, data)
            def change_key():
                a = ev._trace_recipe()
                if field == 'role':
                    ev.generic['recipe'] = 'alternate'
                else:
                    ev.paths['recipe'] = data.paths['alternate']
                b = ev._trace_recipe()
                require(a == b and a[0] is not b[0], 'changed key retained prior parsed object')
            _, counts = counted(change_key)
            require(counts == {'recipeReads': 2, 'recipeDigests': 2}, 'changed key did not recapture')
        checks.append({'name': 'changed-' + field + '-recaptures-exact-identity', 'passed': True})

    data = material(current)
    with t.codec_immutable_closure():
        ev = evidence(current, data)
        first = ev._trace_recipe()
        old_closure = t._codec_closure
        ev.close()
    with t.codec_immutable_closure():
        second, counts = counted(ev._trace_recipe)
        require(t._codec_closure is not old_closure and first == second and first[0] is not second[0]
                and counts == {'recipeReads': 1, 'recipeDigests': 1}, 'new closure reused old memo')
        ev.close()
    checks.append({'name': 'new-real-closure-recaptures-after-prior-close', 'passed': True})

    data = material(current)
    with t.codec_immutable_closure():
        ev = evidence(current, data)
        require(current.check_batch(ev, data.option, data.payload, data.binding) == data.decoded, 'warm result differs')
        for name in ('descriptor', 'cap', 'payload'):
            option, payload = copy.deepcopy(data.option), data.payload
            if name == 'descriptor':
                option['fitInputTrace']['input']['storage']['member'] = 'foreign.jsonl'
            elif name == 'cap':
                option['fitInputTrace']['input']['bytes'] = 64 * 1024 ** 2 + 1
            else:
                payload = bytes(16)
            try:
                current.check_batch(ev, option, payload, data.binding)
            except RuntimeError:
                pass
            else:
                raise AssertionError('warm memo bypassed unchanged ' + name + ' refusal')
        ev.close()
    checks.append({'name': 'warm-memo-retains-descriptor-cap-and-native-member-refusals', 'passed': True})
    require(before == {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}, 'source changed during controls')
    report = {'schema': 'troop_dds_immutable_recipe_memo_controls/1', 'passed': True, 'checks': checks,
              'sourceInputsBeforeAfterStable': before, 'realReadSharingClosure': True,
              'realCodecWorkerOrNativeDecodeExecuted': False, 'actualPageOrCorpusAccepted': False,
              'boundary': 'Actual guard hot paths and Windows tiny-file closure; parsed ZIP cache and worker rows are explicitly synthetic.'}
    (output / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': True, 'checks': len(checks), 'receipt': str(output / 'receipt.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guard', required=True)
    parser.add_argument('--previous-guard', required=True)
    parser.add_argument('--transaction', required=True)
    parser.add_argument('--out', required=True)
    main(parser.parse_args())
