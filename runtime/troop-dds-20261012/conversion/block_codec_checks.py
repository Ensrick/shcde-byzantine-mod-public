"""Manufactured exact BC7 Mode4/5 pack/decode and bounded-fit controls.

No captured page is assembled. Pillow is an independent decoder. Fitting one
manufactured block establishes neither frame fidelity nor exhaustive search.
"""
import sys
sys.dont_write_bytecode = True
import os
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
import argparse
import importlib.util
import io
import json
from pathlib import Path
import struct


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def controls(codec, np, Image):
    assertions = []
    def check(condition, name):
        if not condition:
            raise AssertionError(name)
        assertions.append(name)
    def refuses(callback, name):
        try:
            callback()
        except (ValueError, TypeError):
            assertions.append(name)
        else:
            raise AssertionError(name)
    def pillow(payload):
        values = [124, 0xA1007, 4, 4, 16, 1, 1] + [0] * 11
        values += [32, 4, int.from_bytes(b'DX10', 'little'), 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0]
        data = b'DDS ' + struct.pack('<31I', *values) + struct.pack('<5I', 98, 3, 0, 1, 1) + payload
        with Image.open(io.BytesIO(data)) as image:
            return np.asarray(image.convert('RGBA')).copy()
    packed = corruptions = 0
    for mode in (4, 5):
        for rotation in range(4):
            for selector in ((0, 1) if mode == 4 else (0,)):
                cb, ab = (5, 6) if mode == 4 else (7, 8)
                vb, sb = ((2, 3) if selector == 0 else (3, 2)) if mode == 4 else (2, 2)
                v = np.array([[7, 12, 21], [26, 3, 18]]) if mode == 4 else np.array([[33, 44, 65], [97, 121, 7]])
                s = np.array([[3], [47]]) if mode == 4 else np.array([[43], [223]])
                for anchors in range(4):
                    vi = np.array([(i * 3 + i // 4) % (1 << vb) for i in range(16)])
                    si = np.array([(i + i // 3) % (1 << sb) for i in range(16)])
                    vi[0] = (1 << (vb - 1)) if anchors & 1 else 0
                    si[0] = (1 << (sb - 1)) if anchors & 2 else 0
                    def expected_palette(q, bits, indices, ib):
                        expanded = (q << (8 - bits)) | (q >> (2 * bits - 8))
                        weights = [0, 21, 43, 64] if ib == 2 else [0, 9, 18, 27, 37, 46, 55, 64]
                        return np.array([((64 - weights[i]) * expanded[0] + weights[i] * expanded[1] + 32) >> 6 for i in indices])
                    expected = np.column_stack((expected_palette(v, cb, vi, vb), expected_palette(s, ab, si, sb)))
                    if rotation:
                        expected[:, [rotation - 1, 3]] = expected[:, [3, rotation - 1]]
                    expected = expected.astype(np.uint8).reshape(4, 4, 4)
                    payload = codec.pack(mode, rotation, selector, v, s, vi, si)
                    label = f'{mode}/{rotation}/{selector}/anchors{anchors}'
                    check(np.array_equal(codec.decode(payload), expected), 'owned parity ' + label)
                    check(np.array_equal(pillow(payload), expected), 'independent Pillow parity ' + label)
                    packed += 1
                    for bit in ((7, 8, 50, 81) if mode == 4 else (8, 66, 97)):
                        changed = (int.from_bytes(payload, 'little') ^ (1 << bit)).to_bytes(16, 'little')
                        check(not np.array_equal(pillow(changed), expected), 'payload corruption ' + label + f'/bit{bit}')
                        corruptions += 1
    check(codec.hard_alpha(np.array([0]), np.array([64]))['passed'], 'inclusive raw alpha64')
    check(not codec.hard_alpha(np.array([0]), np.array([65]))['passed'], 'raw alpha65 refused')
    check(not codec.hard_alpha(np.array([224]), np.array([159]))['passed'], 'opaque erase refused')
    check(codec.hard_alpha(np.array([127]), np.array([128]))['alpha128ClassificationChanges'] == 1, 'coverage change reported')
    for value in (0, 33, 1.5, True):
        refuses(lambda v=value: codec.encode_candidates(np.zeros((4, 4, 4), dtype=np.uint8), starts=v), 'invalid starts ' + str(value))
        refuses(lambda v=value: codec.encode_candidates(np.zeros((4, 4, 4), dtype=np.uint8), iterations=v), 'invalid iterations ' + str(value))
    for value in (np.zeros((3, 4, 4)), np.full((4, 4, 4), 256), np.full((4, 4, 4), -.1)):
        refuses(lambda v=value: codec.encode_candidates(v), 'invalid exact source shape/value')
    source = np.zeros((4, 4, 4), dtype=np.uint8)
    source[:, :, 0] = np.arange(16, dtype=np.uint8).reshape(4, 4) * 13
    source[:, :, 1] = source[::-1, :, 0]
    source[:, :, 3] = 255
    alpha = np.array([[0, 255, 32, 224], [128, 0, 255, 64], [255, 128, 0, 16], [32, 255, 192, 0]], dtype=np.uint8)
    refuses(lambda: codec.encode_candidates(source, role='mask'), 'missing paired original alpha refused')
    refuses(lambda: codec.encode_candidates(source, role='invalid'), 'invalid role refused')
    refuses(lambda: codec.encode_candidates(source, configurations=[(6, 0, 0)]), 'unsupported configuration refused')
    refuses(lambda: codec.decode(b'\x00' * 16), 'reserved payload refused')
    refuses(lambda: codec.decode(b'\x20' * 15), 'wrong payload length refused')
    first = codec.encode_candidates(source, role='mask', colour_alpha_4x4=alpha, starts=1, iterations=1)
    second = codec.encode_candidates(source, role='mask', colour_alpha_4x4=alpha, starts=1, iterations=1)
    check([r['payload'] for r in first] == [r['payload'] for r in second], 'bounded manufactured fitting repeat deterministic')
    check({(r['mode'], r['rotation'], r['indexSelector']) for r in first}
          == {(4, r, s) for r in range(4) for s in (0, 1)} | {(5, r, 0) for r in range(4)}, 'all12 fitting configurations covered')
    for row in first:
        check(np.array_equal(pillow(row['payload']), row['decodedPixels']), 'fitted payload independent Pillow parity')
    check(sys.dont_write_bytecode, 'bytecode disabled before decoder imports')
    return {'passed': True, 'checks': len(assertions), 'packedCases': packed,
            'corruptionControls': corruptions, 'contracts': assertions,
            'limitations': 'Manufactured exact blocks; no captured page, GPU/shader/live acceptance or exhaustive-search proof.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector-source', type=Path, required=True)
    parser.add_argument('--codec-source', type=Path, required=True)
    parser.add_argument('--codec-sha256', required=True)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    repair = load(Path(__file__).with_name('block_repair.py'), 'repair_control_util')
    repair.matched(args.selector_source, repair.SELECTOR_SHA)
    repair.matched(args.codec_source, args.codec_sha256)
    paths = [repair.lexical(args.selector_source), repair.lexical(args.codec_source),
             repair.lexical(__file__), repair.lexical(repair.__file__)]
    out = repair.output_path(args.root, args.out, paths)
    before = {str(p): repair.sha(p) for p in paths}
    b = load(paths[0], 'selector_control_util')
    dependencies = b.dependency_inventory()
    codec = load(paths[1], 'controlled_owned_codec')
    report = controls(codec, b.np, b.Image)
    for p, value in before.items():
        repair.matched(p, value)
    repair.require(b.dependency_inventory() == dependencies, 'Control dependency inventory changed')
    report.update({'schema': 'troop_dds_owned_codec_controls/1', 'bindingsBefore': before,
                   'bindingsAfter': {p: repair.sha(p) for p in before}, 'sourceInputsBeforeAfterStable': True,
                   'dependenciesBefore': dependencies, 'dependenciesAfter': dependencies})
    repair.output_path(args.root, out, paths).mkdir(parents=True, exist_ok=False)
    (out / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('passed', 'checks', 'packedCases', 'corruptionControls')}))


if __name__ == '__main__':
    main()
