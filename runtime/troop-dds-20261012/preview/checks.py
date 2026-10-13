"""Focused file-boundary, DDS orientation/padding, frame crop and display checks."""
import argparse
import copy
import json
from pathlib import Path
import struct
import sys

import contact_sheets as tool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deps')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if args.deps:
        sys.path.insert(0, str(Path(args.deps).resolve()))
    from PIL import Image
    checks = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    def rejects(name, operation):
        try:
            operation()
        except ValueError:
            checks.append(name)
        else:
            raise AssertionError('Did not reject: ' + name)

    contract = tool.read_json(Path(__file__).with_name('contracts.json'))
    tool.validate_action_contracts(contract)
    checks.append('selection ranges match pinned captured action operands/constants')
    prefix = contract['selectorOperands']['iconFrameSlotPrefix']
    check('captured cut begins at512', tool.icon_frame_slot(prefix, 0, 0, False) == 512)
    check('captured cut ends at1023', tool.icon_frame_slot(prefix, 63, 7, False) == 1023)
    check('captured active thrust begins at0', tool.icon_frame_slot(prefix, 0, 0, True) == 0)
    check('captured active thrust ends at447', tool.icon_frame_slot(prefix, 55, 7, True) == 447)
    wrong_icon = copy.deepcopy(contract)
    wrong_icon['selectorOperands']['iconFrameSlotPrefix'][2]['Operand'] = '0'
    rejects('cut/thrust label reversal is rejected', lambda: tool.validate_action_contracts(wrong_icon))
    wrong_branch = copy.deepcopy(contract)
    wrong_branch['selectorOperands']['iconFrameSlotPrefix'][1]['TargetOffset'] = 3
    rejects('captured selector branch mutation is rejected', lambda: tool.validate_action_contracts(wrong_branch))
    wrong_idle = copy.deepcopy(contract)
    ranged = next(r for r in wrong_idle['compiledConstants'] if r['Type'].endswith('SentinelRangedAnimation'))
    next(r for r in ranged['Constants'] if r['Field'] == 'RelaxedIdleFirst')['Value'] = 1752
    rejects('legacy Sentinel idle selection is rejected', lambda: tool.validate_action_contracts(wrong_idle))
    wrong_pattern = copy.deepcopy(contract)
    ranged = next(r for r in wrong_pattern['compiledConstants'] if r['Type'].endswith('SentinelRangedAnimation'))
    next(r for r in ranged['Constants'] if r['Field'] == 'PatternStride')['Value'] = 2048
    rejects('legacy Sentinel pattern stride is rejected', lambda: tool.validate_action_contracts(wrong_pattern))

    # Explicit four BC3 blocks; independent known colors verify the software
    # decoder and vertical convention. No PNG encoder or atlas converter is used.
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise ValueError('Refusing to overwrite prior checks receipt')
    root = out.parent / (out.stem + '-retained-fixture')
    root.mkdir(exist_ok=False)
    if root.is_dir():
        dds = root / 'quadrants.dds'
        header = bytearray(128)
        header[:4] = b'DDS '
        struct.pack_into('<I', header, 4, 124)
        struct.pack_into('<I', header, 8, 0x81007)
        struct.pack_into('<II', header, 12, 8, 8)
        struct.pack_into('<I', header, 20, 64)
        struct.pack_into('<I', header, 28, 1)
        struct.pack_into('<II', header, 76, 32, 4)
        header[84:88] = b'DXT5'
        struct.pack_into('<I', header, 108, 0x1000)
        def block(colour):
            return bytes([255, 0]) + bytes(6) + struct.pack('<HHI', colour, 0, 0)
        dds.write_bytes(header + block(0xf800) + block(0x07e0) + block(0x001f) + block(0xffe0))
        row = {'width': 8, 'height': 8, 'logicalWidth': 8, 'logicalHeight': 5,
               'format': 'BC3_UNORM', 'payloadBytes': 64}
        logical = tool.logical_image(dds, row)
        check('DDS physical top padding removed after vertical flip', logical.size == (8, 5))
        for name, xy, rgba in [('logical top-left blue', (0, 0), (0, 0, 255, 255)),
                               ('logical top-right yellow', (7, 0), (255, 255, 0, 255)),
                               ('logical bottom-left red', (0, 4), (255, 0, 0, 255)),
                               ('logical bottom-right green', (7, 4), (0, 255, 0, 255))]:
            check(name, logical.getpixel(xy) == rgba)
        right_cropped = tool.logical_image(dds, dict(row, logicalWidth=5))
        check('right physical padding removed without shifting left origin',
              right_cropped.size == (5, 5) and right_cropped.getpixel((0, 4)) == (255, 0, 0, 255)
              and right_cropped.getpixel((4, 4)) == (0, 255, 0, 255))
        right_cropped.close()
        frame = {'id': 'test', 'rect': [0, 0, 2, 1]}
        crop = logical.crop(tool.crop_box(frame, 8, 5))
        check('TSV bottom-left rect reaches canonical bottom row', crop.getpixel((0, 0)) == (255, 0, 0, 255))
        frame['rect'] = [0, 4, 2, 1]
        crop = logical.crop(tool.crop_box(frame, 8, 5))
        check('TSV top rect reaches canonical logical top row', crop.getpixel((0, 0)) == (0, 0, 255, 255))
        rejects('wrong logical crop outside source', lambda: tool.crop_box({'id': 'bad', 'rect': [0, 5, 1, 1]}, 8, 5))
        rejects('negative frame coordinates', lambda: tool.crop_box({'id': 'bad', 'rect': [-1, 0, 1, 1]}, 8, 5))
        rejects('zero frame area', lambda: tool.crop_box({'id': 'bad', 'rect': [0, 0, 0, 1]}, 8, 5))
        rejects('declared DDS format differs', lambda: tool.dds_header(dds, dict(row, format='BC7_UNORM')))
        rejects('physical dimensions differ', lambda: tool.dds_header(dds, dict(row, width=4)))
        rejects('logical padding exceeds physical', lambda: tool.dds_header(dds, dict(row, logicalHeight=9)))
        truncated = root / 'truncated.dds'
        truncated.write_bytes(dds.read_bytes()[:-1])
        rejects('truncated DDS payload', lambda: tool.dds_header(truncated, row))
        rejects('path traversal', lambda: tool.within(root, '../outside.png'))
        rejects('absolute input path', lambda: tool.within(root, root.as_posix()))
        rejects('Windows drive relative path', lambda: tool.within(root, 'C:outside.png'))
        rejects('Windows alternate data stream', lambda: tool.within(root, 'page.png:stream'))
        rejects('backslash path ambiguity', lambda: tool.within(root, 'foo\\bar.png'))
        mapping = root / 'map.json'
        mapping.write_text(json.dumps({'schema': 'troop_dds_conversion/1', 'complete': False}))
        rejects('partial conversion mapping', lambda: tool.load_mapping(mapping))
        mapping.write_text(json.dumps({'schema': 'troop_dds_conversion/1', 'complete': True,
                                      'quality': {'passed': False}, 'companionQuality': {'passed': True}}))
        rejects('failed fidelity mapping', lambda: tool.load_mapping(mapping))
        # A tall source must remain exact size. The display allocates rather than
        # shrinking to an arbitrary preview cell height.
        image = Image.new('RGBA', (37, 230), (100, 150, 200, 255))
        image.putpixel((0, 0), (100, 150, 200, 0))
        mask = Image.new('RGBA', image.size, (128, 0, 0, 255))
        frame = {'id': 'test', 'unit': 'Hoplite', 'purpose': 'test', 'action': 'test', 'bank': 'test',
                 'slot': 0, 'alternate': 0, 'page': 0, 'facingIndex': 0, 'rect': [0, 0, 37, 230]}
        pixels = {'colour': (image, image.copy()), 'mask': (mask, mask.copy())}
        plain = tool.plain_row(frame, pixels)
        check('tall frame receives full 2x height', plain.height >= 460 + 68)
        check('transparent pixel composites over light matte', plain.getpixel((12 + (132 - 37) // 2, 68)) == (235, 235, 235))
        check('transparent pixel composites over dark matte', plain.getpixel((300 + (132 - 37) // 2, 68)) == (28, 28, 28))
        # First 1x sprite starts at the centered column offset; exact color preserved.
        check('native pixel scale and color unchanged', plain.getpixel((13 + (132 - 37) // 2, 68)) == (100, 150, 200))
        check('nearest zoom preserves two-pixel runs', plain.getpixel((619, 68)) == plain.getpixel((620, 68)) == (100, 150, 200))
        check('nearest 2x dimensions independent of source height', plain.size == (876, 554))
        proxy = tool.proxy_row(frame, pixels)
        check('eight palette proxy is bounded', proxy.width <= 4096 and proxy.height <= 4096)
        sheets = tool.save_sheets('test', [(frame, 'plain', plain), (frame, 'proxy', proxy)], root)
        check('sheet receipt binds output bytes', all(tool.sha(root / s['path']) == s['sha256'] for s in sheets))
        check('all output sheets stay bounded', all(s['dimensions'][0] <= 4096 and s['dimensions'][1] <= 4096 for s in sheets))
        logical.close()
    report = {'schema': 'troop_dds_preview_checks/1', 'passed': True, 'count': len(checks), 'checks': checks,
              'scriptSHA256': tool.sha(Path(__file__)), 'contactToolSHA256': tool.sha(Path(tool.__file__)),
              'boundary': 'Known synthetic BC3 decoder/crop and input/display controls only; no candidate fidelity or game acceptance.'}
    tool.write_json(out, report)
    print('PASS', len(checks), 'focused preview checks')


if __name__ == '__main__':
    main()
