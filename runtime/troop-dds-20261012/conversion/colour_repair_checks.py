"""Bounded source controls and real-input read-only colour validation.

No encoder, fullpage DDS assembly, canonical data or game operation occurs.
The only composition fixture contains two synthetic blocks in memory.
"""
import sys
sys.dont_write_bytecode = True
import argparse, copy, hashlib, importlib.util, json, pathlib, struct, types


def sha(data): return hashlib.sha256(data).hexdigest()


def snap(path):
    a = path.stat(); data = path.read_bytes(); b = path.stat()
    if (a.st_size, a.st_mtime_ns) != (b.st_size, b.st_mtime_ns): raise ValueError('Runner input changed during capture')
    return {'sha256': sha(data), 'bytes': len(data), 'mtimeNs': b.st_mtime_ns}, data


def captured(path, raw, name):
    module = types.ModuleType(name); module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def input_paths():
    bank = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/shields/triangular/diagonal_gold/body_skirmisher/'
    private = 'conversion/failure-1/'
    virtual = private + 'color-diagonal-owned-virtual-3/'
    fit = private + 'owned-bc7-tail-fit-1/run-1/'
    paths = {'baselineIndex': 'baseline/index.json', 'sourceColour': 'baseline/art/' + bank + 'page0.png',
             'sourceMask': 'baseline/art/' + bank + 'page0_m.png', 'frames': 'baseline/art/' + bank + 'frames.tsv',
             'fixedMaskDDS': 'conversion/candidate/art/' + bank + 'page0_m.dds',
             'virtualReport': virtual + 'RESULT.json', 'winningGrid': virtual + 'min-sse-choice-grid.json',
             'winningSpecial': virtual + 'min-sse-selected-special-blocks.json', 'winningFrames': virtual + 'min-sse-frame-metrics.jsonl',
             'virtualPixelProof': virtual + 'VIRTUAL_PIXEL_HASH.json', 'virtualBindings': virtual + 'bindings-before.json',
             'fitReport': fit + 'report.json', 'fitCandidates': fit + 'candidates.jsonl',
             'fitBindingsBefore': fit + 'bindings-before.json', 'fitBindingsAfter': fit + 'bindings-after.json',
             'sourceBlocks': private + 'color-diagonal-owned-virtual-1/SOURCE_TAIL_BLOCKS_NATIVE.json',
             'tinyCpuReport': private + 'color-diagonal-cpu64-run2/RESULT.json',
             'tinyGpuReport': private + 'color-diagonal-gpu-8-16-64/RESULT.json',
             'tinySource': private + 'color-diagonal-cpu64-run2/exact-64-blocks.png',
             'priorMode5': private + 'owned-bc7-prototype/colour-run-1/report.json',
             'priorMode4': private + 'owned-bc7-prototype/colour-run-2-mode4/report.json',
             'bankManifest': 'baseline/art/' + bank + 'manifest.json',
             'contextPage1Colour': 'baseline/art/' + bank + 'page1.png',
             'contextPage1Mask': 'baseline/art/' + bank + 'page1_m.png',
             'quality': 'source-5c737bf891/runtime/troop-dds-20261012/conversion/quality.py',
             'production-aw32DDS': 'conversion/candidate/art/' + bank + 'page0.dds',
             'production-aw32Control': private + 'color-diagonal-probe2/baseline-control.json',
             'cpu-xDDS': private + 'color-diagonal-cpu64-run2/cpu-exhaustive/exact-64-blocks.dds'}
    for weight, run in ((1, 2), (4, 2), (32, 3)):
        folder = private + 'color-diagonal-aw' + str(weight) + '-x-run' + str(run) + '/'
        paths['aw' + str(weight) + '-xDDS'] = folder + 'encoder/page0.dds'
        paths['aw' + str(weight) + '-xControl'] = folder + 'control.json'
    for weight in (8, 16, 64):
        paths['aw' + str(weight) + '-xDDS'] = private + 'color-diagonal-gpu-8-16-64/aw' + str(weight) + '-x/exact-64-blocks.dds'
    return paths


def controls(p, recipe, raw, output, failed_parser):
    results = []
    def negative(name, fn):
        try: fn()
        except ValueError as error: results.append({'name': name, 'refused': True, 'reason': str(error)}); return
        raise AssertionError('Negative control accepted: ' + name)
    def recipe_mutation(name, fn):
        value = copy.deepcopy(recipe); fn(value); negative(name, lambda: p.recipe_contract(value))
    root = output.parents[2]
    producer_path = p.inside(root, recipe['sourceBindings']['colour_repair.py']['source'])
    producer_record, _ = p.snapshot(producer_path)
    p.source_binding_contract(root, recipe, producer_path, producer_record)
    stale = copy.deepcopy(recipe); stale['sourceBindings']['colour_repair.py']['sha256'] = '0' * 64
    negative('stale-producer-source-pin', lambda: p.source_binding_contract(root, stale, producer_path, producer_record))
    negative('executed-producer-path-mismatch', lambda: p.source_binding_contract(root, recipe, pathlib.Path(p.__file__), producer_record))
    stale_record = dict(producer_record, sha256='0' * 64)
    negative('executed-producer-byte-mismatch', lambda: p.source_binding_contract(root, recipe, producer_path, stale_record))
    mutation_dir = output / 'codec-mutation-control'; mutation_dir.mkdir()
    codec_source = p.inside(root, recipe['sourceBindings']['block_codec.py']['source']).read_bytes()
    mutant = mutation_dir / 'block_codec.py'; mutant.write_bytes(codec_source + b'\nUNREVIEWED_CODEC_CHANGE = True\n')
    changed_codec = copy.deepcopy(recipe)
    changed_codec['sourceBindings']['block_codec.py'] = {'source': mutant.relative_to(root).as_posix(), 'sha256': p.digest(mutant.read_bytes())}
    negative('unreviewed-owned-codec-source-change', lambda: p.source_binding_contract(root, changed_codec, producer_path, producer_record))
    negative('original-first-scope-parser-RED', lambda: failed_parser.frame_rows(raw['frames']))
    manifest = json.loads(raw['bankManifest']); sizes, full_count = p.bank_metadata_contract(raw, manifest)
    selected = p.frame_rows(raw['frames'], sizes, full_count)
    if len(selected) != 2506 or full_count != 3288: raise AssertionError('Original two-page parser regression failed')
    lines = raw['frames'].decode('utf-8-sig').splitlines()
    first_other = next(i for i, line in enumerate(lines[1:], 1) if line.split('\t')[2] != '0')
    fields = lines[first_other].split('\t'); fields[4] = str(sizes[1][1]); changed = lines.copy(); changed[first_other] = '\t'.join(fields)
    negative('other-page-outside-original-bounds', lambda: p.frame_rows(('\n'.join(changed) + '\n').encode(), sizes, full_count))
    negative('other-page-table-row-omission', lambda: p.frame_rows(('\n'.join(lines[:first_other] + lines[first_other + 1:]) + '\n').encode(), sizes, full_count))
    changed_manifest = copy.deepcopy(manifest); changed_manifest['pages'][1]['height'] += 4
    negative('other-page-metadata-header-mismatch', lambda: p.bank_metadata_contract(raw, changed_manifest))
    grid = json.loads(raw['winningGrid']); special = json.loads(raw['winningSpecial']); p.grid_contract(grid, special)
    for name, key, value in (('block-grid-pixel-dimension-confusion', 'width', 4096), ('block-grid-native-orientation', 'sourceTopLeftBlockRows', False)):
        bad = grid.copy(); bad[key] = value; negative(name, lambda v=bad: p.grid_contract(v, special))
    recipe_mutation('different-role', lambda r: r.update(role='mask'))
    recipe_mutation('unlisted-source-page', lambda r: r.update(source=p.SOURCE.replace('page0', 'page1')))
    recipe_mutation('wrong-original-art-context', lambda r: r.update(originalArtBaselineIndexSHA256='0' * 64))
    recipe_mutation('wrong-base-kind', lambda r: r.update(baseKind='official-selected'))
    recipe_mutation('virtual-pixel-pin', lambda r: r.update(virtualTopDownRgbaSHA256='0' * 64))
    recipe_mutation('quality-gate-pin', lambda r: r.update(gateSettingsSHA256='0' * 64))
    recipe_mutation('owned-codec-pin', lambda r: r.update(originalCodecSHA256='0' * 64))
    recipe_mutation('missing-tiny-input', lambda r: r['namedInputs'].pop('aw16-xDDS'))
    recipe_mutation('unknown-extra-input', lambda r: r['namedInputs'].update(extra=dict(r['namedInputs']['tinySource'])))
    recipe_mutation('input-alias', lambda r: r['namedInputs']['tinySource'].update(source=r['namedInputs']['sourceColour']['source']))
    recipe_mutation('wholepage-pin', lambda r: r['namedInputs']['aw1-xDDS'].update(sha256='0' * 64))
    recipe_mutation('tiny-payload-pin', lambda r: r['namedInputs']['cpu-xDDS'].update(sha256='0' * 64))
    recipe_mutation('encoder-recipe-pin', lambda r: r['namedInputs']['aw1-xControl'].update(sha256='0' * 64))
    recipe_mutation('paired-layout-source', lambda r: r['namedInputs']['frames'].update(source='baseline/art/elsewhere/frames.tsv'))
    recipe_mutation('unexpected-recipe-field', lambda r: r.update(fallback=True))
    header = raw['production-aw32DDS'][:148]; size = len(raw['production-aw32DDS'])
    p.header_contract(header, size, 4096, 4016)
    for name, offset, value in (('depth2', 24, 2), ('depth-flag', 8, 0x8A1007), ('volume-caps', 112, 0x200000),
                                ('resource-3d', 132, 4), ('srgb-format', 128, 99), ('array2', 140, 2),
                                ('premultiplied-alpha', 144, 2), ('mips2', 28, 2), ('reserved-field', 32, 1),
                                ('shifted-storage-height', 12, 4012)):
        value_header = bytearray(header); struct.pack_into('<I', value_header, offset, value)
        negative(name, lambda h=value_header: p.header_contract(bytes(h), size, 4096, 4016))
    negative('truncated-payload', lambda: p.header_contract(header, size - 16, 4096, 4016))
    negative('unaligned-native-coordinate', lambda: p.block_offset(1, 0))
    negative('flipped-outside-native-coordinate', lambda: p.block_offset(0, 4016))
    negative('portable-parent-traversal', lambda: p.inside(output, '../outside'))
    negative('preexisting-output', lambda: p.output_contract(output, output, []))
    command = json.loads(raw['tinyCpuReport'])['cpu']['command']
    p.command_contract(command, cpu=True)
    for name, index, value in (('cpu-label-gpu', 12, '-gpu'), ('mip2-argv', 3, '2'), ('premultiply-argv', 8, '-pmalpha'),
                                ('codec-srgb-argv', 5, 'BC7_UNORM_SRGB')):
        bad = command.copy(); bad[index] = value; negative(name, lambda v=bad: p.command_contract(v, cpu=True))
    negative('cpu-gpu-alphaweight-confusion', lambda: p.command_contract(command, 32, cpu=False))
    selected = {'payloadHex': '11' * 16, 'payloadSHA256': p.digest(b'\x11' * 16)}
    p.selected_payload_contract(selected, {'payloadHex': '11' * 16})
    negative('owned-member-byte-mutation', lambda: p.selected_payload_contract(selected, {'payloadHex': '22' * 16}))
    negative('owned-member-length', lambda: p.selected_payload_contract({'payloadHex': '11' * 15, 'payloadSHA256': p.digest(b'\x11' * 15)}, {'payloadHex': '11' * 15}))
    # Two-block byte fixture only, in memory. It is not an actual texture,
    # decode, fullpage payload or release artifact, and is never written.
    h = bytearray(header)
    for offset, value in ((12, 4), (16, 8), (20, 32)): struct.pack_into('<I', h, offset, value)
    base = bytes(h) + b'\x11' * 16 + b'\x22' * 16
    other = bytes(h) + b'\x33' * 16 + b'\x44' * 16
    grid = {'choice': [[0, 1]]}; candidate, count, changed = p.assemble_bytes([base, other], grid, {})
    if candidate != bytes(h) + b'\x11' * 16 + b'\x44' * 16: raise AssertionError('Same-offset fixture failed')
    p.verify_assembly(candidate, [base, other], grid, {}, changed)
    bad_header = bytearray(candidate); bad_header[24] = 0
    negative('assembled-header-mutation', lambda: p.verify_assembly(bytes(bad_header), [base, other], grid, {}, changed))
    bad_byte = bytearray(candidate); bad_byte[149] ^= 1
    negative('unlisted-assembled-byte', lambda: p.verify_assembly(bytes(bad_byte), [base, other], grid, {}, changed))
    wrong_offset = bytes(h) + b'\x11' * 16 + b'\x33' * 16
    negative('other-offset-official-block', lambda: p.verify_assembly(wrong_offset, [base, other], grid, {}, changed))
    negative('missing-changed-offset', lambda: p.verify_assembly(candidate, [base, other], grid, {}, []))
    negative('extra-changed-offset', lambda: p.verify_assembly(candidate, [base, other], grid, {}, changed + [148]))
    negative('duplicate-changed-offset', lambda: p.verify_assembly(candidate, [base, other], grid, {}, changed + changed))
    negative('unlisted-block-option', lambda: p.assemble_bytes([base, other], {'choice': [[0, 13]]}, {}))
    negative('missing-tiny-payload', lambda: p.assemble_bytes([base, other], {'choice': [[0, 4]]}, {}))
    mutable = output / 'midrun-mutation-control.bin'; mutable.write_bytes(b'original')
    record, _ = p.snapshot(mutable); mutable.write_bytes(b'mutated')
    negative('midrun-input-mutation', lambda: p.same_inputs({str(mutable): record}))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', required=True, type=pathlib.Path)
    ap.add_argument('--out', required=True, type=pathlib.Path)
    ap.add_argument('--runner-sha', required=True)
    ap.add_argument('--producer-sha', required=True)
    ap.add_argument('--codec-sha', required=True)
    args = ap.parse_args()
    own = pathlib.Path(__file__).absolute(); producer_path = own.with_name('colour_repair.py'); codec_path = own.with_name('block_codec.py')
    initial = {}
    for path, pin in ((own, args.runner_sha), (producer_path, args.producer_sha), (codec_path, args.codec_sha)):
        record, data = snap(path)
        if record['sha256'] != pin: raise ValueError('Source runner/producer/codec pin mismatch')
        initial[str(path)] = record
    if globals().get('_EXECUTED_RECORD') != initial[str(own)]: raise ValueError('Runner executed bytes differ')
    producer_record, producer_raw = snap(producer_path); codec_record, codec_raw = snap(codec_path)
    p = captured(producer_path, producer_raw, '_colour_checks_producer')
    root = p.lexical(args.root); output = p.lexical(args.out)
    if not output.is_relative_to(root / 'conversion/colour-source-checks') or output.exists(): raise ValueError('Fresh private checks output required')
    failed_parser_path = p.inside(root, 'conversion/colour-source-checks/run-1/source/colour_repair.py')
    failed_record, failed_raw = p.snapshot(failed_parser_path)
    if failed_record['sha256'] != '88ceda3036edfc9aa7f05170a1caaa39968abbbd90f00ec9b185f0f0b6c2a2b9': raise ValueError('Preserved failed parser source differs')
    initial[str(failed_parser_path)] = failed_record
    for name in ('FAILED_CHANGE_REVIEW.md', 'ENGINEERING_REVIEW.md'):
        path = root.parents[1] / name; initial[str(path)] = p.snapshot(path)[0]
    named = {}
    raw = {}
    for role, relative in input_paths().items():
        path = p.inside(root, relative); record, data = p.snapshot(path)
        initial[str(path)] = record; named[role] = {'source': relative, 'sha256': record['sha256'], 'container': 'raw'}; raw[role] = data
    dependencies, dep_roots = p.source_tree()
    for role, dep_root in dep_roots.items():
        for key, pin in dependencies.items():
            if key.startswith(role + '/'):
                path = dep_root / key[len(role) + 1:]; record, _ = p.snapshot(path)
                if record['sha256'] != pin: raise ValueError('Decoder changed during initial capture')
                initial[str(path)] = record
    for name in ('python.exe', 'python313.dll'):
        path = pathlib.Path(sys.executable).with_name(name); initial[str(path)] = p.snapshot(path)[0]
    output.mkdir(parents=True)
    p.write_json(output / 'bindings-before.json', initial)
    source = output / 'source'; source.mkdir()
    copied_producer = source / 'colour_repair.py'; copied_producer.write_bytes(producer_raw)
    copied_codec = source / 'block_codec.py'; copied_codec.write_bytes(codec_raw)
    recipe = {'schema': p.SCHEMA, 'role': 'colour', 'source': p.SOURCE, 'baseKind': 'official_gpu_wholepage',
              'originalArtBaselineIndexSHA256': p.PINS['baselineIndex'], 'virtualTopDownRgbaSHA256': p.VIRTUAL_RGBA_SHA,
              'gateSettingsSHA256': p.GATE_SHA, 'sourceCommit': '0' * 40,
              'originalCodecSHA256': p.CODEC_ORIGINAL_SHA,
              'sourceBindings': {name: {'source': path.relative_to(root).as_posix(), 'sha256': pin}
                                 for name, path, pin in (('colour_repair.py', copied_producer, producer_record['sha256']),
                                                         ('block_codec.py', copied_codec, codec_record['sha256']))},
              'namedInputs': named,
              'dependencyInventorySHA256': p.digest(json.dumps(dependencies, sort_keys=True, separators=(',', ':')).encode())}
    p.recipe_contract(recipe)
    failed_parser = captured(failed_parser_path, failed_raw, '_colour_failed_parser')
    negatives = controls(p, recipe, raw, output, failed_parser)
    p.write_json(output / 'negative-controls.json', negatives)
    recipe_path = output / 'recipe.json'; p.write_json(recipe_path, recipe)
    copied_record, copied_raw = snap(copied_producer)
    actual = captured(copied_producer, copied_raw, '_colour_real_validate_only')
    actual._EXECUTED_SOURCE_RECORD = copied_record
    validation_output = root / 'conversion/block-proofs' / (output.name + '-validate-only')
    actual.run(argparse.Namespace(root=root, recipe=recipe_path, out=validation_output,
               recipe_sha=sha(recipe_path.read_bytes()), source_commit='0' * 40, validate_only=True))
    # The actual validator has now imported the previously captured exact
    # decoder. Verify source-coordinate, decoder and layout mutation controls.
    import numpy as np
    from PIL import Image
    with Image.open(p.inside(root, named['sourceColour']['source'])) as image:
        image.load(); row = json.loads(raw['tinyCpuReport'])['blocks'][0]
        for name, mutate in (('original-pixel-mutation', lambda r: r['sourcePixels'][0][0].__setitem__(0, 0)),
                             ('native-orientation-mutation', lambda r: r['nativeBottomLeft'].__setitem__(1, r['nativeBottomLeft'][1] + 4)),
                             ('original-native-offset-mutation', lambda r: r.update(originalDDSByteOffset=r['originalDDSByteOffset'] + 16))):
            bad = copy.deepcopy(row); mutate(bad)
            try: p.original_block_contract(bad, image, np)
            except ValueError as error: negatives.append({'name': name, 'refused': True, 'reason': str(error)})
            else: raise AssertionError('Original source mutation accepted')
    after = {path: p.snapshot(pathlib.Path(path))[0] for path in initial}
    if after != initial or p.source_tree()[0] != dependencies: raise ValueError('Source/input/full decoder provenance changed')
    p.write_json(output / 'bindings-after.json', after)
    validation = json.loads((validation_output / 'receipt.json').read_bytes())
    p.write_json(output / 'negative-controls.json', negatives)
    result = {'schema': 'troop_dds_colour_repair_source_controls/1', 'sourcePreparationOnly': True,
              'producerSHA256': producer_record['sha256'], 'codecSHA256': codec_record['sha256'], 'runnerSHA256': args.runner_sha,
              'sourceInputsDependenciesBeforeEndUnchanged': True, 'capturedBindings': len(initial),
              'negativeControls': negatives, 'negativeControlCount': len(negatives), 'negativeControlsAllRefused': True,
              'actualPinnedInputValidationPassed': validation['validatedSourceProvenance'], 'validationReceiptSHA256': sha((validation_output / 'receipt.json').read_bytes()),
              'validationOutputRelative': validation_output.relative_to(root).as_posix(),
              'countsDerivedFromBoundWinningGrid': validation['chosenBlockCounts'], 'tinyOriginalInputBlocks': validation['inputTinyOriginalBlocks'],
              'priorOwnedOriginalInputBlocks': validation['inputPriorOwnedOriginalBlocks'], 'fitOriginalInputBlocks': validation['inputFitOriginalBlocks'],
              'ownedOptionPillowParityCount': validation['independentPillowOwnedOptionParityCount'],
              'fullTableRows': validation['completeOriginalBankFrames'],
              'selectedPage0Rows': validation['selectedOriginalFrames'], 'otherPageBoundsCheckedBeforeSelection': True,
              'failedParserSHA256': failed_record['sha256'], 'originalFirstParserRED': True, 'correctedTwoPageParserGREEN': True,
              'encodes': 0, 'actualFullpageDdsAssemblies': 0, 'softwareCompressedPayloadProof': False,
              'colourFrameMetricProof': False, 'releaseProof': False, 'liveAcceptancePending': True,
              'boundary': 'Source controls plus real input provenance only. In-memory two-block byte fixture is synthetic and never written. The 40-zero commit denotes a private source fixture, not committed release source.'}
    p.write_json(output / 'receipt.json', result)
    print(json.dumps({'sourceControlsPassed': True, 'negativeControls': len(negatives), 'receiptSHA256': sha((output / 'receipt.json').read_bytes())}, indent=2))
    return 0


if __name__ == '__main__':
    own = pathlib.Path(__file__).absolute(); record, raw = snap(own)
    module = captured(own, raw, '_colour_captured_checks'); module._EXECUTED_RECORD = record
    sys.exit(module.main())
