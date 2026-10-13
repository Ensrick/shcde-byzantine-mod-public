"""Tiny actual-worker adapter controls; manufactured blocks only, no art corpus."""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import time

import corpus_engine as engine
import corpus_producer as producer


def run(args):
    build_path = producer.check(args.build_receipt, args.build_receipt_sha256)
    build = producer.read_json(build_path)
    output = producer.lexical(args.out)
    namespace = producer.lexical(Path(__file__).parents[3] / '_work/bc7-dds-20261012/conversion/corpus-producer-controls')
    producer.require(output.is_relative_to(namespace) and output != namespace and not output.exists(), 'Fresh private control output required')
    sources = {str(path): producer.sha(path) for path in Path(__file__).parent.iterdir()
               if path.name in ('corpus_engine.py', 'corpus_producer.py', 'corpus_producer_checks.py',
                                'corpus_producer_integration.py', 'block_codec.py', 'block_select.py', 'pipeline.py', 'quality.py')}
    for name in ('block_codec.py', 'block_select.py', 'pipeline.py', 'quality.py'):
        producer.require(str(Path(__file__).with_name(name)) in sources, 'Control source inventory incomplete')
    codec = producer.load_module(Path(__file__).with_name('block_codec.py'), 'control_exact_reference_codec')
    producer.original_codec_identity(Path(__file__).with_name('block_codec.py'),
                                    'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f')
    selector = producer.load_module(Path(__file__).with_name('block_select.py'), 'control_dependency_inventory')
    dependencies = selector.dependency_inventory()
    quality = producer.load_module(Path(__file__).with_name('quality.py'), 'control_process_sampler_quality')
    sys.modules['quality'] = quality
    pipeline = producer.load_module(Path(__file__).with_name('pipeline.py'), 'control_process_sampler')
    dotnet = [path for path in build['toolchainBefore'] if Path(path).name.casefold() == 'dotnet.exe']
    producer.require(len(dotnet) == 1, 'Actual build has ambiguous dotnet host')
    binding = {'kind': 'reviewed_managed_fast_fitter', 'worker': build['binary'], 'dotnet': dotnet[0],
               'binarySHA256': build['binarySHA256'], 'runtimeVersion': '9.0.13',
               'buildReceipt': str(build_path), 'buildReceiptSHA256': args.build_receipt_sha256}
    # ALL sources/toolchain/artifacts are read and hashed before the first control output write.
    fitter = producer.FastFitter(binding, output / 'batches', pipeline.process_memory, codec)
    np = codec.np
    requests = []
    for index in range(256):
        role = 'colour' if index % 2 == 0 else 'mask'
        source = np.empty((4, 4, 4), dtype=np.uint8)
        for y in range(4):
            for x in range(4):
                source[y, x] = [(index + 11 * x + 17 * y) % 256, (7 * index + x + 5 * y) % 256,
                                (13 * x + 3 * y) % 256, (19 * index + 23 * x + 37 * y) % 256]
        alpha = np.asarray([(index + 29 * i) % 256 for i in range(16)], dtype=np.uint8).reshape(4, 4)
        requests.append({'id': 'manufactured-' + str(index).zfill(3), 'role': role,
                         'originalRGBANativeHex': source.tobytes().hex(),
                         'pairedOriginalAlphaNativeHex': alpha.tobytes().hex() if role == 'mask' else None,
                         'budget': producer.BUDGETS[0]})
    output.mkdir(parents=True, exist_ok=False)
    before = {**sources, **fitter.files}
    producer.write_json(output / 'ALL_INPUTS_BEFORE.json', before)
    start = time.monotonic()
    try:
        first = engine.response_contract(requests, fitter.fit_batch(requests))
        second = engine.response_contract(requests, fitter.fit_batch(requests))
        producer.require([r['options'] for r in first] == [r['options'] for r in second], 'Actual fresh-process candidate determinism failed')
        checks = 0
        import struct
        import io
        header = bytearray(148)
        header[:4] = b'DDS '
        for offset, value in ((4, 124), (8, 0x81007), (12, 4), (16, 4), (20, 16), (24, 1),
                              (76, 32), (80, 4), (108, 0x1000), (128, 98), (132, 3), (140, 1), (144, 1)):
            struct.pack_into('<I', header, offset, value)
        header[84:88] = b'DX10'
        for row in first:
            for option in row['options']:
                body = bytes.fromhex(option['payloadHex'])
                with selector.Image.open(io.BytesIO(bytes(header) + body)) as image:
                    decoded = np.asarray(image.convert('RGBA')).copy()
                producer.require(np.array_equal(decoded, codec.decode(body)), 'Actual fitter independent tiny Pillow parity failed')
                checks += 1
        # Real-output corruption refusals, not invented worker fields.
        raw_path = output / 'batches/batch-000000/output.jsonl'
        raw_rows = [producer.parse(line) for line in raw_path.read_text(encoding='utf-8').splitlines()]
        input_sha = producer.sha(output / 'batches/batch-000000/input.jsonl')
        mutations = [raw_rows[:-1], copy.deepcopy(raw_rows), copy.deepcopy(raw_rows), copy.deepcopy(raw_rows)]
        mutations[1][0]['binarySHA256'] = '0' * 64
        mutations[2][0]['jitPolicy'] = '1'
        mutations[3][-1]['binarySHA256'] = '0' * 64
        for rows in mutations:
            try:
                producer.fast_result_contract(requests, rows, input_sha, binding['binarySHA256'], binding['runtimeVersion'], codec)
            except (ValueError, KeyError):
                checks += 1
            else:
                raise ValueError('Actual worker footer/binary/JIT corruption was accepted')
        fitter.boundary(complete=True)
        for path, expected in before.items():
            producer.check(path, expected)
        producer.require(selector.dependency_inventory() == dependencies, 'Control decoder dependency churn')
        after = {path: producer.sha(path) for path in before}
        producer.write_json(output / 'ALL_INPUTS_AFTER.json', after)
        receipt = {'schema': 'troop_dds_corpus_actual_fitter_adapter_controls/1', 'passed': True,
                   'manufacturedRecordsPerBatch': 256, 'freshProcesses': 2, 'checks': checks,
                   'candidateContentDeterministic': True, 'binarySHA256': binding['binarySHA256'],
                   'buildReceiptSHA256': args.build_receipt_sha256, 'allInputsReadBeforeFirstWrite': True,
                   'allInputsBeforeAfterStable': before == after, 'decoderDependencies': dependencies,
                   'elapsedSecondsIncludingClosure': time.monotonic() - start,
                   'inputInventoryBeforeSHA256': producer.sha(output / 'ALL_INPUTS_BEFORE.json'),
                   'inputInventoryAfterSHA256': producer.sha(output / 'ALL_INPUTS_AFTER.json'),
                   'realTroopPagesRead': False, 'gpuEncoderInvoked': False, 'realPageDDSAssembled': False,
                   'fullPageOrCorpusQuality': 'UNMEASURED'}
        producer.write_json(output / 'receipt.json', receipt)
        print(json.dumps({k: receipt[k] for k in ('passed', 'manufacturedRecordsPerBatch', 'freshProcesses', 'checks', 'elapsedSecondsIncludingClosure')}))
        return 0
    except Exception as error:
        producer.write_json(output / 'RED.json', {'passed': False, 'error': str(error), 'actualWorkerProtocolPassed': False,
                                                'realTroopPagesRead': False, 'gpuEncoderInvoked': False})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-receipt', required=True, type=Path)
    parser.add_argument('--build-receipt-sha256', required=True)
    parser.add_argument('--out', required=True, type=Path)
    raise SystemExit(run(parser.parse_args()))
