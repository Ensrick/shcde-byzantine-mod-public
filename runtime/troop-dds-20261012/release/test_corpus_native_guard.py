"""Bounded synthetic generic proof controls. No real page/corpus acceptance."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import stat
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET
from unittest.mock import patch

sys.dont_write_bytecode = True
import corpus_native_guard as g
import transaction as t
import test_transaction as fixture


def fitter_controls(out, passed, refused):
    """Actual retained-byte protocol checks; no child or real compiler invoked."""
    out.mkdir(); paths, inputs = {}, {}
    package = {'generic': {'fitterInputs': {}, 'outputs': {}, 'outputRelativeRoot': 'conversion/corpus-repairs/fixture'}}
    def put(name, data, **extra):
        path = out / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
        role = 'role' + str(len(paths)); paths[role] = path
        inputs[role] = {'sha256': t.sha(path), 'bytes': len(data), **extra}; return path, role
    def doc(name, value):
        return put(name, (json.dumps(value, indent=2) + '\n').encode())
    source = out / 'declared-source'; source.mkdir()
    sources = {}
    for filename in ('Codec.cs', 'Program.cs', 'FastBc7Fitter.csproj', 'global.json', 'build.py', 'controls.py', 'INTERFACE.md', 'README.md'):
        data = b'<Project><PropertyGroup><TargetFramework>net9.0</TargetFramework></PropertyGroup></Project>' if filename.endswith('.csproj') else b'Nondeployable source fixture\n'
        path, role = put('declared-source/' + filename, data, basis='source-export', source=t.REL + '/conversion/fast_bc7_fitter/' + filename)
        sources[str(path)] = {'sha256': t.sha(path), 'bytes': len(data)}; package['generic']['fitterInputs'][str(path)] = role
    dotnet, dotnet_role = put('dotnet.exe', b'Nonexecutable compiler fixture')
    worker, worker_role = put('FastBc7Fitter.dll', b'Nonexecutable managed worker fixture')
    project = ET.fromstring((source / 'FastBc7Fitter.csproj').read_bytes()); group = ET.SubElement(project, 'ItemGroup')
    for name in ('Codec.cs', 'Program.cs'):
        ET.SubElement(group, 'Compile', Include=str(source / name))
    generated, generated_role = put('CapturedBuildInputs.csproj', ET.tostring(project, encoding='utf-8', xml_declaration=True))
    build = {'schema': 'troop_dds_fast_bc7_build/1', 'passed': True, 'source': str(source), 'sourceBefore': sources, 'sourceAfter': sources,
        'toolchainBefore': {str(dotnet): {'sha256': t.sha(dotnet), 'bytes': dotnet.stat().st_size}},
        'toolchainAfter': {str(dotnet): {'sha256': t.sha(dotnet), 'bytes': dotnet.stat().st_size}},
        'artifacts': {str(worker): {'sha256': t.sha(worker), 'bytes': worker.stat().st_size}},
        'capturedExplicitCompileProject': {str(generated): {'sha256': t.sha(generated), 'bytes': generated.stat().st_size}},
        'binary': str(worker), 'binarySHA256': t.sha(worker), 'sourceAndCompilerRuntimeStable': True, 'nugetDependencies': [],
        'compileSourceFiles': ['Codec.cs', 'Program.cs'], 'implicitSourceGlobsEnabled': False,
        'executedWrapperSource': {'path': str(source / 'build.py'), 'rawBootstrapSHA256': t.sha(source / 'build.py'), 'executedCapturedSHA256': t.sha(source / 'build.py')},
        'command': [str(dotnet), 'build', str(generated), '-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
                    '-p:EnableDefaultItems=false', '-p:UseSharedCompilation=false', '-nodeReuse:false', '--disable-build-servers']}
    receipt, role = doc('build-receipt.json', build); package['generic']['buildReceipt'] = role
    package['generic']['fitterInputs'].update({str(dotnet): dotnet_role, str(worker): worker_role, str(generated): generated_role, str(receipt): role})
    binding = {'kind': 'reviewed_managed_fast_fitter', 'runtimeVersion': '9.0.13', 'dotnet': str(dotnet), 'worker': str(worker),
               'binarySHA256': t.sha(worker), 'buildReceipt': str(receipt), 'buildReceiptSHA256': t.sha(receipt)}
    passed('retained-build-source-compiler-project-closure', lambda: g.check_build(g.Evidence(paths, inputs, package), {'fitter': binding}, {'fitter': binding}))
    for name, mutation in [('build-source-globs', lambda b: b.update(implicitSourceGlobsEnabled=True)),
                           ('build-wrapper-memory-identity', lambda b: b['executedWrapperSource'].update(executedCapturedSHA256='0' * 64)),
                           ('build-nuget-addition', lambda b: b.update(nugetDependencies=['foreign'])),
                           ('build-compile-membership', lambda b: b.update(compileSourceFiles=['Codec.cs']))]:
        changed = copy.deepcopy(build); mutation(changed); receipt.write_text(json.dumps(changed))
        inputs[role].update(sha256=t.sha(receipt), bytes=receipt.stat().st_size)
        altered = dict(binding, buildReceiptSHA256=t.sha(receipt))
        refused(name, lambda altered=altered: g.check_build(g.Evidence(paths, inputs, package), {'fitter': altered}, {'fitter': altered}))
    recipe_path, recipe_role = doc('recipe.json', {'outputRoot': g.EXTERNAL}); package['generic']['recipe'] = recipe_role
    source_bytes = bytes(range(64)); request_id = 'a' * 64; payload = b'\x20' + bytes(15)
    budget = g.BUDGETS[0]
    request = {'id': request_id, 'role': 'colour', 'rgbaHex': source_bytes.hex()}
    header = {'schema': 'troop_dds_fast_bc7_fit_batch/1', 'pixelOrder': 'native-bottom-up-x+4*y', 'records': 1, **budget}
    raw_input, input_role = put('batch/input.jsonl', ''.join(json.dumps(v) + '\n' for v in (header, request)).encode())
    result_header = {'schema': 'troop_dds_fast_bc7_fit_results/1', 'inputSHA256': t.sha(raw_input), 'binarySHA256': binding['binarySHA256'],
                     'runtimeVersion': '9.0.13', 'jitPolicy': '0', 'records': 1, 'pixelOrder': header['pixelOrder'], **budget}
    result = {'id': request_id, 'sourceRGBA_SHA256': hashlib.sha256(source_bytes).hexdigest(), 'pairedAlpha_SHA256': None,
              'candidates': [{'payloadHex': payload.hex(), 'mode': 5, 'rotation': 0, 'indexSelector': 0, 'decodedNativeRGBAHex': bytes(64).hex()}]}
    footer = {'schema': 'troop_dds_fast_bc7_batch_complete/1', 'inputSHA256': t.sha(raw_input), 'binarySHA256': binding['binarySHA256'], 'completed': 1}
    raw_output, output_role = put('batch/output.jsonl', ''.join(json.dumps(v) + '\n' for v in (result_header, result, footer)).encode())
    root = g.EXTERNAL + '/' + package['generic']['outputRelativeRoot']
    batch = {'schema': 'troop_dds_corpus_fit_batch_receipt/1', 'inputSHA256': t.sha(raw_input), 'outputSHA256': t.sha(raw_output),
             'binding': binding, 'completePageProof': False, 'command': [binding['dotnet'], 'exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable',
                binding['worker'], 'fit', '--input', root + '/batch/input.jsonl', '--output', root + '/batch/output.jsonl']}
    raw_receipt, receipt_role = doc('batch/receipt.json', batch)
    package['generic']['outputs'] = {'batch/input.jsonl': input_role, 'batch/output.jsonl': output_role, 'batch/receipt.json': receipt_role}
    option = {'fitInputTrace': {'pathBase': 'corpus_output', 'recordId': request_id, **{k: {'source': 'batch/' + k + '.jsonl' if k != 'receipt' else 'batch/receipt.json',
        'sha256': t.sha(p)} for k, p in [('input', raw_input), ('output', raw_output), ('receipt', raw_receipt)]}},
        'fitRequestSHA256': request_id, 'sourceNativePixelSHA256': hashlib.sha256(source_bytes).hexdigest(), 'originalAlphaBlockSHA256': [],
        'budget': budget, 'configuration': [5, 0, 0]}
    passed('bounded-native-fit-batch-member-and-runtime-policy', lambda: g.check_batch(g.Evidence(paths, inputs, package), option, payload, binding))
    for name, mutation in [('fit-source-pixels', lambda p: p.update(sourceNativePixelSHA256='0' * 64)),
                           ('fit-member-config', lambda p: p.update(configuration=[4, 0, 0])),
                           ('fit-semantic-mask-relabel', lambda p: p.update(originalAlphaBlockSHA256=['0' * 64])),
                           ('fit-budget-relabel', lambda p: p.update(budget=g.BUDGETS[1]))]:
        changed = copy.deepcopy(option); mutation(changed)
        refused(name, lambda changed=changed: g.check_batch(g.Evidence(paths, inputs, package), changed, payload, binding))
    bad = copy.deepcopy(batch); bad['command'][5] = 'LatestPatch'; raw_receipt.write_text(json.dumps(bad))
    inputs[receipt_role].update(sha256=t.sha(raw_receipt), bytes=raw_receipt.stat().st_size)
    changed = copy.deepcopy(option); changed['fitInputTrace']['receipt']['sha256'] = t.sha(raw_receipt)
    refused('fit-runtime-roll-forward', lambda: g.check_batch(g.Evidence(paths, inputs, package), changed, payload, binding))
    bad = copy.deepcopy(batch); bad['command'][9] = 'D:/unrelated/input.jsonl'; raw_receipt.write_text(json.dumps(bad))
    inputs[receipt_role].update(sha256=t.sha(raw_receipt), bytes=raw_receipt.stat().st_size)
    changed['fitInputTrace']['receipt']['sha256'] = t.sha(raw_receipt)
    refused('fit-command-unrelated-input', lambda: g.check_batch(g.Evidence(paths, inputs, package), changed, payload, binding))


def main(args):
    out = t.canonical_absolute(args.out); assert not out.exists(); out.mkdir(parents=True)
    inputs_before = {p.name: t.sha(p) for p in (Path(__file__), Path(g.__file__), Path(t.__file__))}
    checks = []
    def passed(name, action):
        action(); checks.append({'name': name, 'passed': True})
    def refused(name, action):
        try:
            action()
        except (RuntimeError, KeyError, ValueError, TypeError, IndexError):
            checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
        else:
            raise AssertionError('Accepted negative control: ' + name)
    def put(name, raw):
        p = out / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw); return p
    paths, inputs = {}, {}
    def bind(name, path, **extras):
        paths[name] = path; inputs[name] = {'sha256': t.sha(path), 'bytes': path.stat().st_size, **extras}; return name
    def document(name, value):
        p = out / (name + '.json'); t.write(p, value); bind(name, p); return name
    source = 'BepInEx/plugins/ByzantineUnits/units/fixture/body/page0.png'
    original_sha = 'a' * 64; new_sha = 'b' * 64
    row = {'source': source, 'target': source[:-4] + '.dds', 'oldSHA256': original_sha, 'newSHA256': new_sha,
           'role': 'colour', 'format': 'BC7_UNORM', 'logicalWidth': 8, 'logicalHeight': 4, 'width': 8, 'height': 4, 'payloadBytes': 32}
    context = {'source': source, 'target': row['target'], 'oldSHA256': original_sha, 'currentDDS_SHA256': 'c' * 64,
               'logicalDimensions': [8, 4], 'physicalDimensions': [8, 4], 'frameContext': {'kind': 'atlas', 'page': 0,
                 'table': source.rsplit('/', 1)[0] + '/frames.tsv', 'tableSHA256': '', 'rowCount': 2}}
    initial = {'files': [{**row, 'newSHA256': 'c' * 64}]}; final = {'files': [row]}
    census = {'schema': 'troop_dds_repair_generalization_metadata_census/1', 'diagnosticOnly': True, 'candidateModified': False,
              'additionalPixelDecoding': False, 'sourceAndMetadataIdentitiesUnchanged': True, 'cohorts': [{'aliases': [context]}]}
    proof = {'role': 'colour', 'aliases': [{'role': 'colour', 'context': context}]}
    passed('complete-original-alias-membership', lambda: g.alias_rows(proof, row, initial, final, census))
    for name, alter in [('missing-alias', lambda p: p.update(aliases=[])), ('mask-label-on-colour', lambda p: p.update(role='mask'))]:
        bad = copy.deepcopy(proof); alter(bad); refused(name, lambda bad=bad: g.alias_rows(bad, row, initial, final, census))
    bad = copy.deepcopy(final); bad['files'][0]['role'] = 'white-companion'
    refused('white-alias-relabel', lambda: g.alias_rows(proof, row, initial, bad, census))
    bad = copy.deepcopy(final); bad['files'].append({**row, 'source': source + 'extra', 'target': row['target'] + 'extra'})
    refused('extra-published-alias', lambda: g.alias_rows(proof, row, initial, bad, census))
    table = put('original-frames.tsv', b'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t4\t4\t.5\t.5\t100\n1\t0\t0\t4\t0\t4\t4\t.5\t.5\t100\n')
    bind('table', table, basis='baseline-art', source=context['frameContext']['table']); context['frameContext']['tableSHA256'] = t.sha(table)
    package = {'generic': {'contexts': {context['frameContext']['table']: 'table'}, 'outputs': {}, 'jobPrefix': 'jobs/' + original_sha}}
    evidence = g.Evidence(paths, inputs, package)
    entries = g.context_frames(context, row, evidence); assert len(entries) == 2
    passed('full-original-frame-table', lambda: g.context_frames(context, row, evidence))
    bad = copy.deepcopy(context); bad['frameContext']['rowCount'] = 1
    refused('original-frame-count-cannot-shrink', lambda: g.context_frames(bad, row, evidence))
    bad = dict(row, logicalWidth=7)
    refused('original-frame-geometry-bound', lambda: g.context_frames(context, bad, evidence))
    report_rows = [{'alias': source, 'contextNumber': 0, 'frame': entry, 'passed': True, 'failures': [], 'supplementalFailures': []} for entry in entries]
    report = put('frame-report.jsonl', ''.join(json.dumps(r) + '\n' for r in report_rows).encode()); bind('frames', report)
    original = put('original.bin', b'Nondeployable original context fixture'); bind('original', original, basis='baseline-art', source=source)
    context['oldSHA256'] = t.sha(original); package['generic']['contexts'][source] = 'original'
    package['generic']['outputs'][package['generic']['jobPrefix'] + '/frames.jsonl'] = 'frames'
    proof['frameReport'] = {'source': 'frames.jsonl', 'sha256': t.sha(report)}
    proof['gates'] = {'frameCount': 2, 'passed': True, 'failures': [], 'failedFrameCount': 0, 'physicalHardHoles': 0}
    passed('actual-frame-identity-order', lambda: g.check_frames(proof, row, g.Evidence(paths, inputs, package)))
    original_report = report.read_bytes()
    for name, changed in [('repinned-frame-subset', report_rows[:1]), ('repinned-frame-reorder', report_rows[::-1]),
                           ('repinned-frame-duplicate', [report_rows[0], report_rows[0]])]:
        report.write_bytes(''.join(json.dumps(r) + '\n' for r in changed).encode()); bind('frames', report)
        changed_proof = copy.deepcopy(proof); changed_proof['gates']['frameCount'] = len(changed); changed_proof['frameReport']['sha256'] = t.sha(report)
        refused(name, lambda p=changed_proof: g.check_frames(p, row, g.Evidence(paths, inputs, package)))
    report.write_bytes(original_report); bind('frames', report)
    # Real bounded DDS/ZIP readers, manufactured payloads; no encoder/quality claim.
    header = bytearray(fixture.dds()[:148]); struct.pack_into('<I', header, 16, 8); struct.pack_into('<I', header, 20, 32); header = bytes(header)
    pool, options = [], []
    for n, weight in enumerate((1, 4, 8, 16, 32, 64)):
        data = header + bytes([64]) + bytes([n]) * 15 + bytes([64]) + bytes([n + 1]) * 15
        archive_path = out / ('official-' + str(n) + '.zip')
        entry = zipfile.ZipInfo('payload.dds', (1980, 1, 1, 0, 0, 0)); entry.create_system = 3
        entry.external_attr = (stat.S_IFREG | 0o444) << 16; entry.compress_type = zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(archive_path, 'x') as archive:
            archive.writestr(entry, data)
        with zipfile.ZipFile(archive_path) as archive:
            crc = archive.infolist()[0].CRC
        name = 'official' + str(n)
        bind(name, archive_path, storage='zip', member='payload.dds', crc32=crc, ddsSHA256=hashlib.sha256(data).hexdigest(),
             ddsBytes=len(data), headerSHA256=hashlib.sha256(header).hexdigest())
        option = {'kind': 'official_whole_same_offset', 'alphaWeight': weight, 'archive': archive_path.name,
                  'archive_sha256': t.sha(archive_path), 'payload_sha256': hashlib.sha256(data).hexdigest(),
                  'payload_bytes': len(data), 'container': 'zip', 'member': 'payload.dds'}
        pool.append(option); options.append(option)
        package['generic']['outputs'][package['generic']['jobPrefix'] + '/' + archive_path.name] = name
    grid = put('native-grid.bin', struct.pack('<ii', 0, 1)); bind('grid', grid)
    owned = put('owned.jsonl', b''); bind('owned', owned)
    package['generic']['outputs'].update({package['generic']['jobPrefix'] + '/grid.bin': 'grid', package['generic']['jobPrefix'] + '/owned.jsonl': 'owned'})
    target = put('target.dds', header + bytes([64]) + bytes(15) + bytes([64]) + bytes([2]) * 15)
    proof_native = {'nativeChoiceGrid': {'source': 'grid.bin', 'sha256': t.sha(grid)}, 'ownedSelectedBlocks': {'source': 'owned.jsonl', 'sha256': t.sha(owned)},
                    'selectedOptions': options, 'officialPool': pool, 'base': {'sha256': pool[0]['payload_sha256'], 'archive': pool[0]['archive'], 'headerSHA256': hashlib.sha256(header).hexdigest()}}
    passed('complete-six-source-native-replay', lambda: g.replay_native(g.Evidence(paths, inputs, package), proof_native, target, row, {}))
    grid_data = grid.read_bytes()
    for name, values in [('native-hole', [-1, 1]), ('unknown-native-option', [6, 1]), ('native-choice-orientation', [1, 0])]:
        grid.write_bytes(struct.pack('<ii', *values)); bind('grid', grid)
        bad = copy.deepcopy(proof_native); bad['nativeChoiceGrid']['sha256'] = t.sha(grid)
        refused(name, lambda p=bad: g.replay_native(g.Evidence(paths, inputs, package), p, target, row, {}))
    grid.write_bytes(grid_data); bind('grid', grid)
    bad = copy.deepcopy(proof_native); bad['officialPool'] = bad['officialPool'][:-1]
    refused('six-source-pool-omission', lambda: g.replay_native(g.Evidence(paths, inputs, package), bad, target, row, {}))
    changed = put('changed-target.dds', target.read_bytes()[:-1] + b'\x04')
    refused('unlisted-final-block-mismatch', lambda: g.replay_native(g.Evidence(paths, inputs, package), proof_native, changed, row, {}))
    # File-relative native coordinates include transparent top/right padding.
    pixels = bytes(range(3 * 2 * 4)); padded_item = {'width': 4, 'height': 4}
    native = g.native_pixels(pixels, 3, 2, padded_item, 0, 4)
    assert native[:12] == pixels[12:] and native[12:16] == bytes(4) and native[16:28] == pixels[:12] and native[32:] == bytes(32)
    checks.append({'name': 'native-bottom-up-original-padding', 'passed': True})
    components = ('officialArchiveCeilingBytes', 'privatePhysicalPngCeilingBytes', 'originalAlphaCacheBytes', 'finalCandidateTreeBytes',
                  'retainedRepairedDDSBytes', 'fitCacheCeilingBytes', 'fitProofCeilingBytes', 'frameReportCeilingBytes', 'ownedSelectedProofCeilingBytes', 'peakTemporaryBytes')
    computed = {k: 10 for k in components}; computed.update(schema='troop_dds_corpus_disk_plan/1', maximumAdditionalBytes=100,
        compressionSavingsAssumed=False, hardlinkSavingsAssumed=False, maximumBlocksPerStage=32)
    recipe = {'outputRoot': g.EXTERNAL, 'treeMode': 'copy', 'maximumBlocksPerStage': 32, 'stageSeconds': 300,
              'diskPolicy': {'reserveBytes': 1024 ** 3, 'temporaryBytes': 100, 'maximumAdditionalBytes': 100}}
    passed('explicit-exfat-copy-and-cumulative-budget', lambda: g.output_budget(recipe, computed))
    for name, mutate in [('unreviewed-D-root', lambda r: r.update(outputRoot='D:/Elsewhere')),
                         ('exfat-hardlink-refused', lambda r: r.update(treeMode='hardlink')),
                         ('missing-reserve', lambda r: r['diskPolicy'].update(reserveBytes=0)),
                         ('understated-cumulative-disk', lambda r: r['diskPolicy'].update(maximumAdditionalBytes=99)),
                         ('oversized-temporary-budget', lambda r: r['diskPolicy'].update(temporaryBytes=3 * 1024 ** 3))]:
        bad = copy.deepcopy(recipe); mutate(bad); refused(name, lambda bad=bad: g.output_budget(bad, computed))
    bad = dict(computed, maximumAdditionalBytes=1)
    refused('faked-computed-total', lambda: g.output_budget(recipe, bad))
    refused('decoder-inventory-not-a-label', lambda: g.host_decoder({'files': {'fixture': {'role': 'PIL/fake.py', 'sha256': 'a' * 64}}, 'inventorySHA256': 'b' * 64}))
    fitter_controls(out / 'fitter', passed, refused)
    passed('no-generic-index-for-unrepaired-map', lambda: g.aggregate(out, None, {'files': [row]}, 'd' * 64))
    repaired = dict(row, corpusRepair={'proof': 'jobs/' + original_sha + '/receipt.json', 'proofSHA256': 'e' * 64, 'sourceSHA256': original_sha})
    refused('generic-map-cannot-skip-release-index', lambda: g.aggregate(out, None, {'files': [repaired]}, 'd' * 64))
    index_root = out / 'aggregate'; index_root.mkdir()
    native_proof = put('aggregate/evidence/codec/page-receipt.json', b'{"fixture":true}\n')
    repaired['corpusRepair']['proofSHA256'] = t.sha(native_proof)
    final_mapping = index_root / 'evidence/codec/final-mapping.json'; t.write(final_mapping, {'files': [repaired]})
    actual_map_sha = t.sha(final_mapping)
    package_path = index_root / 'evidence/codec/package.json'
    aggregate_package = {'schema': 'troop_dds_codec_provenance/1', 'kind': g.KIND, 'source': row['source'],
                         'sourceSHA256': original_sha, 'role': row['role'], 'candidateSHA256': new_sha,
                         'producerProof': 'nativeProof', 'generic': {'finalMapping': 'finalMapping'}, 'namedInputs': {'finalMapping': {
                             'basis': 'proof-evidence', 'source': 'evidence/codec/final-mapping.json',
                             'sha256': actual_map_sha, 'bytes': final_mapping.stat().st_size}, 'nativeProof': {
                             'basis': 'proof-evidence', 'source': 'evidence/codec/page-receipt.json',
                             'sha256': t.sha(native_proof), 'bytes': native_proof.stat().st_size}}}
    t.write(package_path, aggregate_package)
    declaration = {'kind': g.KIND, 'reason': 'Manufactured dispatch graph; no actual payload proof',
                   'proof': {'source': 'evidence/codec/package.json', 'sha256': t.sha(package_path), 'bytes': package_path.stat().st_size}}
    index = {'schema': 'troop_dds_corpus_native_release_evidence/1', 'mappingSHA256': actual_map_sha, 'groups': {original_sha: declaration}}
    index_path = index_root / 'evidence/codec/index.json'; t.write(index_path, index)
    index_binding = {'source': 'evidence/codec/index.json', 'sha256': t.sha(index_path), 'bytes': index_path.stat().st_size}
    passed('generic-canonical-release-index-graph', lambda: g.aggregate(index_root, index_binding, {'files': [repaired]}, actual_map_sha))
    for name, mutation in [('generic-index-extra-group', lambda value: value['groups'].update({'f' * 64: declaration})),
                           ('generic-index-wrong-mapping', lambda value: value.update(mappingSHA256='0' * 64)),
                           ('generic-index-pilot-relabel', lambda value: value['groups'][original_sha].update(kind='owned-bc7-block-repair'))]:
        changed = copy.deepcopy(index); mutation(changed); t.write(index_path, changed)
        altered = dict(index_binding, sha256=t.sha(index_path), bytes=index_path.stat().st_size)
        refused(name, lambda altered=altered: g.aggregate(index_root, altered, {'files': [repaired]}, actual_map_sha))
    t.write(index_path, index)
    mixed = dict(repaired, codecException=declaration)
    refused('generic-pilot-contract-mixing', lambda: g.aggregate(index_root, index_binding, {'files': [mixed]}, actual_map_sha))
    foreign_mapping = index_root / 'evidence/codec/foreign-mapping.json'; t.write(foreign_mapping, {'files': [repaired], 'foreignContext': True})
    changed_package = copy.deepcopy(aggregate_package); changed_package['namedInputs']['finalMapping'].update(
        source='evidence/codec/foreign-mapping.json', sha256=t.sha(foreign_mapping), bytes=foreign_mapping.stat().st_size)
    t.write(package_path, changed_package)
    changed_index = copy.deepcopy(index); changed_index['groups'][original_sha]['proof'].update(sha256=t.sha(package_path), bytes=package_path.stat().st_size)
    t.write(index_path, changed_index); changed_binding = dict(index_binding, sha256=t.sha(index_path), bytes=index_path.stat().st_size)
    refused('generic-repinned-foreign-final-mapping', lambda: g.aggregate(index_root, changed_binding, {'files': [repaired]}, actual_map_sha))
    if args.original_reader:
        old_path = t.canonical_absolute(args.original_reader)
        old_sha = t.sha(old_path); assert old_sha == 'ae58066e22985551af45fe23aca1d1c4216f7950cc197ac9a918c8bc8527b259'
        original_ast = ast.parse(old_path.read_text())
        old_function = next(n for n in original_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'aggregate')
        old_budget = next(n for n in original_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'output_budget')
        scope = {'t': t, 'KIND': g.KIND, 'require': g.require, 're': g.re, 'EXTERNAL': g.EXTERNAL,
                 'INTERNAL': t.literal_assignment(old_path, 'INTERNAL')}
        exec(compile(ast.Module(body=[old_function, old_budget], type_ignores=[]), str(old_path), 'exec'), scope)
        old_groups, _ = scope['aggregate'](index_root, changed_binding, {'files': [repaired]}, actual_map_sha)
        assert set(old_groups) == {original_sha} and t.sha(old_path) == old_sha
        checks.append({'name': 'historical-foreign-map-admission-red-retained', 'passed': True})
        t.write(out / 'foreign-final-mapping-red-green.json', {'schema': 'troop_dds_generic_final_map_admission_control/1',
            'passed': True, 'historicalReaderSHA256': old_sha, 'correctedReaderSHA256': t.sha(Path(g.__file__)),
            'actualMappingSHA256': actual_map_sha, 'foreignPortableMappingSHA256': t.sha(foreign_mapping),
            'oldMetadataAdmissionAccepted': True, 'correctedMetadataAdmissionRefused': True,
            'realGameWrites': False, 'boundary': 'Manufactured valid index/package graph with re-pinned foreign final map; metadata admission only, no production payload, full package quality or deployment bypass claimed.'})
        old_c_recipe = copy.deepcopy(recipe); old_c_recipe.update(outputRoot=scope['INTERNAL'], treeMode='hardlink')
        scope['output_budget'](old_c_recipe, computed)
        refused('historical-root-C-output-now-refused', lambda: g.output_budget(old_c_recipe, computed))
        t.write(out / 'output-root-restriction.json', {'schema': 'troop_dds_generic_output_root_restriction/1', 'passed': True,
            'historicalReaderSHA256': old_sha, 'correctedReaderSHA256': t.sha(Path(g.__file__)),
            'oldActualCPredicateAcceptedBoundedMetadata': True, 'correctedCPredicateRefused': True,
            'approvedDNamespace': g.EXTERNAL, 'approvedDMode': 'copy', 'originalInputOrCompilerPathsChanged': False,
            'realGameWrites': False, 'boundary': 'Actual old/new output_budget functions, controlled bounded numerical policy only. No C/D output directory, corpus encode, package or install was executed by this control.'})
    passed('generic-consumer-uses-captured-pinned-bytes', lambda: captured_reader_control(out))
    if any((args.cohorts, args.cohorts_sha, args.original_reader)):
        assert all((args.cohorts, args.cohorts_sha, args.original_reader))
        passed('actual-captured-duplicate-alpha-path-old-red-new-green',
               lambda: actual_alpha_alias_control(args, out))
    assert inputs_before == {p.name: t.sha(p) for p in (Path(__file__), Path(g.__file__), Path(t.__file__))}
    report = {'schema': 'troop_dds_generic_guard_controls/1', 'passed': True, 'checks': checks, 'count': len(checks), 'sourceInputs': inputs_before,
              'sourceBeforeEndStable': True, 'realGameWrites': False, 'actualCorpusOrPageAccepted': False,
              'boundary': 'Manufactured metadata/native bytes; actual bounded DDS/ZIP and filesystem reads. No GPU, fitter child, real troop pixels, whole-corpus quality or install.'}
    t.write(out / 'receipt.json', report); print(json.dumps({'passed': True, 'count': len(checks), 'receiptSHA256': t.sha(out / 'receipt.json')}))


def captured_reader_control(out):
    path = out / 'captured-consumer.py'; data = b'VALUE = "reviewed"\n'
    path.write_bytes(data); fingerprint = t.sha(path)
    with t.corpus_native_reader(path, fingerprint) as module:
        assert module.VALUE == 'reviewed' and module.t is t
    calls = []
    original_read = Path.read_bytes
    def intercepted(path_value):
        if path_value == path:
            calls.append(path_value)
            return data if len(calls) == 1 else b'raise RuntimeError("unreviewed second read")\n'
        return original_read(path_value)
    with patch.object(Path, 'read_bytes', intercepted):
        with t.corpus_native_reader(path, fingerprint) as module:
            assert module.VALUE == 'reviewed'
    assert len(calls) == 1
    def wrong(path_value):
        return b'raise RuntimeError("unreviewed")\n' if path_value == path else original_read(path_value)
    with patch.object(Path, 'read_bytes', wrong):
        try:
            with t.corpus_native_reader(path, fingerprint):
                raise AssertionError('Wrong consumer executed')
        except RuntimeError as error:
            assert 'snapshot differs' in str(error)


def actual_alpha_alias_control(args, out):
    census_path, old_path = map(t.canonical_absolute, (args.cohorts, args.original_reader))
    assert args.cohorts_sha == 'a8cbef79a3a35e31fe31d5375b01fd2bd81b5f385dd44dac032fad005a726581'
    before = {str(p): g.stamp(p) for p in (census_path, old_path)}
    assert t.sha(census_path) == args.cohorts_sha
    assert t.sha(old_path) == 'ae58066e22985551af45fe23aca1d1c4216f7950cc197ac9a918c8bc8527b259'
    old = ast.parse(old_path.read_text())
    function = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == 'original_pixels')
    assignment = next(n for n in function.body if isinstance(n, ast.Assign) and any(isinstance(k, ast.Name) and k.id == 'needed' for k in n.targets))
    # Evaluate only the exact frozen historical metadata expression, not decoder
    # code or a generated payload. The old mismatch is retained as RED evidence.
    expression = compile(ast.Expression(assignment.value), str(old_path), 'eval')
    census = t.codec_read(census_path); observations = []
    for cohort in census['cohorts']:
        original = sorted(cohort['aliases'], key=lambda a: a['target'])
        if not original or 'pairedOriginalColourSHA256' not in original[0]:
            continue
        aliases = [{'context': a} for a in original]
        producer_first = {}
        for context in original:
            fingerprint = context['pairedOriginalColourSHA256']
            if fingerprint not in producer_first:
                producer_first[fingerprint] = context['pairedOriginalColour']
        historical = eval(expression, {'__builtins__': {}}, {'aliases': aliases, 'proof': {'role': 'mask'}})
        corrected = g.paired_original_sources(aliases)
        assert corrected == producer_first
        if historical != producer_first:
            observations.append({'originalMaskSHA256': cohort['sourcePNG_SHA256'], 'aliasCount': len(aliases),
                                 'actualProducerFirst': producer_first, 'historicalConsumerLast': historical,
                                 'oldWouldRejectRealProducerRecord': True, 'correctedMatchesRealProducerRecord': True})
    assert len(observations) == 24
    assert before == {p: g.stamp(Path(p)) for p in before}
    t.write(out / 'actual-duplicate-alpha-paths.json', {'schema': 'troop_dds_actual_alpha_alias_contract/1', 'passed': True,
        'censusSHA256': args.cohorts_sha, 'originalReaderSHA256': before[str(old_path)][0], 'correctedReaderSHA256': t.sha(Path(g.__file__)),
        'oldREDNewGREENCases': len(observations), 'observations': observations, 'inputsBeforeAfterStable': True,
        'realGameWrites': False, 'boundary': 'Actual immutable census metadata and actual producer first-occurrence dedup contract; no pixel decode, encoded output, fitter or complete page/corpus acceptance.'})


def native_orientation_controls(args):
    """Optional real-Pillow block regression with controlled upstream boundaries.

    Calls the actual guard, with synthetic source/padding/paired-alpha fixtures.
    The fixed asymmetric BC7 payload has an independent native RGBA reference.
    This is neither a historical-page replay nor a source-to-fit provenance test.
    """
    from PIL import Image
    import tempfile
    assert not any((args.cohorts, args.cohorts_sha, args.original_reader))
    out = t.canonical_absolute(args.out); assert not out.exists(); out.mkdir(parents=True)
    source_paths = (Path(__file__), Path(g.__file__), Path(t.__file__), Path(fixture.__file__))
    inputs_before = {p.name: t.sha(p) for p in source_paths}
    payload = bytes.fromhex('109a6eba29a06b6000003a0104000000')
    native_reference = bytes.fromhex(
        'd6dede21c6cbcbeba5a5a588d6dede00d6dede00d6dede00a5a5a521d6dede00'
        'd6dede00d6dede00d6dede00d6dede00d6dede00d6dede00d6dede00d6dede00')
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    def reverse_rows(data, row_bytes):
        assert len(data) == row_bytes * 4
        return b''.join(data[row * row_bytes:(row + 1) * row_bytes] for row in (3, 2, 1, 0))
    def mutate_one(data):
        return bytes([data[0] ^ 1]) + data[1:]
    assert len(payload) == 16 and len(native_reference) == 64
    canonical_reference = reverse_rows(native_reference, 16)
    assert native_reference != canonical_reference
    header = bytearray(fixture.dds()[:148]); struct.pack_into('<I', header, 144, 1)
    assert struct.unpack_from('<III', header, 12) == (4, 4, 16)
    assert struct.unpack_from('<IIIII', header, 128) == (98, 3, 0, 1, 1)
    header = bytes(header); checks = []
    def run(name, mask=False, fault=None):
        # Each temporary fixture stays below 64 KiB of logical file content.
        # TemporaryDirectory owns and removes this fresh descendant on all exits.
        with tempfile.TemporaryDirectory(prefix='native-orientation-', dir=out) as temporary:
            folder = Path(temporary).resolve(); assert folder.is_relative_to(out)
            logical = bytes((i * 29 + 17) % 256 for i in range(3 * 3 * 4))
            physical = bytes(16) + b''.join(logical[y * 12:(y + 1) * 12] + bytes(4) for y in range(3))
            source_native = reverse_rows(physical, 16)
            original_path, prepared_path = folder / 'original.png', folder / 'prepared.png'
            Image.frombytes('RGBA', (3, 3), mutate_one(logical) if fault == 'source_pixel' else logical).save(original_path)
            Image.frombytes('RGBA', (4, 4), mutate_one(physical) if fault == 'padding' else physical).save(prepared_path)
            target = folder / 'tiny.dds'; target.write_bytes(header + payload)
            alpha_rgba = b''.join(bytes((31, 47, 59, a)) for a in (0, 33, 255, 64, 128, 200, 17, 224, 99))
            alpha = alpha_rgba[3::4]
            padded_alpha = bytes(4) + b''.join(alpha[y * 3:(y + 1) * 3] + bytes(1) for y in range(3))
            alpha_path, alpha_cache = folder / 'paired.png', folder / 'alpha.u8'
            Image.frombytes('RGBA', (3, 3), alpha_rgba).save(alpha_path)
            alpha_cache.write_bytes(mutate_one(padded_alpha) if fault == 'alpha_padding' else padded_alpha)
            alpha_file_sha, source_file_sha = t.sha(alpha_path), t.sha(original_path)
            originals = {'source': (original_path, source_file_sha), 'paired': (alpha_path, alpha_file_sha)}
            outputs = {'prepared': prepared_path, 'owned': folder / 'owned.jsonl', 'alpha': alpha_cache}
            alpha_native_sha = digest(reverse_rows(padded_alpha, 4))
            owned = {'nativeByteOffset': 148, 'payloadHex': payload.hex(), 'configuration': [4, 0, 0],
                     'sourceNativePixelSHA256': digest(source_native),
                     'originalAlphaBlockSHA256': [alpha_native_sha, alpha_native_sha] if mask else []}
            if fault == 'source_native_hash':
                owned['sourceNativePixelSHA256'] = '0' * 64
            if fault == 'alpha_block_hash':
                owned['originalAlphaBlockSHA256'][1] = '0' * 64
            outputs['owned'].write_text(json.dumps(owned) + '\n', encoding='utf-8')
            proof = {'source': {'path': 'source', 'sha256': source_file_sha, 'pixelSHA256': digest(logical)},
                     'physicalEncoderInput': {'exactOriginalPixelsPlusTransparentPadding': True,
                                              'source': 'prepared', 'sha256': t.sha(prepared_path)},
                     'ownedSelectedBlocks': {'source': 'owned', 'sha256': t.sha(outputs['owned'])},
                     'fitter': {'controlledBoundary': True}, 'dependencies': {'controlledBoundary': True},
                     'role': 'mask' if mask else 'colour',
                     'aliases': [{'context': {'pairedOriginalColourSHA256': alpha_file_sha,
                                              'pairedOriginalColour': 'paired'}} for _ in range(2)],
                     'pairedOriginalAlphaContexts': [],
                     'candidate': {'decodedPixelSHA256': digest(canonical_reference)}}
            if mask:
                proof['pairedOriginalAlphaContexts'] = [{'source': 'paired', 'originalSHA256': alpha_file_sha,
                    'originalAlphaSHA256': digest(alpha), 'cache': 'alpha', 'physicalAlphaSHA256': t.sha(alpha_cache)}]
            if fault == 'final_pixel_hash':
                proof['candidate']['decodedPixelSHA256'] = '0' * 64
            class Evidence:
                def original(self, key, fingerprint):
                    path, expected = originals[key]
                    assert fingerprint == expected == t.sha(path)
                    return path
                def output(self, key, fingerprint, job=False):
                    path = outputs[key]; assert job and fingerprint == t.sha(path)
                    return key, path
            def check_batch(evidence, row, given_payload, binding):
                assert given_payload == payload and row['payloadHex'] == payload.hex()
                assert row['configuration'] == [4, 0, 0] and binding == proof['fitter']
                assert row['sourceNativePixelSHA256'] == digest(source_native)
                return mutate_one(native_reference) if fault == 'native_reference' else native_reference
            identity = {'controlledDependencyIdentity': True}
            message = None
            with patch.object(g, 'host_decoder', return_value=(Image, identity)), \
                    patch.object(g, 'decoder_snapshot', return_value=identity), \
                    patch.object(g, 'check_batch', side_effect=check_batch) as batch:
                try:
                    g.original_pixels(Evidence(), proof, target,
                        {'logicalWidth': 3, 'logicalHeight': 3, 'width': 4, 'height': 4})
                except RuntimeError as error:
                    message = str(error)
                assert batch.call_count == (0 if fault in ('source_pixel', 'padding', 'source_native_hash') else 1)
            wanted = {
                'source_pixel': 'original logical RGBA identity differs',
                'padding': 'prepared input resampled/changed original pixels or padding',
                'source_native_hash': 'owned original native RGBA differs',
                'native_reference': 'intact owned block independent native decode differs',
                'alpha_padding': 'physical original alpha/padding differs',
                'alpha_block_hash': 'joint original native alpha block differs',
                'final_pixel_hash': 'actual complete DDS pixels differ'}.get(fault)
            assert message == ('Generic corpus: ' + wanted if wanted else None), (name, message, wanted)
            assert sum(path.stat().st_size for path in folder.iterdir()) < 64 * 1024
            checks.append({'name': name, 'passed': True, 'mask': mask,
                           'expectedRefusal': wanted, 'actualRefusal': message})
    run('asymmetric-native-block-direct-RGBA')
    run('asymmetric-native-block-two-alias-mask', mask=True)
    for fault in ('native_reference', 'source_pixel', 'padding', 'source_native_hash', 'final_pixel_hash'):
        run('reject-' + fault, fault=fault)
    for fault in ('alpha_padding', 'alpha_block_hash'):
        run('reject-' + fault, mask=True, fault=fault)
    assert inputs_before == {p.name: t.sha(p) for p in source_paths}
    assert not any(out.iterdir()), 'Owned temporary fixtures were not removed'
    report = {'schema': 'troop_dds_native_orientation_controls/1', 'passed': True, 'checks': checks,
              'count': len(checks), 'sourceInputs': inputs_before, 'sourceBeforeEndStable': True,
              'Pillow': Image.__version__, 'payloadSHA256': digest(payload),
              'nativeReferenceSHA256': digest(native_reference), 'syntheticPixels': True,
              'maximumFixtureLogicalBytes': 64 * 1024, 'temporaryFixturesRemoved': True,
              'realGameWrites': False, 'actualFullPageAccepted': False, 'actualCorpusOrPageAccepted': False,
              'boundary': 'Actual original_pixels/native_pixels/paired_original_sources and JSONL reader; real Pillow DDS decoding. Synthetic 3x3 source/4x4 padded pixels and paired alpha. Evidence, check_batch fit provenance/worker execution, and dependency inventory are controlled. No historical page replay, source-to-fit binding, full-page quality, corpus or deployment acceptance.'}
    t.write(out / 'receipt.json', report)
    print(json.dumps({'passed': True, 'count': len(checks), 'receiptSHA256': t.sha(out / 'receipt.json')}))


def fresh_guard_authority_controls(args):
    """Real fresh metadata validator; no payload, codec, native or private data."""
    import importlib.util

    release = Path(__file__).resolve().parent
    continuation = release / 'continuation'
    out = Path(args.out).resolve()
    assert not out.exists(), 'Fresh controls require a new owned receipt directory'
    names = ('closed_prefix', 'prefix_ledger', 'native_reuse',
             'continuation_ledger', 'evidence_capsule', 'complete_gates',
             'immutable_inputs', 'coordinator_support')
    source_paths = [Path(__file__).resolve(), release / 'corpus_native_guard.py',
                    release / 'continuation_release_guard.py',
                    *(continuation / (name + '.py') for name in names)]
    def fingerprints():
        return {str(path.relative_to(release)): {
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes': path.stat().st_size} for path in source_paths}
    inputs_before = fingerprints()
    guard_path = release / 'corpus_native_guard.py'
    guard_role = {'path': str(guard_path),
                  **inputs_before['corpus_native_guard.py']}
    checks = []
    def checked(name, condition):
        assert condition, name
        checks.append({'name': name, 'passed': True})
    absent = object()
    registration_before = {name: sys.modules.get(name, absent)
                           for name in (*names, 'continuation_release_guard')}
    with patch.dict(sys.modules):
        modules = {}
        for name in (*names, 'continuation_release_guard'):
            path = (continuation if name in names else release) / (name + '.py')
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            modules[name] = module
        prefix = modules['closed_prefix']
        coordinator = modules['coordinator_support']
        configurator = modules['continuation_release_guard']
        def reference(path, sha, size=1):
            return {'path': str(path), 'sha256': sha, 'bytes': size}
        fresh_files = {name: reference(out / 'fresh-source' / name, sha)
                       for name, sha in prefix.FRESH_SOURCE8.items()}
        historical_files = {name: reference(out / 'historical-source' / name, sha)
                            for name, sha in prefix.SOURCE8.items()}
        manifest = {
            'schema': prefix.DUAL_SCHEMA,
            'nativeGuard': reference(out / 'historical-native-guard.py', prefix.NATIVE_GUARD_SHA),
            'nativeReplayGuard': copy.deepcopy(guard_role),
            'freshAuthority': {
                'sourceCommit': prefix.FRESH_SOURCE_COMMIT,
                'recipe': reference(out / 'fresh-recipe.json', hashlib.sha256(b'fresh recipe fixture').hexdigest()),
                'sourceExport': reference(out / 'fresh-export.json', hashlib.sha256(b'fresh export fixture').hexdigest()),
                'sourceBindings': copy.deepcopy(prefix.FRESH_SOURCE8),
                'sourceFiles': fresh_files},
            'historicalSourceExport': reference(out / 'historical-export.json', hashlib.sha256(b'historical export fixture').hexdigest()),
            'historicalSourceFiles': historical_files}
        fresh = manifest['freshAuthority']
        manifest['protectedInputs'] = copy.deepcopy([
            *fresh_files.values(), *historical_files.values(),
            guard_role, fresh['recipe'], fresh['sourceExport'],
            manifest['historicalSourceExport']])
        # This is the production comparison that failed before configure().
        # The expected SHA comes from the external guard file, never its pin.
        checked('real-fresh-validator-accepts-external-current-guard',
                prefix.validate_fresh_structure(manifest) is fresh)
        def repin(changed, before, after):
            indices = [i for i, row in enumerate(changed['protectedInputs'])
                       if prefix.path_key(row['path']) == prefix.path_key(before['path'])]
            assert len(indices) == 1
            changed['protectedInputs'][indices[0]] = copy.deepcopy(after)
        def refused(name, changed, reason):
            try:
                prefix.validate_fresh_structure(changed)
            except ValueError as error:
                assert str(error) == 'Closed prefix: ' + reason, (name, str(error), reason)
                checks.append({'name': name, 'passed': True,
                               'expectedRefusal': reason, 'actualRefusal': str(error)})
            else:
                raise AssertionError('Accepted negative control: ' + name)
        guard_reason = 'separate fixed conditional native replay guard required'
        protected_reason = 'dual authority is outside exact protected inputs'
        for name, sha, size in (
                ('reject-repinned-wrong-guard-sha', '0' * 64, guard_role['bytes']),
                ('reject-repinned-historical-replay-guard', prefix.NATIVE_REPLAY_GUARD_SHA, guard_role['bytes']),
                ('reject-repinned-empty-guard', guard_role['sha256'], 0)):
            bad = copy.deepcopy(manifest); before = copy.deepcopy(bad['nativeReplayGuard'])
            bad['nativeReplayGuard'].update(sha256=sha, bytes=size)
            repin(bad, before, bad['nativeReplayGuard'])
            refused(name, bad, guard_reason)
        bad = copy.deepcopy(manifest); before = copy.deepcopy(bad['nativeReplayGuard'])
        bad['nativeReplayGuard']['path'] = bad['nativeGuard']['path']
        repin(bad, before, bad['nativeReplayGuard'])
        refused('reject-repinned-historical-guard-path-alias', bad, guard_reason)
        bad = copy.deepcopy(manifest); bad['nativeReplayGuard']['bytes'] += 1
        refused('reject-guard-protected-tuple-mismatch', bad, protected_reason)
        bad = copy.deepcopy(manifest)
        bad['protectedInputs'].append(copy.deepcopy(bad['protectedInputs'][0]))
        refused('reject-protected-path-alias', bad, protected_reason)
        bad = copy.deepcopy(manifest); bad['freshAuthority']['sourceCommit'] = prefix.SOURCE_COMMIT
        refused('reject-historical-commit-in-fresh-tuple', bad, 'genuine distinct fresh source commit required')
        bad = copy.deepcopy(manifest); bad['freshAuthority']['extraAuthority'] = True
        refused('reject-extra-fresh-tuple-authority', bad, 'explicit independently admitted fresh authority tuple required')
        bad = copy.deepcopy(manifest); bad['freshAuthority']['sourceBindings'] = copy.deepcopy(prefix.SOURCE8)
        refused('reject-historical-bindings-in-fresh-tuple', bad, 'only actual engine/producer/resource source successors are permitted')
        bad = copy.deepcopy(manifest); row = bad['freshAuthority']['sourceFiles']['corpus_engine.py']
        before = copy.deepcopy(row); row['sha256'] = '0' * 64; repin(bad, before, row)
        refused('reject-repinned-fresh-source-file-sha', bad, 'fresh source role/file/raw hash differs')
        bad = copy.deepcopy(manifest); row = bad['freshAuthority']['recipe']
        before = copy.deepcopy(row); row['sha256'] = prefix.RECIPE_SHA; repin(bad, before, row)
        refused('reject-repinned-historical-recipe-in-fresh-tuple', bad, 'fresh recipe must have its own genuine raw identity')
        bad = copy.deepcopy(manifest); bad['freshAuthority']['sourceExport']['bytes'] += 1
        refused('reject-fresh-export-protected-tuple-mismatch', bad, protected_reason)
        bad = copy.deepcopy(manifest); row = bad['historicalSourceFiles']['corpus_engine.py']
        before = copy.deepcopy(row); row['sha256'] = prefix.FRESH_SOURCE8['corpus_engine.py']; repin(bad, before, row)
        refused('reject-repinned-fresh-source-in-historical-tuple', bad, 'historical source69 raw file identity differs')
        checked('actual-coordinator-import-binds-current-guard',
                coordinator.FRESH_NATIVE_REPLAY_GUARD_SHA == guard_role['sha256']
                and coordinator.FRESH_NATIVE_REPLAY_GUARD_SHA is prefix.FRESH_NATIVE_REPLAY_GUARD_SHA
                and coordinator.validate_structure is prefix.validate_structure
                and coordinator.import_bound is prefix.import_bound)
        checked('configurator-fresh-guard-pin-is-external-current-guard',
                configurator.FRESH_GUARD_SHA == guard_role['sha256'])
        checked('configurator-fresh-closed-prefix-pin-is-actual-source',
                configurator.FRESH_HELPERS['closed_prefix'] == inputs_before[str(Path('continuation') / 'closed_prefix.py')]['sha256'])
        configure_tree = ast.parse((release / 'continuation_release_guard.py').read_text(encoding='utf-8-sig'))
        configure = next(node for node in configure_tree.body if isinstance(node, ast.FunctionDef) and node.name == 'configure')
        choices = {(node.test.id, node.body.id, node.orelse.id)
                   for node in ast.walk(configure) if isinstance(node, ast.IfExp)
                   and all(isinstance(value, ast.Name) for value in (node.test, node.body, node.orelse))}
        checked('actual-configurator-keeps-explicit-fresh-historical-selection',
                {('fresh', 'FRESH_HELPERS', 'FIXED_HELPERS'),
                 ('fresh', 'FRESH_GUARD_SHA', 'GUARD_SHA')} <= choices)
        checked('historical-native-and-helper-authorities-unchanged',
                prefix.NATIVE_GUARD_SHA == '6ba3ecfff219d0cd09df85f9de1421487306d3ecbd0164213bedfb08fb883b0b'
                and prefix.NATIVE_REPLAY_GUARD_SHA == configurator.GUARD_SHA == '6f20cc1d01a44b228cf280c665341c913b9b0d97ee7c4a72ba1e790c44fc9ed9'
                and configurator.FIXED_HELPERS['closed_prefix'] == '2f2aea8af3c310c975eb15439d5fd9f2da4bca3542df2d1c534a6c745569ec8c'
                and prefix.SOURCE_COMMIT == '69fdbcf9cc4c522486a9c3aca10edcd774117a95'
                and prefix.RECIPE_SHA == 'eabb7d3a02edf7630438cddc0c4c88d4760c1a1c8e5d744f17efd8a31230f19e'
                and prefix.TRANSACTION_SHA == '98e1b8c53a697a737f04917e98bf16749c3246712eb42efeea7c6997832a4d73')
    checked('controlled-module-registrations-restored',
            all(sys.modules.get(name, absent) is value for name, value in registration_before.items()))
    checked('source-before-end-stable', inputs_before == fingerprints())
    out.mkdir(parents=True)
    report = {'schema': 'troop_dds_fresh_guard_authority_controls/1', 'passed': True,
              'checks': checks, 'count': len(checks), 'sourceInputs': inputs_before,
              'externalGuardRole': guard_role, 'sourceBeforeEndStable': True,
              'controlledModuleRegistrations': list(registration_before),
              'moduleRegistrationsRestored': True,
              'moduleLoadMethod': 'Actual adjacent helper sources loaded in dependency order with importlib.util inside restoring patch.dict(sys.modules); constants are not injected or overwritten',
              'syntheticMetadataOnly': True, 'privateDataRequired': False,
              'codecOrPayloadExecution': False, 'nativeOrSDKExecution': False,
              'realGameWrites': False, 'actualCorpusOrPageAccepted': False,
              'boundary': 'Actual validate_fresh_structure and coordinator import binding; configurator pins and selection AST. Only source files are read. Synthetic path/hash/length references are never opened. No full validate_structure, configure, native guard validation, codec, payload, SDK, game or production run acceptance.'}
    t.write(out / 'receipt.json', report)
    print(json.dumps({'passed': True, 'count': len(checks),
                      'receiptSHA256': hashlib.sha256((out / 'receipt.json').read_bytes()).hexdigest()}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    parser.add_argument('--cohorts'); parser.add_argument('--cohorts-sha'); parser.add_argument('--original-reader')
    parser.add_argument('--native-orientation', action='store_true',
                        help='Run real-Pillow native block orientation controls; synthetic pixels, no full-page acceptance')
    parser.add_argument('--fresh-guard-authority', action='store_true',
                        help='Run portable fresh guard authority metadata controls; no codecs, payloads or private data')
    args = parser.parse_args()
    if args.fresh_guard_authority and args.native_orientation:
        parser.error('--fresh-guard-authority and --native-orientation are separate control routes')
    if args.fresh_guard_authority:
        fresh_guard_authority_controls(args)
    elif args.native_orientation:
        native_orientation_controls(args)
    else:
        main(args)
