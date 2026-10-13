"""Bounded, hash-bound PNG/DDS frame comparisons; no Unity or game execution."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import sys


BASELINE_SHA = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
ROSTER = {'Hoplite', 'Sentinel', 'Vanguard', 'BorderRider', 'Varangian',
          'IconBearer', 'FireSiphoner', 'Cataphract', 'Lord'}
PALETTE = {'red': (.800, .109, .219), 'blue': (.058, .572, .831),
           'orange': (.945, .478, .121), 'yellow': (1., .823, .137),
           'purple': (.654, .156, .764), 'black': (.435, .435, .435),
           'light blue': (.274, .992, .984), 'green': (.301, .831, .129)}
HEADER = ['slot', 'alt', 'page', 'x', 'y', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu']
HERALDRY = 'BepInEx/plugins/ByzantineTeamHeraldry'
MAX_SHEET = (4096, 4096)
MAX_SELECTION = 700


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def within(root, relative):
    relative = str(relative)
    if ('\\' in relative or ':' in relative or PurePosixPath(relative).is_absolute()
            or Path(relative).is_absolute() or '..' in PurePosixPath(relative).parts):
        raise ValueError('Invalid relative input path: ' + relative)
    result = (root / relative).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError('Input escapes declared root: ' + relative)
    return result


class Baseline:
    def __init__(self, root):
        self.root = root.resolve()
        self.art = self.root / 'art'
        index_path = self.root / 'index.json'
        if sha(index_path) != BASELINE_SHA:
            raise ValueError('Baseline index is not the exact frozen capture')
        index = read_json(index_path)
        if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
            raise ValueError('Incomplete baseline')
        self.records = {}
        self.verified = {}
        for row in index['records']:
            if not row['copy'].startswith('art/'):
                continue
            path = row['copy'][4:]
            if (path != row['source'] or path in self.records or not row['stableDuringCopy']
                    or not row['copyMatchesSource'] or row['sourceSha256Before'] != row['sha256']
                    or row['sourceSha256After'] != row['sha256']):
                raise ValueError('Unstable or ambiguous captured art')
            self.records[path] = row['sha256'].lower()

    def file(self, relative):
        if relative not in self.records:
            raise ValueError('Uncaptured input: ' + relative)
        path = within(self.art, relative)
        if relative not in self.verified:
            if sha(path) != self.records[relative]:
                raise ValueError('Captured bytes changed: ' + relative)
            self.verified[relative] = self.records[relative]
        return path

    def tsv(self, relative, header=False):
        with self.file(relative).open(encoding='utf-8-sig', newline='') as stream:
            if header:
                reader = csv.DictReader(stream, delimiter='\t')
                if reader.fieldnames != HEADER:
                    raise ValueError('Unexpected frame table header: ' + relative)
                return list(reader)
            return [row for row in csv.reader(stream, delimiter='\t') if row and not row[0].startswith('#')]


def bank(unit, carrier, provider='ByzantineUnits'):
    return 'BepInEx/plugins/' + provider + '/units/' + unit + '/' + carrier


def action_contracts():
    """Exact authored/carrier ranges; evidence and omissions live in contracts.json."""
    hop = lambda name: bank('Hoplite', name, 'ByzantinePreview')
    border = lambda name, layer: 'BepInEx/plugins/ByzantineBorderRiderActions/art/' + name + '/' + layer
    return {
        'Hoplite': [(hop('body_pikeman_alert'), 'standing: private alert', 0, 239),
                    (hop('body_pikeman'), 'walk', 0, 127),
                    (hop('body_pikeman_run'), 'run: private gait', 0, 127),
                    (hop('body_pikeman_attack'), 'attack: private kind 0 / pitch 0', 0, 255),
                    (hop('body_pikeman_ladder'), 'climb: private ladder', 0, 95)],
        'Sentinel': [(bank('Sentinel', 'body_archer'), name, first, last) for name, first, last in
                     [('standing: current dense relaxed', 49664, 50175), ('walk', 0, 127), ('run', 128, 255),
                      ('attack: dense chop', 28672, 29183), ('attack: dense arrow release, level', 43472, 44023),
                      ('climb', 888, 983)]],
        'Vanguard': [(bank('Vanguard', 'body_skirmisher'), name, first, last) for name, first, last in
                     [('standing: alert, javelin', 984, 1111), ('walk, javelin', 0, 127),
                      ('run, javelin', 256, 383), ('attack: melee thrust', 512, 639), ('climb', 888, 983)]],
        'Varangian': [(bank('Varangian/danish_axe', 'body_swordsman'), name, first, last)
                      for name, first, last in [('standing: idle', 128, 223), ('walk', 0, 127),
                                                ('attack: melee chop', 224, 319)]],
        'FireSiphoner': [(bank('FireSiphoner', 'body_arab_grenadier'), name, first, last)
                         for name, first, last in [('standing: ready', 1256, 1511), ('walk', 0, 127),
                                                   ('run: private gait', 2216, 2343),
                                                   ('attack: melee', 128, 383), ('attack: throw', 384, 639)]],
        'IconBearer': [(bank('IconBearer', 'body_bedouin_healer'), 'standing: idle', 640, 895),
                       (bank('IconBearer', 'body_bedouin_healer'), 'walk', 0, 127),
                       (bank('IconBearer', 'body_bedouin_healer'), 'run', 1472, 1599),
                       ('BepInEx/plugins/ByzantineIconBearerController/attacks', 'attack: cut', 512, 1023),
                       ('BepInEx/plugins/ByzantineIconBearerController/attacks', 'attack: thrust, active phases', 0, 447)],
        'Cataphract': [(bank('Cataphract', 'body_knight'), name, first, last) for name, first, last in
                       [('standing: mace family', 384, 479), ('walk: mace family', 0, 127),
                        ('run: gallop, mace family', 128, 255), ('attack: mace family', 576, 719),
                        ('standing: lance family', 1104, 1199), ('walk: lance family', 720, 847),
                        ('run: gallop, lance family', 848, 975), ('attack: lance family', 1296, 1439)]],
        'Lord': [(bank('Lord', 'body_lord', 'ByzantinePreview'), name, first, last)
                 for name, first, last in [('standing: keep-door guard pose', 168, 175),
                                          ('walk: sheathed', 0, 127), ('walk: armed', 128, 255),
                                          ('attack: melee', 640, 1199)]],
        'BorderRider': [(border(action, layer), label + ', ' + layer + ' layer', 0, last)
                        for action, label, last in [('spear_attentive', 'standing: private attentive', 511),
                                                    ('riding', 'movement: private riding', 255),
                                                    ('medium', 'attack: private medium thrust', 319),
                                                    ('standing_aim_0', 'attack: standing shot, relative aim 0', 255)]
                        for layer in ('lower', 'upper')]
    }


def icon_frame_slot(instructions, phase, facing, thrust):
    """Evaluate only the captured pure arithmetic prefix, never CLR/game code."""
    by_offset = {row['Offset']: i for i, row in enumerate(instructions)}
    stack, i = [], 0
    for _ in range(32):
        row = instructions[i]
        opcode = row['OpCode']
        if opcode.startswith('ldarg.'):
            argument = int(opcode.split('.')[-1])
            stack.append({1: phase, 2: facing, 3: thrust}[argument])
        elif opcode in ('ldc.i4', 'ldc.i4.s'):
            stack.append(int(row['Operand']))
        elif opcode.startswith('ldc.i4.'):
            stack.append(int(opcode.split('.')[-1]))
        elif opcode == 'brtrue.s':
            if stack.pop():
                i = by_offset[row['TargetOffset']]
                continue
        elif opcode == 'br.s':
            i = by_offset[row['TargetOffset']]
            continue
        elif opcode in ('mul', 'add'):
            right, left = stack.pop(), stack.pop()
            stack.append(left * right if opcode == 'mul' else left + right)
        elif opcode == 'stloc.0':
            if len(stack) != 1:
                raise ValueError('Captured Icon slot prefix has invalid stack')
            return stack.pop()
        else:
            raise ValueError('Unexpected instruction in captured Icon frame selector')
        i += 1
    raise ValueError('Unbounded captured Icon selector prefix')


def validate_action_contracts(contract):
    if contract['baselineIndexSHA256'] != BASELINE_SHA:
        raise ValueError('Action metadata belongs to a different baseline')
    types = {r['Type']: r for r in contract['compiledConstants']}
    def constants(name):
        return {r['Field']: r['Value'] for r in types[name]['Constants']}
    icon = constants('ByzantineIconBearer.IconBearerRule')
    prefix = contract['selectorOperands']['iconFrameSlotPrefix']
    cut = (icon_frame_slot(prefix, 0, 0, False), icon_frame_slot(prefix, icon['CutPhases'] - 1, 7, False))
    thrust = (icon_frame_slot(prefix, 0, 0, True), icon_frame_slot(prefix, icon['ThrustPhases'] - 1, 7, True))
    selected = {action: (first, last) for _, action, first, last in action_contracts()['IconBearer']}
    if cut != selected['attack: cut'] or thrust != selected['attack: thrust, active phases']:
        raise ValueError('Preview Icon labels/ranges disagree with captured Frame selector')
    ranged = constants('ByzantineUnits.SentinelRangedAnimation')
    sentinel = {action: (first, last) for _, action, first, last in action_contracts()['Sentinel']}
    idle = (ranged['RelaxedIdleFirst'], ranged['RelaxedIdleFirst'] + ranged['IdlePhases'] * 8 - 1)
    arrow = (ranged['First'] + 464, ranged['First'] + 464 + ranged['ReleaseUpdates'] * 8 - 1)
    if (sentinel['standing: current dense relaxed'] != idle or ranged['PatternStride'] != 8192
            or sentinel['attack: dense arrow release, level'] != arrow
            or not {464, 69}.issubset(set(contract['selectorOperands']['sentinelRangedInt32Operands']))):
        raise ValueError('Preview Sentinel range disagrees with captured current dense selector')


def make_selection(baseline):
    validate_action_contracts(read_json(Path(__file__).with_name('contracts.json')))
    frames, tables = [], {}

    def table_rows(path):
        if path not in tables:
            rows = baseline.tsv(path, header=True)
            parsed = {}
            for row in rows:
                key = (int(row['slot']), int(row['alt']))
                if key in parsed or key[1] not in (0, 1):
                    raise ValueError('Duplicate/invalid frame: ' + path)
                parsed[key] = row
            tables[path] = parsed
        return tables[path]

    def add(unit, path, action, first, last, facing, purpose, alternate=0, explicit_slot=None):
        # Most reviewed banks use phase*8+facing relative to their documented first.
        phases = (last - first + 1) // 8
        if phases < 1 or (last - first + 1) % 8:
            raise ValueError('Contract is not a complete eight-facing block')
        phase = phases // 2
        slot = first + phase * 8 + facing if explicit_slot is None else explicit_slot
        row = table_rows(path + '/frames.tsv').get((slot, alternate))
        if row is None or not first <= slot <= last:
            raise ValueError('Contract frame absent: ' + path + ' slot ' + str(slot))
        page = int(row['page'])
        frames.append({'unit': unit, 'purpose': purpose, 'action': action, 'bank': path,
                       'slot': slot, 'alternate': alternate, 'facingIndex': facing,
                       'phaseWithinDeclaredRange': (slot - first) // 8,
                       'declaredRange': [first, last], 'table': path + '/frames.tsv',
                       'tableSHA256': baseline.records[path + '/frames.tsv'],
                       'colour': path + '/page' + str(page) + '.png',
                       'mask': path + '/page' + str(page) + '_m.png', 'page': page,
                       'rect': [int(row[k]) for k in ('x', 'y', 'w', 'h')],
                       'pivot': [float(row['pivot_x']), float(row['pivot_y'])], 'ppu': float(row['ppu'])})

    for unit, contracts in action_contracts().items():
        for index, (path, action, first, last) in enumerate(contracts):
            for facing in range(8) if index == 0 else (0, 3, 6):
                add(unit, path, action, first, last, facing, 'core-action')
            if action.startswith('walk'):
                slot = first + ((last - first + 1) // 16) * 8 + 3
                if (slot, 1) in table_rows(path + '/frames.tsv'):
                    add(unit, path, action + ': alternate interpolation frame', first, last, 3,
                        'alternate-frame', alternate=1, explicit_slot=slot)

    # One facing from every installed shield/beard, loadout, gold and coat bank.
    banks = sorted({str(PurePosixPath(p).parent) for p in baseline.records if p.endswith('/frames.tsv')})
    for path in banks:
        if '/units/Hoplite/variants/' in path and path.endswith('/body_pikeman_alert'):
            add('Hoplite', path, 'standing: shield/beard appearance ' + PurePosixPath(path).parent.name,
                0, 239, 3, 'appearance-variant')
        elif '/units/Vanguard/shields/' in path and path.endswith('/body_skirmisher'):
            add('Vanguard', path, 'standing: shield ' + path.split('/shields/')[1].rsplit('/', 1)[0],
                984, 1111, 3, 'appearance-variant')
        elif '/units/Cataphract/' in path and '/coats/' in path and path.endswith('/body_knight'):
            add('Cataphract', path, 'standing: ' + path.split('/Cataphract/')[1].rsplit('/', 1)[0],
                384, 479, 3, 'appearance-variant')
        elif '/units/BorderRider/coats/' in path and path.endswith('/body_horse_archer'):
            add('BorderRider', path, 'standing: coat ' + PurePosixPath(path).parent.name,
                1200, 1455, 3, 'appearance-variant')
        elif '/units/Varangian/' in path and path.endswith('/body_swordsman'):
            add('Varangian', path, 'standing: loadout ' + PurePosixPath(path).parent.name,
                128, 223, 3, 'appearance-variant')
    for pattern in range(7):
        add('Sentinel', bank('Sentinel', 'body_archer'), 'standing: saved pattern ' + str(pattern),
            49664 + pattern * 8192, 50175 + pattern * 8192, 3, 'appearance-variant')

    pages_path, pairs_path, standing_path = (HERALDRY + '/' + name for name in
                                            ('standing-pages.tsv', 'pairs.tsv', 'standing-frames.tsv'))
    pages = baseline.tsv(pages_path)
    pairs = baseline.tsv(pairs_path)
    standing = baseline.tsv(standing_path)
    pair_by_hash = {}
    for row in pairs:
        key = row[0].lower()
        if key in pair_by_hash:
            raise ValueError('Ambiguous white registry identity')
        pair_by_hash[key] = row
    standing_by_id = defaultdict(dict)
    for row in standing:
        facing = int(row[1])
        if facing in standing_by_id[row[0]]:
            raise ValueError('Duplicate standing facing')
        standing_by_id[row[0]][facing] = row
    if len(pages) != 111 or len(pairs) != 111 or len(standing) != 888:
        raise ValueError('Standing companion registry census changed')
    for index, page in enumerate(pages):
        key, normal, normal_sha, mask, mask_sha = page
        facing = index % 8
        if set(standing_by_id[key]) != set(range(8)):
            raise ValueError('Standing page lacks eight facings')
        pose = standing_by_id[key][facing]
        pair = pair_by_hash.get(normal_sha.lower())
        if pair is None:
            raise ValueError('Standing normal page has no white companion')
        for path, expected in ((normal, normal_sha), (mask, mask_sha), (pair[1], pair[2])):
            if baseline.records.get(HERALDRY + '/' + path) != expected.lower():
                raise ValueError('Standing registry source binding differs')
        unit = key.split('__')[0]
        if unit not in ROSTER:
            raise ValueError('Unknown standing unit')
        for role, colour in (('normal', normal), ('white', pair[1])):
            frames.append({'unit': unit, 'purpose': 'heraldry-' + role, 'action': 'standing companion: ' + key,
                           'bank': HERALDRY, 'standingPage': key, 'slot': None, 'alternate': 0,
                           'facingIndex': facing, 'phaseWithinDeclaredRange': None,
                           'table': standing_path, 'tableSHA256': baseline.records[standing_path],
                           'registryBindings': {p: baseline.records[p] for p in (pages_path, pairs_path)},
                           'colour': HERALDRY + '/' + colour, 'mask': HERALDRY + '/' + mask,
                           'page': key, 'rect': [int(v) for v in pose[2:6]],
                           'pivot': [float(v) for v in pose[6:8]], 'ppu': None})
    if len(frames) > MAX_SELECTION or {r['unit'] for r in frames} != ROSTER:
        raise ValueError('Unbounded or incomplete selection')
    for index, frame in enumerate(frames):
        frame['id'] = 'F' + str(index + 1).zfill(4)
    counts = {unit: {purpose: sum(r['unit'] == unit and r['purpose'] == purpose for r in frames)
                     for purpose in sorted({r['purpose'] for r in frames})} for unit in sorted(ROSTER)}
    return {'schema': 'troop_dds_comparison_selection/1', 'baselineIndexSHA256': BASELINE_SHA,
            'selectionScriptSHA256': sha(__file__), 'contractsSHA256': sha(Path(__file__).with_name('contracts.json')),
            'facingBoundary': 'Numeric facing indices only; no guessed compass labels.',
            'counts': counts, 'frames': frames, 'verifiedMetadata': baseline.verified}


def load_mapping(path):
    plan = read_json(path)
    if (plan.get('schema') != 'troop_dds_conversion/1' or plan.get('complete') is not True
            or plan.get('quality', {}).get('passed') is not True
            or plan.get('companionQuality', {}).get('passed') is not True):
        raise ValueError('Only the final complete passing mapping may be previewed')
    rows = {row['source']: row for row in plan['files']}
    if len(rows) != 983 or len(rows) != len(plan['files']):
        raise ValueError('Final mapping does not contain exactly 983 unique source pages')
    if plan.get('designScope', {}).get('baselineIndexSha256') != BASELINE_SHA:
        raise ValueError('Mapping is not bound to this frozen baseline')
    return plan, rows


def dds_header(path, row):
    with path.open('rb') as stream:
        data = stream.read(148)
    if len(data) < 128 or data[:4] != b'DDS ' or struct.unpack_from('<I', data, 4)[0] != 124:
        raise ValueError('Invalid DDS header')
    height, width = struct.unpack_from('<II', data, 12)
    if (width, height) != (row['width'], row['height']) or width % 4 or height % 4:
        raise ValueError('DDS physical dimensions differ')
    if struct.unpack_from('<I', data, 28)[0] not in (0, 1) or struct.unpack_from('<I', data, 76)[0] != 32:
        raise ValueError('DDS is not a single mip with a valid pixel format')
    if struct.unpack_from('<I', data, 112)[0] or struct.unpack_from('<I', data, 24)[0] not in (0, 1):
        raise ValueError('DDS is an array/cube/volume')
    if data[84:88] == b'DX10':
        if len(data) != 148:
            raise ValueError('Truncated DX10 header')
        code, dimension, misc, array, alpha = struct.unpack_from('<IIIII', data, 128)
        if dimension != 3 or misc or array != 1 or code not in (71, 77, 98):
            raise ValueError('Unsupported DX10 image')
        format_name, block, offset = {71: ('BC1_UNORM', 8, 148), 77: ('BC3_UNORM', 16, 148),
                                      98: ('BC7_UNORM', 16, 148)}[code]
    elif data[84:88] in (b'DXT1', b'DXT5'):
        format_name, block, offset = ('BC1_UNORM', 8, 128) if data[84:88] == b'DXT1' else ('BC3_UNORM', 16, 128)
    else:
        raise ValueError('Unsupported DDS compression')
    payload = width // 4 * (height // 4) * block
    if (format_name != row['format'] or payload != row['payloadBytes']
            or path.stat().st_size != offset + payload
            or not 0 < row['logicalWidth'] <= width or not 0 < row['logicalHeight'] <= height):
        raise ValueError('DDS format, logical dimensions or exact payload differs from mapping')


def logical_image(path, row):
    from PIL import Image
    dds_header(path, row)
    with Image.open(path) as image:
        image.load()
        physical = image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    try:
        # Top-down canonical images remove right/top padding in Unity coordinates.
        return physical.crop((0, row['height'] - row['logicalHeight'], row['logicalWidth'], row['height']))
    finally:
        physical.close()


def crop_box(frame, width, height):
    x, y, w, h = frame['rect']
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
        raise ValueError('Frame is outside logical source dimensions: ' + frame['id'])
    top = height - y - h
    return x, top, x + w, top + h


def load_unit_pixels(unit_frames, baseline, candidate, rows, verified, preserved):
    from PIL import Image
    requests = defaultdict(list)
    for table in sorted({frame['table'] for frame in unit_frames}):
        if preserved.get(table, '').lower() != baseline.records[table] or sha(within(candidate, table)) != baseline.records[table]:
            raise ValueError('Candidate frame geometry changed: ' + table)
    for frame in unit_frames:
        for kind in ('colour', 'mask'):
            requests[frame[kind]].append((frame, kind))
    crops = {frame['id']: {} for frame in unit_frames}
    for relative, frame_requests in sorted(requests.items()):
        row = rows.get(relative)
        if row is None or row['oldSHA256'].lower() != baseline.records.get(relative):
            raise ValueError('Page is not bound to captured source: ' + relative)
        if any(kind == 'mask' and row['role'] != 'mask' or kind == 'colour' and row['role'] not in ('colour', 'white-companion')
               for _, kind in frame_requests):
            raise ValueError('Page role differs from selected color/mask identity')
        if row['target'] != str(PurePosixPath(relative).with_suffix('.dds')):
            raise ValueError('Candidate path differs from exact paired DDS target')
        source, target = baseline.file(relative), within(candidate, row['target'])
        if sha(target) != row['newSHA256'].lower():
            raise ValueError('DDS bytes differ from final mapping: ' + row['target'])
        before = (source.stat().st_size, source.stat().st_mtime_ns, target.stat().st_size, target.stat().st_mtime_ns)
        with Image.open(source) as image:
            original = image.convert('RGBA')
        if original.size != (row['logicalWidth'], row['logicalHeight']):
            raise ValueError('Source dimensions differ from logical mapping')
        decoded = logical_image(target, row)
        try:
            for frame, kind in frame_requests:
                box = crop_box(frame, *original.size)
                crops[frame['id']][kind] = (original.crop(box), decoded.crop(box))
        finally:
            original.close()
            decoded.close()
        after = (source.stat().st_size, source.stat().st_mtime_ns, target.stat().st_size, target.stat().st_mtime_ns)
        if before != after:
            raise ValueError('Contact-sheet input changed during decode')
        verified[relative] = {key: row[key] for key in ('source', 'target', 'oldSHA256', 'newSHA256',
                                                     'logicalWidth', 'logicalHeight', 'width', 'height',
                                                     'format', 'role', 'payloadBytes')}
    return crops


def caption(frame):
    identity = ('standing page ' + str(frame['standingPage'])) if frame.get('standingPage') else (
        'slot ' + str(frame['slot']) + ' alt ' + str(frame['alternate']) + ' page ' + str(frame['page']))
    return [frame['id'] + ' ' + frame['unit'] + ' | ' + frame['purpose'] + ' | ' + frame['action'],
            identity + ' | facing index ' + str(frame['facingIndex']) + ' | rect ' + str(frame['rect']),
            frame['bank'].removeprefix('BepInEx/plugins/')]


def plain_row(frame, pixels):
    from PIL import Image, ImageDraw
    pair = pixels['colour']
    w, h = pair[0].size
    panels = [(pair[0], 'PNG light 1x', 1, 235), (pair[1], 'DDS light 1x', 1, 235),
              (pair[0], 'PNG dark 1x', 1, 28), (pair[1], 'DDS dark 1x', 1, 28),
              (pair[0], 'PNG dark 2x nearest', 2, 28), (pair[1], 'DDS dark 2x nearest', 2, 28)]
    column_widths = [max(132, w * scale) for _, _, scale, _ in panels]
    result = Image.new('RGB', (sum(column_widths) + 7 * 12, 2 * h + 94), (60, 60, 60))
    draw = ImageDraw.Draw(result)
    for i, line in enumerate(caption(frame)):
        draw.text((8, 5 + i * 15), line, fill='white')
    x = 12
    for (image, label, scale, background), column_width in zip(panels, column_widths):
        canvas = Image.new('RGBA', (w * scale, h * scale), (background, background, background, 255))
        display = image if scale == 1 else image.resize(canvas.size, Image.Resampling.NEAREST)
        canvas.alpha_composite(display)
        result.paste(canvas.convert('RGB'), (x + (column_width - canvas.width) // 2, 68))
        draw.text((x, 50), label, fill='white')
        x += column_width + 12
    return result


def proxy_row(frame, pixels):
    import numpy as np
    from PIL import Image, ImageDraw
    w, h = pixels['colour'][0].size
    panel_width = max(150, 2 * w + 20)
    result = Image.new('RGB', (max(800, 4 * panel_width + 12), 2 * (h + 46) + 66), (60, 60, 60))
    draw = ImageDraw.Draw(result)
    draw.text((8, 5), frame['id'] + ': CPU team-palette proxy at 1x; NOT native shader rendering', fill='white')
    draw.text((8, 22), frame['action'] + ' | facing ' + str(frame['facingIndex']), fill='white')
    for i, (name, colour) in enumerate(PALETTE.items()):
        x, y = 8 + (i % 4) * panel_width, 46 + (i // 4) * (h + 46)
        draw.text((x, y), name + ': PNG / DDS', fill='white')
        for j, (image, mask) in enumerate(zip(pixels['colour'], pixels['mask'])):
            rgba = np.asarray(image).copy()
            weight = np.asarray(mask)[:, :, 0:1].astype(np.float32) / 255.
            rgba[:, :, :3] = np.clip(rgba[:, :, :3] * ((1 - weight) + weight * np.asarray(colour)), 0, 255).astype(np.uint8)
            background = Image.new('RGBA', (w, h), (235, 235, 235, 255))
            background.alpha_composite(Image.fromarray(rgba))
            result.paste(background.convert('RGB'), (x + j * (w + 8), y + 18))
    return result


def save_sheets(unit, rendered, out):
    from PIL import Image, ImageDraw
    sheets, batch, height = [], [], 54

    def flush():
        nonlocal batch, height
        if not batch:
            return
        width = max(r.width for _, _, r in batch)
        sheet = Image.new('RGB', (width, height), (40, 40, 40))
        ImageDraw.Draw(sheet).text((8, 10), unit + ' | PNG / software-decoded final DDS | 1x / 2x NEAREST | live rendering untested', fill='white')
        y, records = 54, []
        for frame, kind, row in batch:
            sheet.paste(row, (0, y))
            records.append({'frame': frame['id'], 'kind': kind, 'y': y, 'width': row.width, 'height': row.height})
            y += row.height + 6
            row.close()
        name = unit + '-' + str(len(sheets) + 1).zfill(2) + '.png'
        sheet.save(out / name)
        sheets.append({'unit': unit, 'path': name, 'sha256': sha(out / name), 'dimensions': list(sheet.size), 'rows': records})
        sheet.close()
        batch, height = [], 54

    for frame, kind, row in rendered:
        if row.width > MAX_SHEET[0] or row.height + 54 > MAX_SHEET[1]:
            raise ValueError('Frame cannot fit bounded sheet without forbidden downscaling')
        if height + row.height + 6 > MAX_SHEET[1]:
            flush()
        batch.append((frame, kind, row))
        height += row.height + 6
    flush()
    return sheets


def render(baseline_root, candidate, mapping_path, out):
    baseline = Baseline(baseline_root)
    selection = make_selection(baseline)
    plan, rows = load_mapping(mapping_path)
    mapping_sha = sha(mapping_path)
    # Metadata touched by selection is bound to both frozen source and final map.
    metadata = {r['source']: r for r in plan['metadata']}
    selected_metadata = {}
    for relative in (HERALDRY + '/' + name for name in ('pairs.tsv', 'standing-pages.tsv', 'standing-rules.tsv')):
        row = metadata.get(relative)
        if row is None or row['oldSHA256'].lower() != baseline.records[relative]:
            raise ValueError('Registry is absent from exact final mapping')
        baseline.file(relative)
        if sha(within(candidate, row['target'])) != row['newSHA256'].lower():
            raise ValueError('Candidate registry differs from final mapping')
        selected_metadata[relative] = row
    out.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'troop_dds_contact_sheets/2', 'status': 'OFFLINE_COMPARISON_ONLY',
              'mappingSHA256': mapping_sha, 'baselineIndexSHA256': BASELINE_SHA,
              'scriptSHA256': sha(__file__), 'contractsSHA256': selection['contractsSHA256'],
              'decoder': 'Pillow software BC1/BC3/BC7 decoder; DDS vertical flip then logical crop',
              'actualShaderExecuted': False, 'gameExecuted': False, 'appearanceAccepted': False,
              'pixelScale': {'plain': [1, 2], 'zoomResampling': 'NEAREST', 'downscaling': False},
              'proxy': {'palette': PALETTE, 'formula': 'RGB * ((1-maskR/255) + (maskR/255)*teamRGB); retain color alpha',
                        'boundary': 'Diagnostic CPU proxy only; no native shader formula, cutaway, lighting, gamma, sorting or renderer claim.'},
              'counts': selection['counts'], 'frames': selection['frames'],
              'inputs': {}, 'metadata': selected_metadata, 'sheets': []}
    from PIL import __version__ as pillow_version
    import numpy as np
    report['software'] = {'python': sys.version.split()[0], 'Pillow': pillow_version, 'numpy': np.__version__}
    for unit in sorted(ROSTER):
        unit_frames = [f for f in selection['frames'] if f['unit'] == unit]
        pixels = load_unit_pixels(unit_frames, baseline, candidate, rows, report['inputs'], plan['preserved'])
        for frame in unit_frames:
            frame['sourceHashes'] = {kind: rows[frame[kind]]['oldSHA256'] for kind in ('colour', 'mask')}
            frame['ddsHashes'] = {kind: rows[frame[kind]]['newSHA256'] for kind in ('colour', 'mask')}
        def rendered():
            for frame in unit_frames:
                yield frame, 'plain-RGBA', plain_row(frame, pixels[frame['id']])
            proxy_frames = [unit_frames[0]]
            whites = [f for f in unit_frames if f['purpose'] == 'heraldry-white']
            if whites:
                proxy_frames.append(whites[0])
            for frame in proxy_frames:
                yield frame, 'eight-palette-CPU-proxy', proxy_row(frame, pixels[frame['id']])
        report['sheets'].extend(save_sheets(unit, rendered(), out))
        for contents in pixels.values():
            for pair in contents.values():
                for image in pair:
                    image.close()
        print('PREVIEW', unit, len(unit_frames), 'exact frames', flush=True)
    if sha(mapping_path) != mapping_sha:
        raise ValueError('Final mapping changed while generating sheets')
    report['verifiedMetadata'] = baseline.verified
    write_json(out / 'selection.json', selection)
    write_json(out / 'report.json', report)
    write_index(out, report)
    return report


def write_index(out, report):
    lines = ['# Offline troop DDS compression comparison', '',
             'Exact final mapping SHA256: `' + report['mappingSHA256'] + '`.', '',
             'Each crop is shown at native 1x and nearest-neighbor 2x over light/dark backgrounds.',
             'Palette panels are labelled CPU proxies. No native shader or game was executed.',
             'This is representative compression review, not full animation or live acceptance.', '',
             'Exact frame/source/mask/table identities and all output hashes: [report.json](report.json).', '']
    for sheet in report['sheets']:
        lines += ['- [' + sheet['path'] + '](' + sheet['path'] + ')']
    (out / 'INDEX.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deps', help='Existing offline directory containing Pillow and numpy')
    parser.add_argument('--baseline', required=True, help='Immutable capture root containing index.json and art/')
    parser.add_argument('--out', required=True, help='New private output directory')
    parser.add_argument('--plan-only', action='store_true', help='Verify metadata and freeze frame selection without decoding')
    parser.add_argument('--candidate', help='Final candidate art root')
    parser.add_argument('--mapping', help='Final complete passing troop_dds_conversion/1 mapping')
    args = parser.parse_args()
    if args.deps:
        sys.path.insert(0, str(Path(args.deps).resolve()))
    out, baseline_root = Path(args.out).resolve(), Path(args.baseline).resolve()
    if out.is_relative_to(baseline_root) or args.candidate and out.is_relative_to(Path(args.candidate).resolve()):
        raise ValueError('Output must be outside immutable source/candidate')
    if args.plan_only:
        selection = make_selection(Baseline(baseline_root))
        out.mkdir(parents=True, exist_ok=False)
        write_json(out / 'selection.json', selection)
        print('SELECTION', len(selection['frames']), 'frames', len(selection['verifiedMetadata']), 'metadata files')
    else:
        if not args.candidate or not args.mapping:
            parser.error('Rendering requires --candidate and --mapping')
        render(baseline_root, Path(args.candidate).resolve(), Path(args.mapping).resolve(), out)


if __name__ == '__main__':
    main()
