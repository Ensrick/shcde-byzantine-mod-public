"""Owned bounded BC7 modes 4/5 block search; no file IO or external encoder.

Specification: Microsoft Win32 BC7 mode reference/decoding and Khronos BPTC
Table.M. Input pixel order is i=x+4*y exactly as supplied; no vertical flip.
This is a diagnostic search, not proof that an unreturned solution is impossible.
"""
import numpy as np

WEIGHTS = {2: np.array([0, 21, 43, 64], dtype=np.int32),
           3: np.array([0, 9, 18, 27, 37, 46, 55, 64], dtype=np.int32)}


def expand(q, bits):
    q = np.asarray(q, dtype=np.int32)
    value = q << (8 - bits)
    return value | (value >> bits)


def palette(q, endpoint_bits, index_bits):
    endpoints = expand(q, endpoint_bits)
    weights = WEIGHTS[index_bits][:, None]
    return ((64 - weights) * endpoints[0] + weights * endpoints[1] + 32) >> 6


def canonical_anchor(q, indices, bits):
    q, indices = np.array(q, dtype=np.int32), np.array(indices, dtype=np.int32)
    if indices[0] >= 1 << (bits - 1):
        q = q[::-1].copy()
        indices = (1 << bits) - 1 - indices
    return q, indices


def pack(mode, rotation, selector, vector_endpoints, scalar_endpoints, vector_indices, scalar_indices):
    if mode not in (4, 5) or rotation not in range(4) or selector not in ((0, 1) if mode == 4 else (0,)):
        raise ValueError('Invalid mode/rotation/selector')
    cb, ab = (5, 6) if mode == 4 else (7, 8)
    vb, sb = ((2, 3) if selector == 0 else (3, 2)) if mode == 4 else (2, 2)
    v, s = np.asarray(vector_endpoints), np.asarray(scalar_endpoints)
    vi, si = np.asarray(vector_indices), np.asarray(scalar_indices)
    if v.shape != (2, 3) or s.shape not in ((2,), (2, 1)) or vi.shape != (16,) or si.shape != (16,):
        raise ValueError('Endpoint/index shape differs')
    if any(np.any(a != a.astype(np.int32)) for a in (v, s, vi, si)):
        raise ValueError('Endpoint/index fields must be integers')
    if np.any(v < 0) or np.any(v >= 1 << cb) or np.any(s < 0) or np.any(s >= 1 << ab):
        raise ValueError('Endpoint is outside the declared precision')
    if np.any(vi < 0) or np.any(vi >= 1 << vb) or np.any(si < 0) or np.any(si >= 1 << sb):
        raise ValueError('Index is outside the declared precision')
    v, vi = canonical_anchor(v, vi, vb)
    s, si = canonical_anchor(s.reshape(2, 1), si, sb)
    word = 0
    offset = 0
    def put(value, bits):
        nonlocal word, offset
        value = int(value)
        if not 0 <= value < 1 << bits:
            raise ValueError('Field does not fit')
        word |= value << offset
        offset += bits
    put(1 << mode, mode + 1)
    put(rotation, 2)
    if mode == 4:
        put(selector, 1)
    for channel in range(3):
        for endpoint in range(2):
            put(v[endpoint, channel], cb)
    for endpoint in range(2):
        put(s[endpoint, 0], ab)
    primary, secondary = (vi, si) if selector == 0 else (si, vi)
    if mode == 5:
        primary, secondary = vi, si
    for indices, bits in ((primary, 2), (secondary, 3 if mode == 4 else 2)):
        for i, value in enumerate(indices):
            put(value, bits - (i == 0))
    if offset != 128:
        raise AssertionError('Packed block is not exactly 128 bits')
    return word.to_bytes(16, 'little')


def decode(payload):
    if len(payload) != 16:
        raise ValueError('BC7 block must contain 16 bytes')
    word, offset = int.from_bytes(payload, 'little'), 0
    def get(bits):
        nonlocal offset
        result = (word >> offset) & ((1 << bits) - 1)
        offset += bits
        return result
    mode = 0
    while get(1) == 0:
        mode += 1
        if mode > 7:
            raise ValueError('Reserved BC7 mode')
    if mode not in (4, 5):
        raise ValueError('Prototype only decodes modes 4/5')
    rotation = get(2)
    selector = get(1) if mode == 4 else 0
    cb, ab = (5, 6) if mode == 4 else (7, 8)
    v = np.zeros((2, 3), dtype=np.int32)
    for channel in range(3):
        for endpoint in range(2):
            v[endpoint, channel] = get(cb)
    s = np.array([[get(ab)], [get(ab)]], dtype=np.int32)
    streams = []
    for bits in (2, 3 if mode == 4 else 2):
        streams.append(np.array([get(bits - (i == 0)) for i in range(16)]))
    vb, sb = ((2, 3) if selector == 0 else (3, 2)) if mode == 4 else (2, 2)
    vi, si = (streams[0], streams[1]) if selector == 0 else (streams[1], streams[0])
    rgba = np.column_stack((palette(v, cb, vb)[vi], palette(s, ab, sb)[si]))
    if rotation:
        rgba[:, [rotation - 1, 3]] = rgba[:, [3, rotation - 1]]
    if offset != 128:
        raise AssertionError('Decoded bit count differs')
    return rgba.astype(np.uint8).reshape(4, 4, 4)


def hard_alpha(original, decoded):
    a, b = np.asarray(original, dtype=np.int32), np.asarray(decoded, dtype=np.int32)
    delta = np.abs(a - b)
    return {'alphaMax': int(delta.max()), 'clearPixelsRaisedAbove64': int(np.count_nonzero((a == 0) & (b > 64))),
            'opaquePixelsErased': int(np.count_nonzero((a >= 224) & (b < 160))),
            'alpha128ClassificationChanges': int(np.count_nonzero((a >= 128) != (b >= 128))),
            'passed': bool(delta.max() <= 64 and not np.any((a == 0) & (b > 64))
                           and not np.any((a >= 224) & (b < 160)))}


def _quantize(values, bits):
    legal = expand(np.arange(1 << bits), bits)
    return np.argmin(np.abs(np.asarray(values)[..., None] - legal), axis=-1)


def _choose(values, weights, q, endpoint_bits, index_bits, alpha_column, prefer_classification):
    pal = palette(q, endpoint_bits, index_bits)
    errors = np.sum((values[:, None, :] - pal[None, :, :]) ** 2 * weights[:, None, :], axis=2)
    if alpha_column is not None:
        a, b = values[:, alpha_column, None], pal[None, :, alpha_column]
        hard_bad = (np.abs(a - b) > 64) | ((a == 0) & (b > 64)) | ((a >= 224) & (b < 160))
        errors += hard_bad * 1e12
        if prefer_classification:
            errors += ((a >= 128) != (b >= 128)) * 1e7
    indices = np.argmin(errors, axis=1)
    return float(errors[np.arange(16), indices].sum()), indices


def _seeds(values, weights, bits, count):
    active = weights.sum(axis=1) > 1e-12
    if not np.any(active):
        return [np.zeros((2, values.shape[1]), dtype=np.int32)]
    data = values[active]
    sample_weights = weights[active].sum(axis=1)
    center = np.average(data, axis=0, weights=sample_weights)
    centered = (data - center) * np.sqrt(sample_weights[:, None])
    _, _, axes = np.linalg.svd(centered, full_matrices=False)
    axis = axes[0]
    projection = (data - center) @ axis
    candidates = [np.array([data.min(axis=0), data.max(axis=0)]),
                  np.array([center + projection.min() * axis, center + projection.max() * axis]),
                  np.array([center + np.quantile(projection, .1) * axis,
                            center + np.quantile(projection, .9) * axis])]
    # All original texel pairs are deterministic multistarts, ranked using the
    # actual quantized interpolated palette, never an unquantized line distance.
    candidates.extend(np.array([data[i], data[j]]) for i in range(len(data)) for j in range(i, len(data)))
    unique = {}
    for endpoint in candidates:
        q = _quantize(np.clip(endpoint, 0, 255), bits)
        unique.setdefault(tuple(q.ravel()), q)
    return list(unique.values())


def _fit(values, weights, endpoint_bits, index_bits, alpha_column, prefer_classification, starts, iterations):
    seeds = _seeds(values, weights, endpoint_bits, starts)
    ranked = sorted((_choose(values, weights, q, endpoint_bits, index_bits,
                             alpha_column, prefer_classification)[0], tuple(q.ravel()), q) for q in seeds)
    best = {}
    max_q = (1 << endpoint_bits) - 1
    for _, _, seed in ranked[:starts]:
        q = seed.copy()
        for _ in range(iterations):
            score, indices = _choose(values, weights, q, endpoint_bits, index_bits, alpha_column, prefer_classification)
            t = WEIGHTS[index_bits][indices] / 64.
            design = np.column_stack((1. - t, t))
            updated = np.zeros_like(q)
            for channel in range(values.shape[1]):
                w = np.sqrt(weights[:, channel])
                fitted = np.linalg.lstsq(design * w[:, None], values[:, channel] * w, rcond=None)[0]
                updated[:, channel] = _quantize(np.clip(fitted, 0, 255), endpoint_bits)
            updated_score, _ = _choose(values, weights, updated, endpoint_bits, index_bits, alpha_column, prefer_classification)
            if updated_score < score:
                q, score = updated, updated_score
            # Quantized coordinate refinement evaluates exact integer palettes.
            changed = False
            for endpoint in range(2):
                for channel in range(values.shape[1]):
                    for step in (-1, 1):
                        trial = q.copy()
                        trial[endpoint, channel] = np.clip(trial[endpoint, channel] + step, 0, max_q)
                        trial_score, _ = _choose(values, weights, trial, endpoint_bits, index_bits, alpha_column, prefer_classification)
                        if trial_score < score:
                            q, score, changed = trial, trial_score, True
            if not changed and np.array_equal(q, updated):
                break
        score, indices = _choose(values, weights, q, endpoint_bits, index_bits, alpha_column, prefer_classification)
        best[tuple(q.ravel())] = (score, q.copy(), indices)
    return sorted(best.values(), key=lambda row: (row[0], tuple(row[1].ravel())))[:3]


def encode_candidates(source_rgba_4x4, role='colour', colour_alpha_4x4=None, starts=12, iterations=12,
                      configurations=None):
    source = np.asarray(source_rgba_4x4)
    if source.shape != (4, 4, 4) or np.any(source < 0) or np.any(source > 255) or np.any(source != source.astype(np.uint8)):
        raise ValueError('Exact 4x4 RGBA8 original pixels are required')
    if role not in ('colour', 'mask') or type(starts) is not int or type(iterations) is not int or not 1 <= starts <= 32 or not 1 <= iterations <= 32:
        raise ValueError('Role/search budget is outside the bounded contract')
    allowed = {(4, r, s) for r in range(4) for s in (0, 1)} | {(5, r, 0) for r in range(4)}
    selected = allowed if configurations is None else set(tuple(c) for c in configurations)
    if not selected or not selected <= allowed:
        raise ValueError('Configuration subset is outside modes 4/5')
    original = source.astype(np.float64).reshape(16, 4)
    alpha = original[:, 3] / 255.
    weights = np.ones((16, 4), dtype=np.float64)
    if role == 'colour':
        weights[:, :3] = alpha[:, None]
        weights[:, 3] = 16.
    else:
        if colour_alpha_4x4 is None:
            raise ValueError('Mask fitting requires original paired colour alpha')
        paired = np.asarray(colour_alpha_4x4)
        if paired.shape != (4, 4) or np.any(paired < 0) or np.any(paired > 255) or np.any(paired != paired.astype(np.uint8)):
            raise ValueError('Exact original paired alpha must be 4x4 uint8')
        weights[:, :2] = (paired.reshape(16, 1) / 255.) ** 2
        weights[:, 2] = .01
        weights[:, 3] = .05
    results = {}
    for mode in (4, 5):
        cb, ab = (5, 6) if mode == 4 else (7, 8)
        for rotation in range(4):
            working, w = original.copy(), weights.copy()
            if rotation:
                working[:, [rotation - 1, 3]] = working[:, [3, rotation - 1]]
                w[:, [rotation - 1, 3]] = w[:, [3, rotation - 1]]
            original_alpha_column = 3 if rotation == 0 else rotation - 1
            for selector in ((0, 1) if mode == 4 else (0,)):
                if (mode, rotation, selector) not in selected:
                    continue
                vb, sb = ((2, 3) if selector == 0 else (3, 2)) if mode == 4 else (2, 2)
                vectors = _fit(working[:, :3], w[:, :3], cb, vb,
                    original_alpha_column if original_alpha_column < 3 else None,
                    role == 'colour', starts, iterations)
                scalars = _fit(working[:, 3:], w[:, 3:], ab, sb,
                    0 if original_alpha_column == 3 else None, role == 'colour', starts, iterations)
                for vs, v, vi in vectors:
                    for ss, s, si in scalars:
                        payload = pack(mode, rotation, selector, v, s, vi, si)
                        decoded = decode(payload)
                        hard = hard_alpha(source[:, :, 3], decoded[:, :, 3])
                        difference = decoded.reshape(16, 4).astype(float) - original
                        objective = float(np.sum(difference ** 2 * weights))
                        results[payload] = {'payload': payload, 'mode': mode, 'rotation': rotation,
                            'indexSelector': selector, 'decodedPixels': decoded, 'hardAlpha': hard,
                            'objective': objective, 'fitObjective': vs + ss,
                            'role': role, 'search': {'starts': starts, 'iterations': iterations},
                            'fullFrameProof': False}
    return sorted(results.values(), key=lambda r: (not r['hardAlpha']['passed'],
        r['hardAlpha']['alpha128ClassificationChanges'] if role == 'colour' else 0,
        r['objective'], r['payload']))
