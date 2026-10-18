"""Bounded native-block repair engine; dependencies and fitting are injected.

Arrays use top-down comparison coordinates. Payload blocks and fitter inputs
use exact native bottom-up coordinates. No source pixels are synthesized.
"""
import hashlib
import json
import sqlite3
import struct
import time


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def header_contract(data, width=None, height=None, codes=(98,)):
    require(len(data) >= 148 and data[:4] == b'DDS ', 'Missing complete DX10 DDS')
    h, w = struct.unpack_from('<II', data, 12)
    require(0 < w <= 4096 and 0 < h <= 4096 and w % 4 == h % 4 == 0,
            'Physical page outside bounded 4K scope')
    require((width is None or width == w) and (height is None or height == h), 'Dimensions changed')
    flags = struct.unpack_from('<I', data, 8)[0]
    require(struct.unpack_from('<I', data, 4)[0] == 124 and flags & 0x81007 == 0x81007
            and not flags & ~0xA1007 and struct.unpack_from('<I', data, 20)[0] == w * h
            and struct.unpack_from('<I', data, 24)[0] in (0, 1)
            and struct.unpack_from('<I', data, 28)[0] in (0, 1)
            and (not flags & 0x20000 or struct.unpack_from('<I', data, 28)[0] == 1)
            and not any(struct.unpack_from('<I', data, p)[0] for p in range(32, 76, 4))
            and struct.unpack_from('<I', data, 76)[0] == 32 and struct.unpack_from('<I', data, 80)[0] in (4, 5)
            and data[84:88] == b'DX10' and not any(struct.unpack_from('<I', data, p)[0] for p in range(88, 108, 4))
            and struct.unpack_from('<I', data, 108)[0] == 0x1000
            and not any(struct.unpack_from('<I', data, p)[0] for p in range(112, 128, 4)), 'DDS header metadata changed')
    code, dimension, misc, array, alpha = struct.unpack_from('<IIIII', data, 128)
    require(code in codes and (dimension, misc, array, alpha) == (3, 0, 1, 1),
            'Requires single-level 2D straight-alpha supported DDS')
    require(len(data) == 148 + w * h, 'DDS payload length changed')
    return data[:148], w, h


def native_offset(bx, by_top, width, height):
    require(type(bx) is int and type(by_top) is int and 0 <= bx < width // 4 and 0 <= by_top < height // 4,
            'Invalid top-down block coordinates')
    return 148 + 16 * ((height // 4 - 1 - by_top) * (width // 4) + bx)


def payload_config(payload):
    require(isinstance(payload, bytes) and len(payload) == 16, 'Exact 16-byte owned payload required')
    bits = int.from_bytes(payload, 'little')
    require(bits != 0, 'Invalid BC7 mode prefix')
    mode = (bits & -bits).bit_length() - 1
    require(mode in (4, 5), 'Owned fitter emitted a mode outside 4/5')
    rotation = (bits >> (mode + 1)) & 3
    selector = (bits >> (mode + 3)) & 1 if mode == 4 else 0
    return (mode, rotation, selector)


def block_view(array, np):
    h, w, c = array.shape
    require(h % 4 == w % 4 == 0, 'Block view requires exact padded dimensions')
    return array.reshape(h // 4, 4, w // 4, 4, c).transpose(0, 2, 1, 3, 4).reshape(h // 4, w // 4, 16, c)


def score_blocks(original, decoded, role, alpha_contexts, np, mask_policy):
    """Exact integer score for a bounded stripe or a single source block."""
    a, b = block_view(original, np).astype(np.int64), block_view(decoded, np).astype(np.int64)
    eligible = np.max(np.abs(a[..., 3] - b[..., 3]), axis=-1) <= 64
    classification = np.any((a[..., 3] >= 128) != (b[..., 3] >= 128), axis=-1).astype(np.uint8)
    if role == 'colour':
        black = b[..., :3] * b[..., 3:4] - a[..., :3] * a[..., 3:4]
        white = black + 255 * (a[..., 3:4] - b[..., 3:4])
        eligible &= np.maximum(np.max(np.abs(black), axis=(-1, -2)),
                               np.max(np.abs(white), axis=(-1, -2))) <= 128 * 255
        sse = (black * black + white * white).sum(axis=(-1, -2), dtype=np.uint64)
        return eligible, (classification, sse)
    require(role == 'mask' and alpha_contexts and mask_policy in ('sse', 'tail_then_sse'),
            'Mask requires explicit policy and original paired contexts')
    sse = np.zeros(a.shape[:2], dtype=np.uint64)
    tails = np.zeros(a.shape[:2], dtype=np.uint32)
    max_tails = np.zeros_like(tails)
    difference = np.abs(a[..., :2] - b[..., :2])
    preserved_difference = np.abs(a[..., 2:] - b[..., 2:])
    preserved_sse = np.zeros(a.shape[:2], dtype=np.uint64)
    raw_alpha_sse = ((a[..., 3] - b[..., 3]) ** 2).sum(axis=-1, dtype=np.uint64)
    for alpha in alpha_contexts:
        require(alpha.shape == original.shape[:2] and alpha.dtype == np.uint8, 'Original paired alpha layout differs')
        weights = block_view(alpha[..., None], np).astype(np.int64)
        errors = difference * weights
        preserved_errors = preserved_difference * weights
        tail = (errors > 24 * 255).sum(axis=(-1, -2), dtype=np.uint32)
        max_tails = np.maximum(max_tails, tail)
        tails += tail
        sse += (errors * errors).sum(axis=(-1, -2), dtype=np.uint64)
        preserved_sse += (preserved_errors * preserved_errors).sum(axis=(-1, -2), dtype=np.uint64)
    # Secondary preservation can resolve an R/G plateau; it never trades higher primary R/G error for alpha/B/A.
    secondary = (raw_alpha_sse, preserved_sse)
    return eligible, ((max_tails, tails, sse) + secondary if mask_policy == 'tail_then_sse' else (sse,) + secondary)


def rank_better(eligible, ranks, previous, np):
    better, equal = np.zeros(eligible.shape, dtype=bool), np.ones(eligible.shape, dtype=bool)
    for score, old in zip(ranks, previous):
        better |= equal & (score < old)
        equal &= score == old
    return eligible & better


class Selection:
    def __init__(self, original, role, np, mask_policy='sse'):
        require(original.dtype == np.uint8 and original.ndim == 3 and original.shape[2] == 4,
                'Exact original RGBA8 required')
        self.original, self.role, self.np, self.policy = original, role, np, mask_policy
        h, w = original.shape[:2]
        require(max(w, h) <= 4096 and h % 4 == w % 4 == 0, 'Selection requires bounded physical page')
        self.height, self.width = h, w
        self.pixels = np.zeros_like(original)
        self.payloads = np.zeros((h // 4, w // 4, 16), dtype=np.uint8)  # top-down index; intact native bytes
        self.choice = np.full((h // 4, w // 4), -1, dtype=np.int32)
        count = 2 if role == 'colour' else 5 if mask_policy == 'tail_then_sse' else 3
        self.ranks = [np.full(self.choice.shape, np.iinfo(np.uint64).max, dtype=np.uint64) for _ in range(count)]
        self.options = []

    def add_official(self, data, decoded, alpha_contexts, provenance):
        header_contract(data, self.width, self.height)
        np = self.np
        require(decoded.shape == self.original.shape and decoded.dtype == np.uint8, 'Official decode layout differs')
        option = len(self.options)
        self.options.append(dict(provenance))
        payload = np.frombuffer(data, dtype=np.uint8, offset=148).reshape(self.height // 4, self.width // 4, 16)[::-1]
        for top in range(0, self.height, 128):
            stop = min(top + 128, self.height)
            alpha = [context[top:stop] for context in alpha_contexts]
            eligible, ranks = score_blocks(self.original[top:stop], decoded[top:stop], self.role, alpha, np, self.policy)
            block_slice = slice(top // 4, stop // 4)
            old = [r[block_slice] for r in self.ranks]
            use = rank_better(eligible, ranks, old, np) | (eligible & (self.choice[block_slice] < 0))
            for score, target in zip(ranks, old):
                target[use] = score[use]
            self.choice[block_slice][use] = option
            self.payloads[block_slice][use] = payload[block_slice][use]
            pixel_use = use.repeat(4, axis=0).repeat(4, axis=1)
            self.pixels[top:stop][pixel_use] = decoded[top:stop][pixel_use]

    def consider_owned(self, bx, by, payload, decoded_top_down, alpha_blocks, provenance):
        np = self.np
        payload_config(payload)
        top, left = by * 4, bx * 4
        eligible, ranks = score_blocks(self.original[top:top + 4, left:left + 4], decoded_top_down,
                                       self.role, alpha_blocks, np, self.policy)
        previous = [r[by:by + 1, bx:bx + 1] for r in self.ranks]
        white_targets = getattr(self, 'white_pair_targets', None)
        current_pair_valid = True
        if white_targets is not None:
            require(self.role == 'colour' and white_targets, 'Explicit white-only paired targets required')
            for target in white_targets:
                require(target.shape == self.original.shape[:2] and target.dtype == np.int16,
                        'Fixed-normal paired target layout differs')
                block = target[top:top + 4, left:left + 4]
                if int(np.max(np.abs(decoded_top_down[:, :, 3].astype(np.int16) - block))) > 64:
                    return False
                current_pair_valid &= int(np.max(np.abs(self.pixels[top:top + 4, left:left + 4, 3].astype(np.int16) - block))) <= 64
        if not bool(eligible[0, 0]) or not (self.choice[by, bx] < 0 or not current_pair_valid
                or bool(rank_better(eligible, ranks, previous, np)[0, 0])):
            return False
        for rank, target in zip(ranks, previous):
            target[0, 0] = rank[0, 0]
        previous_choice = int(self.choice[by, bx])
        if previous_choice >= 0 and self.options[previous_choice]['kind'] == 'owned_mode4_5':
            self.options[previous_choice] = dict(provenance)
        else:
            self.choice[by, bx] = len(self.options)
            self.options.append(dict(provenance))
        self.payloads[by, bx] = np.frombuffer(payload, dtype=np.uint8)
        self.pixels[top:top + 4, left:left + 4] = decoded_top_down
        return True

    def assembled(self, header):
        require(self.np.all(self.choice >= 0), 'Physical hard holes remain; no complete DDS can be published')
        data = header + self.payloads[::-1].tobytes()
        header_contract(data, self.width, self.height)
        return data


def residual_blocks(selection, failed_regions, alpha_contexts, stage_number):
    """Prioritize actual failed-field contributors; include all physical hard holes."""
    np = selection.np
    support = np.zeros(selection.original.shape[:2], dtype=bool)
    a, b = selection.original, selection.pixels
    for region in failed_regions:
        left, top, width, height = region['rect']
        require(min(left, top) >= 0 and width > 0 and height > 0
                and left + width <= selection.width and top + height <= selection.height, 'Failed region escaped source')
        rect = (slice(top, top + height), slice(left, left + width))
        x, y = a[rect].astype(np.int32), b[rect].astype(np.int32)
        local = np.zeros((height, width), dtype=bool)
        fields = region['failures']
        alpha_error = np.abs(x[..., 3] - y[..., 3])
        for field in fields:
            if field == 'coverageDeltaRatio':
                local |= (x[..., 3] >= 128) != (y[..., 3] >= 128)
            elif field in ('opaquePixelsErased', 'clearPixelsRaisedAbove64'):
                local |= ((x[..., 3] >= 224) & (y[..., 3] < 160)) | ((x[..., 3] == 0) & (y[..., 3] > 64))
            elif field.startswith('alpha') or field.startswith('rawAlpha'):
                bound = 0 if stage_number > 0 else 24 if 'P99' in field or 'p99' in field else 64 if 'Max' in field or 'max' in field else 2
                local |= alpha_error > bound
            elif selection.role == 'colour' and ':' in field:
                background = 255 if field.startswith('white:') else 0
                error = np.abs(y[..., :3] * y[..., 3:4] - x[..., :3] * x[..., 3:4]
                               + background * (x[..., 3:4] - y[..., 3:4]))
                bound = 0 if stage_number > 0 else 40 if 'P99' in field else 128 if 'Max' in field else 5
                local |= np.any(error > bound * 255, axis=2)
            elif selection.role == 'mask' and field.startswith('mask:'):
                name = field.split(':')[1]
                channel = {'redTeamTint': 0, 'greenChop': 1, 'blue': 2, 'alpha': 3}[name]
                context_index = region['alpha_context']
                weight = alpha_contexts[context_index][rect].astype(np.int32)
                error = np.abs(x[..., channel] - y[..., channel]) * weight
                bound = 0 if stage_number > 0 else 24 if region.get('tail_only') else 3
                local |= error > bound * 255
        support[rect] |= local
    blocks = support.reshape(selection.height // 4, 4, selection.width // 4, 4).any(axis=(1, 3))
    blocks |= selection.choice < 0
    rows = []
    for by, bx in zip(*np.nonzero(blocks)):
        # Deterministic source order, hard holes first; no virtual PASS claim.
        rows.append((int(bx), int(by)))
    return sorted(rows, key=lambda xy: (selection.choice[xy[1], xy[0]] >= 0,
                                      native_offset(xy[0], xy[1], selection.width, selection.height)))


class OptionCache:
    """Bounded persistent fit options; final page acceptance is never cached."""
    def __init__(self, path, identity, maximum_bytes=None, resource_guard=None):
        self.resource_guard = resource_guard
        if resource_guard is not None:
            resource_guard()
        self.connection = sqlite3.connect(path)
        try:
            self.maximum_bytes = maximum_bytes
            if maximum_bytes is not None:
                require(type(maximum_bytes) is int and 65536 <= maximum_bytes <= 2 * 1024 ** 3,
                        'Explicit bounded SQLite main ceiling required')
                page_size = self.connection.execute('PRAGMA page_size').fetchone()[0]
                pages = maximum_bytes // page_size
                require(self.connection.execute('PRAGMA max_page_count=' + str(pages)).fetchone()[0] == pages,
                        'SQLite main ceiling could not be enforced')
                self.connection.execute('PRAGMA temp_store=MEMORY')
            self._initialize(identity)
        except Exception:
            self.connection.close()
            raise

    def _initialize(self, identity):
        journal = self.connection.execute('PRAGMA journal_mode=DELETE').fetchone()[0]
        if self.maximum_bytes is not None:
            require(journal == 'delete', 'Bounded cache requires DELETE journal mode')
        self.connection.execute('CREATE TABLE IF NOT EXISTS identity (value TEXT NOT NULL)')
        serialized = json.dumps(identity, sort_keys=True, separators=(',', ':'), allow_nan=False)
        prior = self.connection.execute('SELECT value FROM identity').fetchall()
        require(not prior or prior == [(serialized,)], 'Option cache source/codec/context identity changed')
        if not prior:
            self.connection.execute('INSERT INTO identity VALUES (?)', (serialized,))
        self.connection.execute('CREATE TABLE IF NOT EXISTS options (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        self.connection.commit()

    def get(self, key):
        row = self.connection.execute('SELECT value FROM options WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key, value):
        if self.resource_guard is not None:
            self.resource_guard()
        serialized = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
        if self.maximum_bytes is not None:
            require(len(serialized.encode('utf-8')) <= 1024 ** 2, 'SQLite option row exceeds admitted byte cap')
        self.connection.execute('INSERT OR REPLACE INTO options VALUES (?,?)',
                                (key, serialized))
        self.connection.commit()
        if self.resource_guard is not None:
            self.resource_guard()

    def close(self):
        if self.resource_guard is None:
            self.connection.close()
            return
        self.resource_close_errors = []
        guard_error = None
        try:
            self.resource_guard()
        except BaseException as error:
            guard_error = error
        try:
            self.connection.close()  #Release the owned handle even when the stage is already RED.
        except BaseException as error:
            if guard_error is None:
                raise
            self.resource_close_errors.append({'type': type(error).__name__, 'error': str(error)[:2048]})
        if guard_error is not None:
            raise guard_error


def fit_request(selection, bx, by, alpha_contexts, budget, context_identity):
    source = selection.original[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4][::-1].tobytes()
    alphas = [alpha[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4][::-1].tobytes() for alpha in alpha_contexts]
    # Equivalent alpha blocks share fitting work; ALL contexts still participate in ranking and gates.
    alphas = sorted(set(alphas)) if selection.role == 'mask' else [None]
    requests = []
    for alpha in alphas:
        row = {'role': selection.role, 'originalRGBANativeHex': source.hex(),
               'pairedOriginalAlphaNativeHex': alpha.hex() if alpha is not None else None,
               'budget': budget, 'contextIdentity': context_identity}
        row['id'] = digest(json.dumps(row, sort_keys=True, separators=(',', ':')).encode())
        requests.append(row)
    return requests


class ReferenceFitter:
    def __init__(self, codec, np, maximum_requests=32):
        require(type(maximum_requests) is int and 0 < maximum_requests <= 32, 'Python fitting is diagnostic-only')
        self.codec, self.np, self.maximum, self.used = codec, np, maximum_requests, 0
        self.identity = {'kind': 'python_reference_diagnostic', 'maximumRequests': maximum_requests}

    def fit_batch(self, requests):
        require(self.used + len(requests) <= self.maximum, 'Python diagnostic fit request cap reached')
        result = []
        for row in requests:
            self.used += 1
            source = self.np.frombuffer(bytes.fromhex(row['originalRGBANativeHex']), dtype=self.np.uint8).reshape(4, 4, 4)
            alpha = (self.np.frombuffer(bytes.fromhex(row['pairedOriginalAlphaNativeHex']), dtype=self.np.uint8).reshape(4, 4)
                     if row['pairedOriginalAlphaNativeHex'] is not None else None)
            budget = row['budget']
            options = self.codec.encode_candidates(source, role=row['role'], colour_alpha_4x4=alpha,
                                                   starts=budget['starts'], iterations=budget['iterations'],
                                                   configurations=budget['configurations'])
            result.append({'id': row['id'], 'options': [{'payloadHex': option['payload'].hex(),
                           'mode': option['mode'], 'rotation': option['rotation'],
                           'indexSelector': option['indexSelector']} for option in options]})
        return result


def response_contract(requests, rows):
    require(len(rows) == len(requests) and [r['id'] for r in rows] == [r['id'] for r in requests],
            'Fit batch identity/order differs')
    for request, row in zip(requests, rows):
        options, seen = row['options'], set()
        require(isinstance(options, list) and len(options) <= 108, 'Fit option count exceeds frozen codec bound')
        allowed = {tuple(c) for c in request['budget']['configurations']}
        for option in options:
            require(set(option) == {'payloadHex', 'mode', 'rotation', 'indexSelector'}, 'Unknown fit option fields')
            require(all(type(option[k]) is int for k in ('mode', 'rotation', 'indexSelector')), 'Fit configuration integers required')
            try:
                payload = bytes.fromhex(option['payloadHex'])
            except (TypeError, ValueError):
                raise ValueError('Invalid owned payload hex') from None
            require(payload not in seen, 'Duplicate owned payload option')
            seen.add(payload)
            actual = payload_config(payload)
            require(actual in allowed and actual == (option['mode'], option['rotation'], option['indexSelector']),
                    'Owned configuration metadata differs from native payload')
    return rows


COORDINATE_GROUP_BLOCKS = 256


def fit_residual(selection, coordinates, alpha_contexts, budget, fitter, codec, cache,
                 context_identity, independent_decode, maximum_blocks, wall_seconds, *, collect_only=False):
    """Bounded batches; source-native-byte inputs and independent selected-block proof."""
    require(type(collect_only) is bool, 'Explicit collection-mode boolean required')
    require(not collect_only or selection.role == 'mask', 'Option collection is mask-only')
    collected = []
    require(len(coordinates) <= maximum_blocks, 'Residual block budget exceeded; retain RED')
    batch_limit = getattr(fitter, 'maximum_batch_records', COORDINATE_GROUP_BLOCKS)
    require(type(batch_limit) is int and batch_limit in (256, 512), 'Exact declared fit batch limit required')
    start, improvements = time.monotonic(), 0
    for first_block in range(0, len(coordinates), batch_limit):
        require(time.monotonic() - start <= wall_seconds, 'Fit stage time cap reached; retain RED')
        group = [(bx, by, fit_request(selection, bx, by, alpha_contexts, budget, context_identity))
                 for bx, by in coordinates[first_block:first_block + batch_limit]]
        missing_by_id = {r['id']: r for _, _, requests in group for r in requests if cache.get(r['id']) is None}
        missing = list(missing_by_id.values())
        for first in range(0, len(missing), batch_limit):
            batch = missing[first:first + batch_limit]
            response = response_contract(batch, fitter.fit_batch(batch))
            for row in response:
                cache.put(row['id'], {'options': row['options'], 'provenance': row.get('provenance', fitter.identity)})
            if getattr(fitter, 'complete_batch', None) is not None:
                fitter.complete_batch()
        for bx, by, requests in group:
            require(time.monotonic() - start <= wall_seconds, 'Fit stage time cap reached; retain RED')
            seen, winner = set(), None
            for request in requests:
                cached = cache.get(request['id'])
                for option in cached['options']:
                    payload = bytes.fromhex(option['payloadHex'])
                    if payload in seen:
                        continue
                    seen.add(payload)
                    native = codec.decode(payload)
                    top_down = native[::-1].copy()
                    alpha_blocks = [a[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] for a in alpha_contexts]
                    provenance = {'kind': 'owned_mode4_5', 'payloadSHA256': digest(payload),
                                  'sourceNativePixelSHA256': digest(bytes.fromhex(request['originalRGBANativeHex'])),
                                  'fitRequestSHA256': request['id'], 'budget': budget, 'configuration': payload_config(payload),
                                  'fitInputTrace': cached['provenance'],
                                  'originalAlphaBlockSHA256': [digest(a[::-1].tobytes()) for a in alpha_blocks]}
                    if collect_only:
                        eligible, unused = score_blocks(selection.original[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4],
                            top_down, 'mask', alpha_blocks, selection.np, 'sse')
                        if bool(eligible[0, 0]):
                            require(selection.np.array_equal(independent_decode(payload), top_down),
                                    'Collected native option differs from independent Pillow decode')
                            collected.append({'coordinate': (bx, by), 'payload': payload,
                                              'decoded': top_down, 'provenance': provenance})
                    elif selection.consider_owned(bx, by, payload, top_down, alpha_blocks, provenance):
                        winner = (payload, top_down)
                        improvements += 1
            # Only the winner affects output; independently prove it before page assembly.
            if winner:
                require(selection.np.array_equal(independent_decode(winner[0]), winner[1]),
                        'Frozen codec and independent Pillow native block differ')
    result = {'blocksAttempted': len(coordinates), 'selectionImprovements': improvements,
              'elapsedSeconds': time.monotonic() - start, 'completeFrameProof': False}
    if collect_only:
        result['collectedOptions'] = collected
    return result


# Explicit recipe-selected policy; no change to legacy scores or native fitting.
FRAME_ADAPTIVE_SETTINGS = {
    'version': 'frame_adaptive_v1', 'denominator': 64,
    'numerators': [0, 64, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144],
    'contributorsPerFailedFrame': 10, 'maximumAdaptiveCandidates': 13,
    'fitBudgetIndex': 0, 'contextScore': 'sum_all_original_alias_contexts',
    'rawAlphaPopulation': 'any_original_rgba_nonzero',
}


def frame_adaptive_targets(selection, failed_regions, alpha_contexts, maximum_blocks):
    """Hard holes plus ten actual R/G contributors per failed frame/context."""
    np = selection.np
    require(selection.role == 'mask' and type(maximum_blocks) is int and maximum_blocks > 0,
            'Bounded mask target scope required')
    holes = {(int(bx), int(by)) for by, bx in zip(*np.nonzero(selection.choice < 0))}
    targets = set(holes)
    for region in failed_regions:
        fields = region['failures']
        channels = [c for name, c in (('redTeamTint', 0), ('greenChop', 1))
                    if any(f == 'mask:' + name or f.startswith('mask:' + name + ':') for f in fields)]
        if not channels:
            continue  # In particular, global raw-alpha error never requests a fit.
        left, top, width, height = region['rect']
        require(min(left, top) >= 0 and min(width, height) > 0
                and left + width <= selection.width and top + height <= selection.height,
                'Adaptive failed frame escaped physical source')
        index = region['alpha_context']
        require(type(index) is int and 0 <= index < len(alpha_contexts), 'Unknown original alpha context')
        rect = (slice(top, top + height), slice(left, left + width))
        weight = alpha_contexts[index][rect].astype(np.int32)
        a, b = selection.original[rect].astype(np.int32), selection.pixels[rect].astype(np.int32)
        errors = np.stack([np.abs(a[..., c] - b[..., c]) * weight for c in channels], axis=2)
        bound = (24 if region.get('tail_only') else 3) * 255
        violating = np.any(errors > bound, axis=2)
        excess = np.maximum(errors - bound, 0).sum(axis=2, dtype=np.int64)
        # Align only this cropped frame, including partial 4x4 edge pieces.
        bx0, by0 = left // 4, top // 4
        bw, bh = (left + width + 3) // 4 - bx0, (top + height + 3) // 4 - by0
        counts = np.zeros((bh * 4, bw * 4), dtype=np.uint8)
        sums = np.zeros((bh * 4, bw * 4), dtype=np.int64)
        y, x = top % 4, left % 4
        counts[y:y + height, x:x + width] = violating
        sums[y:y + height, x:x + width] = excess
        counts = counts.reshape(bh, 4, bw, 4).sum(axis=(1, 3), dtype=np.int64)
        sums = sums.reshape(bh, 4, bw, 4).sum(axis=(1, 3), dtype=np.int64)
        choices = [(int(bx + bx0), int(by + by0)) for by, bx in zip(*np.nonzero(counts))]
        choices.sort(key=lambda p: (-int(counts[p[1] - by0, p[0] - bx0]),
                                    -int(sums[p[1] - by0, p[0] - bx0]),
                                    native_offset(*p, selection.width, selection.height)))
        targets.update(choices[:FRAME_ADAPTIVE_SETTINGS['contributorsPerFailedFrame']])
        require(len(targets) <= maximum_blocks, 'Adaptive physical target budget exceeded; retain RED')
    require(len(targets) <= maximum_blocks, 'Adaptive hard-hole budget exceeded; retain RED')
    return sorted(targets, key=lambda p: (p not in holes, native_offset(*p, selection.width, selection.height)))


def frame_adaptive_scores(original, decoded, alpha_contexts, np, numerator):
    require(type(numerator) is int and numerator in FRAME_ADAPTIVE_SETTINGS['numerators'],
            'Unreviewed adaptive penalty')
    eligible, ranks = score_blocks(original, decoded, 'mask', alpha_contexts, np, 'sse')
    population = np.any(original != 0, axis=2)
    delta = np.abs(original[..., 3].astype(np.int16) - decoded[..., 3].astype(np.int16))
    l1 = block_view((delta * population)[..., None], np)[..., 0].sum(axis=-1, dtype=np.uint64)
    maximum = 64 * 32 * len(alpha_contexts) * 65025 ** 2 + numerator * 65025 * 16 * 255
    require(maximum < 2 ** 64, 'Adaptive joint-context integer score overflow refused')
    primary = np.uint64(64) * ranks[0] + np.uint64(numerator) * np.uint64(65025) * l1
    require(int(primary.max()) <= maximum, 'Adaptive exact integer score bound differs')
    return eligible, (primary, ranks[1], ranks[2])


def frame_adaptive_weighted_grid(original, alpha_contexts, official_loader, official_count,
                                 owned_options, np, numerator, boundary=lambda: None):
    """Temporary pool ordinals only; publication always projects chosen entries."""
    selection = Selection(original, 'mask', np)
    require(type(official_count) is int and official_count in (6, 7), 'Six officials and optional initial seed required')
    for index in range(official_count):
        boundary()
        data, decoded, provenance = official_loader(index)
        header_contract(data, selection.width, selection.height)
        require(decoded.shape == original.shape and decoded.dtype == np.uint8, 'Adaptive official decode layout differs')
        selection.options.append(dict(provenance))
        payload = np.frombuffer(data, dtype=np.uint8, offset=148).reshape(selection.height // 4, selection.width // 4, 16)[::-1]
        for top in range(0, selection.height, 128):
            boundary()
            stop = min(top + 128, selection.height)
            eligible, ranks = frame_adaptive_scores(original[top:stop], decoded[top:stop],
                [a[top:stop] for a in alpha_contexts], np, numerator)
            stripe = slice(top // 4, stop // 4)
            old = [r[stripe] for r in selection.ranks]
            use = rank_better(eligible, ranks, old, np) | (eligible & (selection.choice[stripe] < 0))
            for score, target in zip(ranks, old):
                target[use] = score[use]
            selection.choice[stripe][use] = index
    for number, option in enumerate(owned_options):
        boundary()
        bx, by = option['coordinate']
        native_offset(bx, by, selection.width, selection.height)
        payload_config(option['payload'])
        top, left = by * 4, bx * 4
        eligible, ranks = frame_adaptive_scores(original[top:top + 4, left:left + 4], option['decoded'],
            [a[top:top + 4, left:left + 4] for a in alpha_contexts], np, numerator)
        old = [r[by:by + 1, bx:bx + 1] for r in selection.ranks]
        if bool(eligible[0, 0]) and (selection.choice[by, bx] < 0 or bool(rank_better(eligible, ranks, old, np)[0, 0])):
            for score, target in zip(ranks, old):
                target[0, 0] = score[0, 0]
            selection.choice[by, bx] = official_count + number
    return selection.choice


def frame_adaptive_project(original, alpha_contexts, official_loader, official_count,
                           owned_options, grid, np, boundary=lambda: None):
    """One shared native grid; only chosen owned entries survive publication."""
    selection = Selection(original, 'mask', np)
    require(grid.shape == selection.choice.shape and grid.dtype == np.int32
            and int(grid.min()) >= 0 and int(grid.max()) < official_count + len(owned_options),
            'Adaptive grid has holes or unknown pool ordinals')
    selection.choice[:] = grid
    for index in range(official_count):
        boundary()
        data, decoded, provenance = official_loader(index)
        header_contract(data, selection.width, selection.height)
        require(decoded.shape == original.shape and decoded.dtype == np.uint8, 'Projected official decode layout differs')
        selection.options.append(dict(provenance))
        payload = np.frombuffer(data, dtype=np.uint8, offset=148).reshape(selection.height // 4, selection.width // 4, 16)[::-1]
        use = grid == index
        selection.payloads[use] = payload[use]
        selection.pixels[use.repeat(4, axis=0).repeat(4, axis=1)] = decoded[use.repeat(4, axis=0).repeat(4, axis=1)]
    for by, bx in zip(*np.nonzero(grid >= official_count)):
        boundary()
        option = owned_options[int(grid[by, bx]) - official_count]
        require(option['coordinate'] == (int(bx), int(by)), 'Adaptive native option moved from its original coordinate')
        payload_config(option['payload'])
        require(option['provenance']['kind'] == 'owned_mode4_5'
                and option['provenance']['payloadSHA256'] == digest(option['payload']), 'Authentic selected native provenance differs')
        selection.choice[by, bx] = len(selection.options)
        selection.options.append(dict(option['provenance']))
        selection.payloads[by, bx] = np.frombuffer(option['payload'], dtype=np.uint8)
        selection.pixels[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] = option['decoded']
    for top in range(0, selection.height, 128):
        boundary()
        stop = min(top + 128, selection.height)
        eligible, unused = score_blocks(original[top:stop], selection.pixels[top:stop], 'mask',
            [a[top:stop] for a in alpha_contexts], np, 'sse')
        require(bool(np.all(eligible)), 'Projected adaptive native blocks lost physical eligibility')
    return selection


def frame_adaptive_block_policy(frame_caps, rectangles, shape, np):
    require(len(frame_caps) == len(rectangles) and all(type(c) is int and 0 <= c < 13 for c in frame_caps),
            'Exact tested frame-prefix caps required')
    policy = np.full(shape, 12, dtype=np.uint8)
    for cap, (left, top, right, bottom) in zip(frame_caps, rectangles):
        require(0 <= left < right <= shape[1] and 0 <= top < bottom <= shape[0], 'Adaptive frame block rectangle escaped page')
        rect = (slice(top, bottom), slice(left, right))
        policy[rect] = np.minimum(policy[rect], cap)
    return policy
