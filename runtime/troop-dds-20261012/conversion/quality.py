"""Frame-local lossy-compression guard. No claim of native shader/GPU acceptance."""
import numpy as np
from mask_policy import CUTOFFS, MASK_POLICY

PALETTE = {
    'red': (.800, .109, .219), 'blue': (.058, .572, .831),
    'orange': (.945, .478, .121), 'yellow': (1., .823, .137),
    'purple': (.654, .156, .764), 'black': (.435, .435, .435),
    'light blue': (.274, .992, .984), 'green': (.301, .831, .129),
}
# Bounds are in byte/channel units and ratios. The alpha32 real-page calibration
# is recorded separately; these guards cannot approve the native displayed art.
LIMITS = {'alphaMax': 64, 'alphaMae': 2.0, 'alphaP99': 24,
          'matteMae': 5.0, 'matteP99': 40, 'matteMax': 128,
          'coverageDeltaRatio': .01, 'opaquePixelsErased': 0,
          'clearPixelsRaisedAbove64': 0,
          'weightedMaskMae': 3.0, 'weightedMaskP99': 24,
          'pairAlphaMax': 64, 'pairAlphaMae': 2.0}


def metrics(values):
    values = np.asarray(values, dtype=np.float32).ravel()
    if not len(values):
        return {'samples': 0, 'mae': 0., 'p99': 0., 'max': 0.}
    return {'samples': int(len(values)), 'mae': float(np.mean(values)),
            'p99': float(np.quantile(values, .99)), 'max': float(np.max(values))}


def shader_outputs(colour, mask, team, cutoff, vertex_alpha=1.):
    """CPU equation from the linked DXBC, not GPU sampling or native rendering."""
    c, m = colour.astype(np.float32) / 255., mask.astype(np.float32) / 255.
    t = np.clip(10. * (m[:, :, 1:2] + cutoff - 1.), 0., 1.)
    alpha = vertex_alpha * np.clip(c[:, :, 3:4] - t * t * (3. - 2. * t), 0., 1.)
    rgb = c[:, :, :3] * (1. - m[:, :, 0:1] + m[:, :, 0:1] * np.asarray(team, dtype=np.float32))
    return rgb, alpha


def cutaway_alpha(colour_alpha, mask_green, cutoff, vertex_alpha=1.):
    """Alpha-only equivalent; inputs are float32 planes already divided by255."""
    t = np.clip(10. * (mask_green + cutoff - 1.), 0., 1.)
    return vertex_alpha * np.clip(colour_alpha - t * t * (3. - 2. * t), 0., 1.)


def tinted_rgb(colour_rgb, mask_red, team):
    """Cutoff-independent RGB equivalent over normalized float32 planes."""
    return colour_rgb * (1. - mask_red + mask_red * np.asarray(team, dtype=np.float32))


def frame_report(original, decoded, mask_original=None, mask_decoded=None, palettes=False):
    a, b = original.astype(np.float32), decoded.astype(np.float32)
    alpha = metrics(np.abs(a[:, :, 3] - b[:, :, 3]))
    foreground = a[:, :, 3] >= 128
    decoded_foreground = b[:, :, 3] >= 128
    coverage = abs(int(foreground.sum()) - int(decoded_foreground.sum())) / max(1, int(foreground.sum()))
    erased = int(np.count_nonzero((a[:, :, 3] >= 224) & (b[:, :, 3] < 160)))
    raised = int(np.count_nonzero((a[:, :, 3] == 0) & (b[:, :, 3] > 64)))
    matte = {}
    for name, background in (('black', 0.), ('white', 255.)):
        pa = a[:, :, :3] * (a[:, :, 3:4] / 255.) + background * (1. - a[:, :, 3:4] / 255.)
        pb = b[:, :, :3] * (b[:, :, 3:4] / 255.) + background * (1. - b[:, :, 3:4] / 255.)
        matte[name] = metrics(np.abs(pa - pb)[(a[:, :, 3] > 0) | (b[:, :, 3] > 0)])
    result = {'alpha': alpha, 'coverageDeltaRatio': coverage, 'opaquePixelsErased': erased,
              'clearPixelsRaisedAbove64': raised, 'matte': matte}
    failures = []
    for metric, bound in (('max', 'alphaMax'), ('mae', 'alphaMae'), ('p99', 'alphaP99')):
        if alpha[metric] > LIMITS[bound]:
            failures.append(bound)
    if coverage > LIMITS['coverageDeltaRatio']:
        failures.append('coverageDeltaRatio')
    if erased or raised:
        failures.append('opaquePixelsErased' if erased else 'clearPixelsRaisedAbove64')
    for name, entry in matte.items():
        for metric, bound in (('mae', 'matteMae'), ('p99', 'matteP99'), ('max', 'matteMax')):
            if entry[metric] > LIMITS[bound]:
                failures.append(name + ':' + bound)
    if mask_original is not None:
        m, n = mask_original.astype(np.float32), mask_decoded.astype(np.float32)
        weight = a[:, :, 3] / 255.
        visible = a[:, :, 3] > 0
        channels = {name: metrics((np.abs(m[:, :, index] - n[:, :, index]) * weight)[visible])
                    for index, name in enumerate(('redTeamTint', 'greenChop', 'blue', 'alpha'))}
        result['maskVisibleWeighted'] = channels
        result['maskPolicySchema'] = MASK_POLICY['schema']
        result['maskUnreadChannelsDiagnosticOnly'] = ['blue', 'alpha']
        for name in ('redTeamTint', 'greenChop'):
            if (channels[name]['mae'] > LIMITS['weightedMaskMae']
                    or channels[name]['p99'] > LIMITS['weightedMaskP99']):
                failures.append('mask:' + name)
        cutoff_alpha, composites, alpha_planes = {}, {}, {}
        source_a, decoded_a = a[:, :, 3:4] / 255., b[:, :, 3:4] / 255.
        source_g, decoded_g = m[:, :, 1:2] / 255., n[:, :, 1:2] / 255.
        for cutoff in CUTOFFS:
            # Alpha is independent of team RGB. Measure all seven native material cutoffs on every frame.
            source_alpha = cutaway_alpha(source_a, source_g, cutoff)
            decoded_alpha = cutaway_alpha(decoded_a, decoded_g, cutoff)
            cutoff_alpha[str(cutoff)] = metrics(np.abs(source_alpha - decoded_alpha) * 255.)
            if palettes:
                alpha_planes[cutoff] = (source_alpha, decoded_alpha)
                composites[str(cutoff)] = {}
        if palettes:
            source_c, decoded_c = a[:, :, :3] / 255., b[:, :, :3] / 255.
            source_r, decoded_r = m[:, :, 0:1] / 255., n[:, :, 0:1] / 255.
            for name, team in PALETTE.items():
                source_rgb = tinted_rgb(source_c, source_r, team)
                decoded_rgb = tinted_rgb(decoded_c, decoded_r, team)
                for cutoff, (source_alpha, decoded_alpha) in alpha_planes.items():
                    composites[str(cutoff)][name] = {
                        background: metrics(np.abs(source_rgb * source_alpha + value * (1. - source_alpha)
                            - decoded_rgb * decoded_alpha - value * (1. - decoded_alpha)) * 255.)
                        for background, value in (('black', 0.), ('white', 1.))}
        result['sevenCutoffAlphaCPU'] = cutoff_alpha
        result['cutawayDiagnosticScope'] = 'CPU shader equation, vertexAlpha1; no new numerical hard gate or native acceptance'
        if palettes:
            result['eightPaletteCutawayCompositeCPU'] = composites
        proxies = {}
        for name, colour in PALETTE.items() if palettes else ():
            # Diagnostic proxy only: ordinary RGB tint interpolated by mask R.
            # The actual native TeamColour shader formula has not been executed.
            team = np.asarray(colour, dtype=np.float32)
            ra, rb = m[:, :, 0:1] / 255., n[:, :, 0:1] / 255.
            ca = a[:, :, :3] * ((1. - ra) + ra * team) * a[:, :, 3:4] / 255.
            cb = b[:, :, :3] * ((1. - rb) + rb * team) * b[:, :, 3:4] / 255.
            proxies[name] = metrics(np.abs(ca - cb)[visible])
        if palettes:
            result['eightPaletteTintProxy'] = proxies
            result['paletteScope'] = 'Palette values from committed native displayed-colour policy; tint formula is an offline proxy, not native shader execution'
    result['failures'] = sorted(set(failures))
    result['passed'] = not failures
    return result


def paired_alpha_report(normal_original, white_original, normal_decoded, white_decoded):
    before = normal_original[:, :, 3].astype(np.int16) - white_original[:, :, 3].astype(np.int16)
    after = normal_decoded[:, :, 3].astype(np.int16) - white_decoded[:, :, 3].astype(np.int16)
    result = {'originalAlphaDifference': metrics(np.abs(before)),
              'decodedAlphaDifference': metrics(np.abs(after)),
              'additionalPairDifference': metrics(np.abs(after - before))}
    delta = result['additionalPairDifference']
    result['passed'] = delta['max'] <= LIMITS['pairAlphaMax'] and delta['mae'] <= LIMITS['pairAlphaMae']
    return result
