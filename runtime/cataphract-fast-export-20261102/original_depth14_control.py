"""Default-off ORIGINAL-return/current-return depth diagnostic, not a renderer.

Two separate arm processes use the same named ordinary diagnostic owner. The
original all-tile capture deliberately lives until checked process exit; no
synthetic close, cleanup ACK, Main replacement or shared inventory is provided.
Only the known target's normalized F32 bits and real encoded words survive.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import time

# Depth-role authorization imports this module before the source witness seal.
# Keep its pure packet decoder resident before either arm can begin a film.
import native_packet_read

from ordinary_profiles import (ORIGINAL_DEPTH14 as _PROFILE, REFERENCE_RELATIVE,
    REFERENCE_BYTES, REFERENCE_SHA as REFERENCE_SHA256)

QUALIFICATION_SCOPE = _PROFILE.qualification
SAME_FILM_SCOPE = _PROFILE.films
TARGET = QUALIFICATION_SCOPE['target']
SITE = tuple(QUALIFICATION_SCOPE['targetNativeXY'])
FACE = QUALIFICATION_SCOPE['facing']
GROUP = tuple('core_' + armor + '_' + finish + black
    for armor in ('lamellar', 'scale') for finish in ('steel', 'fire_gilded')
    for black in ('', '_black')) + tuple('horse_' + coat for coat in
    ('Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White'))
MAX_INPUT = _PROFILE.output_cap


def need(value, reason):
    if not value:
        raise ValueError(reason)


def bits32(value):
    return struct.unpack('<I', struct.pack('<f', float(value)))[0]


def packet_sample(packet, decode):
    need(type(packet) is bytes and 16 <= len(packet) <= 2**20, 'Bounded immutable target packet')
    header, raw = decode(packet)  # Existing qualified production decoder.
    magic, w, h, x, y, scale, flags = struct.unpack('<4s6H', header)
    need(magic == b'CLY1' and scale == 2 and flags == 0 and 0 < w*h <= 131072
         and x <= SITE[0] < x+w and y <= SITE[1] < y+h, 'Known target in actual2x packet crop')
    offset = ((SITE[1]-y)*w + SITE[0]-x)*12
    return dict(width=w, height=h, origin=[x, y], scale=scale,
        cropXY=[SITE[0]-x, SITE[1]-y], rawByteOffset=offset,
        words=list(struct.unpack_from('<6H', raw, offset)), sha256=hashlib.sha256(packet).hexdigest())


def sample_fields(np, packet, arrays, decode, *, explicit_origin=None):
    """Consume an existing return synchronously; never retain arrays/views.

    ORIGINAL returns no array-origin metadata: encode has already alpha-trimmed
    its header. Recover the array origin from the actual active alpha bbox and
    validate the packet crop; do not reuse a packet-local index for the arrays.
    CURRENT supplies an explicit pre-encode origin, which must agree with this
    independent mapping. This maps coordinates, never reconstructs lost depth.
    """
    need(type(arrays) in (tuple, list) and len(arrays) == 3, 'Existing normalized return triple')
    rgba, depth, team = arrays
    need(all(type(a) is np.ndarray and a.dtype == np.float32 for a in arrays)
         and rgba.ndim == 3 and rgba.shape[2] == 4 and depth.shape == team.shape == rgba.shape[:2]
         and 0 < depth.size <= 2**21, 'Exact bounded normalized float32 fields')
    stored = packet_sample(packet, decode)
    yy, xx = np.nonzero(rgba[:, :, 3] > 0)
    need(len(xx) > 0, 'Covered normalized target component')
    left, top = int(xx.min()), int(yy.min())
    need((int(xx.max())-left+1, int(yy.max())-top+1) == (stored['width'], stored['height']),
         'Actual encoded alpha bbox differs from returned fields')
    origin = (stored['origin'][0]-left, stored['origin'][1]-top)
    if explicit_origin is not None:
        need(type(explicit_origin) in (tuple, list) and tuple(explicit_origin) == origin,
             'Explicit current array origin differs from actual alpha/header mapping')
    x, y = SITE[0]-origin[0], SITE[1]-origin[1]
    need(0 <= x < depth.shape[1] and 0 <= y < depth.shape[0], 'Known target in actual returned arrays')
    values = (*rgba[y, x], depth[y, x], team[y, x])
    need(all(np.isfinite(v) for v in values) and values[3] > 0 and 0 < values[4] < 65.534
         and 0 <= values[5] <= values[3]+.002, 'Finite covered normalized target scalars')
    # Exact frozen F32 multiplication and nearest-even packing on this SAME
    # observed scalar. Existing CPU controls also call actual production packers.
    scaled = np.asarray([values[4]], dtype=np.float32)*1000
    need(scaled.dtype == np.float32, 'Frozen original product must remain float32')
    expected = list(struct.unpack('<5H', np.asarray((*values[:4], min(values[5], values[3])), dtype='<f2').tobytes()))
    expected.append(int(np.rint(scaled).clip(0, 65534).astype(np.uint16)[0]))
    need(stored['words'] == expected, 'Real returned packet differs from its observed normalized F32 input')
    return dict(nativeXY=list(SITE), normalizedF32Bits=[bits32(v) for v in values],
        normalizedDepthMetres=float(values[4]), originalF32ScaledBits=bits32(scaled[0]),
        actualStoredWords=stored['words'], packet=stored, arrayOrigin=list(origin), arrayXY=[x, y],
        retainedFullFields=False, normalizedFieldsOwnedByCaller=True)


def _retain_target_packet(out, label, packet, expected_sha):
    """Keep the existing validated encoded bytes, never rerender/re-encode.

    The four fixed artifacts are each strictly below1MiB, hence below4MiB in
    total inside the unchanged96MiB numeric census. They witness only TARGET,
    not all14 components, a complete bank or image-quality equivalence.
    """
    need(label in ('O','O2','C','C2') and type(packet)is bytes and 16<=len(packet)<2**20,
         'One fixed bounded TARGET packet required')
    need(hashlib.sha256(packet).hexdigest()==expected_sha,'TARGET packet differs from validated sample')
    out=Path(out);need(out.is_dir() and not out.is_symlink() and out.resolve()==out,'Existing exact owned numeric output required')
    path=out/('TARGET_'+label+'.cly')
    with path.open('xb') as stream:
        need(stream.write(packet)==len(packet),'Short TARGET artifact write')
        stream.flush();os.fsync(stream.fileno())
    need(path.stat().st_size==len(packet) and hashlib.sha256(path.read_bytes()).hexdigest()==expected_sha,
         'TARGET artifact readback differs')
    return dict(path=str(path),bytes=len(packet),sha256=expected_sha)


def original_return(np, result, decode, *, packet_sink=None):
    need(type(result) is dict and tuple(result) == GROUP, 'Exact complete original14 return order')
    total = 0
    for key, value in result.items():
        need(type(value) in (tuple, list) and len(value) == 3, 'Original (packet,info,fields) return')
        packet, info, arrays = value
        need(type(packet) is bytes and type(info) is dict and info['case'] == key
             and info['phase'] == 0 and info['facing'] == FACE and info['batch_count'] == 14
             and info['tile_wh'] == [1536, 765], 'Actual original full-film identity/extent')
        need(type(arrays) in (tuple, list) and len(arrays) == 3
             and all(type(a) is np.ndarray and a.dtype == np.float32 for a in arrays),
             'Actual original normalized arrays')
        total += len(packet) + sum(a.nbytes for a in arrays)
    need(total <= MAX_INPUT, 'Original returned packet/field working set exceeds96MiB')
    sample=sample_fields(np, result[TARGET][0], result[TARGET][2], decode)
    if packet_sink is not None:sample['targetPacketArtifact']=packet_sink(result[TARGET][0],sample['packet']['sha256'])
    return sample


def current_return(np, records, timing, encode, decode, *, packet_sink=None):
    entries = tuple(key+'__face_2' for key in GROUP)
    need(type(records) is dict and tuple(records) == entries and timing['arm'] == 'pbr2x'
         and timing['entries'] == 14 and (timing['width'], timing['height']) == (1536, 765)
         and timing['transport'] == 'direct', 'Actual complete current original-layout14 return')
    need(sum(a.nbytes for row in records.values() for a in (row['rgba'], row['depth'], row['team'])) <= MAX_INPUT,
         'Current returned normalized working set exceeds96MiB')
    row = records[TARGET+'__face_2']
    packet, info = encode(row['rgba'], row['depth'], row['team'], row['origin'])
    need(info['scale'] == 2, 'Actual selected current encoder scale')
    sample=sample_fields(np, packet, (row['rgba'], row['depth'], row['team']), decode,
        explicit_origin=row['origin'])
    if packet_sink is not None:sample['targetPacketArtifact']=packet_sink(packet,sample['packet']['sha256'])
    return sample


def compare_rows(original, current):
    """Bounded parent-side data join AFTER each arm's checked retirement."""
    need(type(original) is list and type(current) is list and len(original) == len(current) == 2,
         'Exactly two scalar observations from each separate arm')
    need(tuple(row.get('label') for row in original) == ('O', 'O2')
         and tuple(row.get('label') for row in current) == ('C', 'C2'), 'Exact ordered arm labels')
    for row in original+current:
        need(row.get('nativeXY') == list(SITE) and len(row.get('normalizedF32Bits', ())) == 6
             and all(type(v) is int and 0 <= v < 2**32 for v in row['normalizedF32Bits'])
             and len(row.get('actualStoredWords', ())) == 6
             and all(type(v) is int and 0 <= v < 65536 for v in row['actualStoredWords']),
             'Exact detached target bits/words in arm join')
    artifacts=[row.get('targetPacketArtifact') for row in original+current]
    if any(value is not None for value in artifacts):
        need(all(type(value)is dict and set(value)=={'path','bytes','sha256'}
             and type(value['path'])is str and Path(value['path']).is_absolute()
             and Path(value['path']).name=='TARGET_'+row['label']+'.cly'
             and type(value['bytes'])is int and 16<=value['bytes']<2**20
             and value['sha256']==row['packet']['sha256']
             for row,value in zip(original+current,artifacts)), 'All four exact TARGET artifact pins or none required')
        need(sum(value['bytes'] for value in artifacts)<4*2**20,'TARGET artifact aggregate exceeds4MiB')
    comparisons = []
    for a, b in zip(original, current):
        same = a['normalizedF32Bits'] == b['normalizedF32Bits']
        depth_same = a['normalizedF32Bits'][4] == b['normalizedF32Bits'][4]
        words_same = a['actualStoredWords'] == b['actualStoredWords']
        crop_same = all(a['packet'][key] == b['packet'][key] for key in ('width', 'height', 'origin', 'scale'))
        comparisons.append(dict(normalizedFieldsExact=same, normalizedDepthExact=depth_same, cropMetadataExact=crop_same,
            storedWordsExact=words_same, originalCode=a['actualStoredWords'][5],
            currentCode=b['actualStoredWords'][5], firstObservedDifference=
                'return-crop' if not crop_same else 'normalized-depth-F32' if not depth_same else 'normalized-other-F32' if not same
                else 'encoded-words' if not words_same else 'none-at-target'))
    return dict(originalRepeatExact=original[0]['normalizedF32Bits'] == original[1]['normalizedF32Bits']
                and original[0]['actualStoredWords'] == original[1]['actualStoredWords'],
        currentRepeatExact=current[0]['normalizedF32Bits'] == current[1]['normalizedF32Bits']
                and current[0]['actualStoredWords'] == current[1]['actualStoredWords'], comparisons=comparisons,
        qualityCredit=False, originalHistoricalRawReconstructed=False)


def _settings(cap):
    cy = cap.s.cycles
    need(cap.phase == 0 and cy.samples == 64 and cy.seed == 0 and not cy.use_animated_seed
         and not cy.use_adaptive_sampling and not cy.use_denoising, 'Exact phase0/seed0/64sample settings')
    return dict(samples=64, seed=0, sourceFrame=0, cameraMatrix=[list(map(float, row)) for row in cap.cam.cam.matrix_world],
        cameraBasis={name: list(map(float, getattr(cap.cam, name))) for name in ('right', 'up', 'd')},
        canvas=[int(cap.cam.W), int(cap.cam.H)], pixelsPerMetre=float(cap.cam.ppm),
        actorAndMaterialSourceGuardRequired=True, completeNativeInputIdentityProven=False)


def _reference(report, decode):
    pin = report.get('original_depth14_reference')
    need(type(pin) is dict and pin.get('bytes') == REFERENCE_BYTES and pin.get('sha256') == REFERENCE_SHA256,
         'Exact known failing historical reference required')
    with Path(pin['path']).open('rb') as stream:
        data = stream.read(REFERENCE_BYTES+1)
    need(len(data) == REFERENCE_BYTES and hashlib.sha256(data).hexdigest() == REFERENCE_SHA256,
         'Known historical reference bytes changed')
    row = packet_sample(data, decode)
    need(row['words'][5] == 29106, 'Known historical target association changed')
    return dict(pin=pin, targetNativeXY=list(SITE), storedWords=row['words'], releaseQualityBlocked=True)


def create_current_capture(item, scratch, *, full_inventory=False, **kwargs):
    from functools import partial
    from hybrid_batch import FullHybridFaceBatchCapture
    from original_facing_group import OriginalFacingGroupPlanner
    from native_packet import encode
    need(full_inventory is True and kwargs.get('max_contexts') == 30, 'Complete current source inventory')
    return FullHybridFaceBatchCapture(item, scratch, **dict(kwargs, encoder=partial(encode,
        original_facing_groups=True, compression_level=1), max_pixels=2**21, tile_width=1536,
        plan_policy=OriginalFacingGroupPlanner))


def _restore_current(cap, saved, camera, report):
    """Attempt the three existing restores; preserve primary and cleanup errors."""
    prior = sys.exc_info()[1]
    errors = []
    try:
        if saved is not None: cap._field_layout(saved)
    except BaseException as error:
        errors.append('current field layout: '+repr(error))
    try:
        cap.restore_single()
    except BaseException as error:
        errors.append('current visibility: '+repr(error))
    try:
        camera.restore()
    except BaseException as error:
        errors.append('current camera: '+repr(error))
    report['cleanup_errors'].extend(errors)
    if errors and prior is None:
        raise RuntimeError('; '.join(errors))


def _repeat_gpu_entry(check, query, report, first, *, idle_proof=None):
    """Fresh fixed live-floor observation for a guarded same-scene repeat only.

    The strict sampler validates its executable, GPU and counters before its
    three recoverable startup predicates. Preserve the observation and reason;
    do not claim new-scene admission, reserved VRAM or owned utilization. Callers
    bind a completed guarded first film and the same Scene object/native pointer.
    Parent source/identity/CPU/conflict/pressure/continuous-VRAM guards stay live.
    """
    from catalogue_slice_probe import GpuEntryDeferred
    check('before_resident_repeat_gpu_query')
    began=time.perf_counter();reason=None
    report.update(state='checking-resident-continuation',startup_admission=False,queries=1)
    try:
        sample=query(timeout=1.)
    except GpuEntryDeferred as error:
        if not (error.recoverable is True and error.wait_exhausted is False and error.reason in
                ('busy-and-low-headroom','GPU-busy','insufficient-VRAM-headroom')):
            raise
        sample=error.sample;reason=error.reason
    queried=time.perf_counter()
    need(0<=queried-began<=1.,'Resident repeat GPU query exceeded freshness bound')
    need(type(first)is dict and type(first.get('executable'))is dict and type(first.get('name'))is str
         and all(type(first.get(k))is int for k in ('totalMiB','freeMiB','utilizationPercent'))
         and first['totalMiB']>=first['freeMiB']>=8192
         and 0<=first['utilizationPercent']<=(15 if idle_proof is None else 100),
         'Resident repeat requires first-film admission in this arm')
    if idle_proof is not None:
        report['gpu_scheduling']=idle_proof.validate_first(first)
    need(type(sample)is dict
         and sample.get('executable')==first['executable'] and sample.get('name')==first.get('name')
         and type(sample.get('totalMiB'))is int and sample['totalMiB']==first.get('totalMiB')
         and all(type(sample.get(k))is int for k in ('freeMiB','utilizationPercent'))
         and 0<=sample['freeMiB']<=sample['totalMiB'] and 0<=sample['utilizationPercent']<=100,
         'Resident repeat GPU/query identity or counters changed')
    need(type(sample.get('seconds'))in(int,float) and math.isfinite(sample['seconds'])
         and 0<=sample['seconds']<=1.,'Resident repeat GPU sample is stale or unbounded')
    need(sample['freeMiB']>=2048,'Resident repeat fell below fixed2GiB live VRAM floor')
    check('after_resident_repeat_gpu_query');ended=time.perf_counter()
    need(0<=ended-began<=1.,'Resident repeat GPU observation aged before continuation')
    report.update(state='resident-continuation',
        minimum_free_MiB=2048,startup_predicate_rejection=reason,
        query_seconds=queried-began,observation_age_seconds=ended-began,
        sample=json.loads(json.dumps(sample,allow_nan=False)),
        scope='One same-scene continuation observation; no exclusive ownership or VRAM reservation credit')
    return sample


def run_original(item, prepared, native_scratch, np, bpy, cycles, out, *, check,
        verify_sources, reference, recipe, metadata, progress, stage, gpu_check, report, target_getters, idle_proof=None):
    """Original frozen batch/return; capture retirement is PROCESS EXIT only."""
    from actor_same_film_probe import wait_gpu_entry
    from hybrid_batch import staged
    from image_residency import ImageResidency
    from assembly_probe import shadow_catalog
    from native_packet_read import decode
    cache = staged.efficient.speed_capture.cache
    capture_type = cache.LowMemoryCapture
    frozen = cache.frozen
    need(capture_type.batch is frozen.TiledCapture.batch and capture_type.snapshot is frozen.TiledCapture.snapshot,
         'Existing cache-only adapter must retain the actual original snapshot/batch bodies')
    cap = None; images = None; getter_attempted = False
    state = dict(schema='cat-original-depth14-result/1', arm='original', rows=[], jobs=[], actual_bpy_jobs=0,
        numeric_observation_complete=False, worker_retirement_required=True,
        cleanup=dict(complete=False, pendingProcessExit=True, remaining_owned_resources=None),
        originalCacheAdapter='frozen-all-tiles-clean-cache-v1', qualityCredit=False)
    report['original_depth14'] = state
    try:
        check('before_original_constructor'); verify_sources('before-construction')
        extra, unused = shadow_catalog()
        cap = capture_type(item, native_scratch, extra=extra, mask_mode='native', **prepared)
        identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
        images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys, lambda: bpy.context.scene,
            materials_getter=lambda: bpy.data.materials, main_identity=identity, max_trees=4096)
        state['imageBefore'] = images.begin_bookend()
        need(not state['imageBefore']['unknown_graphs'] and state['imageBefore']['graph_inventory']['inventory_complete'],
             'Complete original image graph guard')
        verify_sources('after-construction')
        check('before_original_snapshot'); cap.snapshot(0)
        group = tuple(key for key in cap.cases if not key.startswith('shadow_'))
        need(len(group) == 74 and group[:14] == GROUP, 'Actual frozen original full inventory/group order')
        state['knownReference'] = _reference(report, decode)
        scene=cap.s;scene_pointer=scene.as_pointer();first_sample=None;first_verified=False
        need(type(scene_pointer)is int and scene_pointer>0,'Exact original Scene pointer required')
        for label in ('O', 'O2'):
            check('before_'+label); verify_sources('before_'+label); reference.frozen_sources(recipe)
            need(not tuple(Path(native_scratch).glob('current_*.exr')), 'Fresh owned original EXR leaves before film')
            state.setdefault('entry', {})[label] = {}
            need(cap.s is scene and scene.as_pointer()==scene_pointer,'Original repeat Scene identity changed')
            if label=='O':
                first_sample=wait_gpu_entry(check,gpu_check,state['entry'][label],**({} if idle_proof is None else dict(idle_proof=idle_proof)))
            else:
                need(first_verified and state['actual_bpy_jobs']==1 and len(state['rows'])==1
                     and state['rows'][0]['label']=='O','Original repeat requires one decoded guarded first film')
                _repeat_gpu_entry(check,gpu_check,state['entry'][label],first_sample,**({} if idle_proof is None else dict(idle_proof=idle_proof)))
            need(cap.s is scene and scene.as_pointer()==scene_pointer,'Original Scene changed during GPU admission')
            if label=='O2':state['entry'][label]['same_scene_verified']=True
            nonce = str(__import__('os').getpid())+'-'+str(time.time_ns())
            state['jobs'].append(dict(label=label, nonce=nonce))
            print('CAT_CATALOGUE_FILM_BEGIN '+nonce, file=sys.stderr, flush=True)
            returned = None
            try:
                with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
                    returned = cap.batch(list(GROUP), FACE)
                state['actual_bpy_jobs'] += 1
                print('CAT_CATALOGUE_FILM_END '+nonce, file=sys.stderr, flush=True)
                row = original_return(np, returned, decode,packet_sink=lambda packet,digest:
                    _retain_target_packet(out,label,packet,digest)); row.update(label=label, settings=_settings(cap))
                state['rows'].append(row)
            finally:
                if returned is not None: returned.clear()
            need(not tuple(Path(native_scratch).glob('current_*.exr')), 'Original reader must consume/delete its own EXR intermediates')
            state['sourceAfter'+label] = cap.verify(); reference.frozen_sources(recipe)
            state['imageAfter'+label] = images.finish_bookend()
            need(state['imageAfter'+label]['preserved'] is True, 'Original source image/node/payload guard')
            verify_sources('after_'+label); check('after_'+label)
            first_verified=True
        state['numeric_observation_complete'] = True
        return state
    finally:
        # Deliberately do not delete/relabel an original all-tile capture. The
        # parent must prove this process and its owned tree empty before C START.
        pending_error = sys.exc_info()[1]
        final_errors = []
        if cap is not None:
            try:
                state['finalSourceGuard'] = cap.verify()
                reference.frozen_sources(recipe); verify_sources('original_final_source')
                if images is not None:
                    state['finalImageGuard'] = images.finish_bookend()
                    need(state['finalImageGuard']['preserved'] is True, 'Final original image/node/payload guard')
            except BaseException as error:
                final_errors.append('original final source/image: '+repr(error))
            try:
                getter_attempted = True
                report['target_original_getters'] = target_getters.close(cache_keys=cap.images.keys)
            except BaseException as error:
                final_errors.append('original target metadata: '+repr(error))
        state['targetGetterCloseAttempted'] = getter_attempted
        report['cleanup_errors'].extend(final_errors)
        if final_errors and pending_error is None:
            raise RuntimeError('; '.join(final_errors))


def run_current(cap, np, bpy, cycles, out, *, check, guard, stage, gpu_check, report, idle_proof=None):
    """Two current full-original-layout films; existing driver owns cap.close."""
    from actor_same_film_probe import wait_gpu_entry
    from original_facing_group import OriginalFacingGroupPlanner
    from render_catalog import SourceRenderCatalog
    from view_batch import plan_batches
    from native_scale_probe import PixelScale
    from pool_readback import DirectPoolReadback
    from native_packet_read import decode
    need(cap.full_source is True and cap.phase == 0 and cap.plan_policy is OriginalFacingGroupPlanner
         and type(cap.render_catalog) is SourceRenderCatalog, 'Actual current original-layout capture')
    camera = PixelScale(cap); saved = None
    state = dict(schema='cat-original-depth14-result/1', arm='current', rows=[], jobs=[], actual_bpy_jobs=0,
        numeric_observation_complete=False, worker_retirement_required=False, qualityCredit=False)
    report['original_depth14'] = state
    state['knownReference'] = _reference(report, decode)
    try:
        cap.restore_single(); camera.set(2)
        boxes = cap._boxes(tuple(cap.entry_views))
        schedule = OriginalFacingGroupPlanner(cap.render_keys, cap.entry_views, boxes, plan_batches,
            full_source=True, mode='pbr2x', max_contexts=30, max_pixels=2**21)
        selected = [film for film in schedule.films if film.group == 0 and film.facing == FACE]
        need(len(selected) == 1 and selected[0].cases == GROUP, 'One unchanged original14 face2 plan')
        film = selected[0]; entries = tuple(row[0] for row in film.plan.placements)
        need(entries == tuple(key+'__face_2' for key in GROUP) and (film.plan.width, film.plan.height) == (1536, 765),
             'Actual current full-film membership/order/extent')
        cap._stage_pool(entries); saved = cap._field_layout()
        scene=cap.s;scene_pointer=scene.as_pointer();first_sample=None;first_verified=False
        need(type(scene_pointer)is int and scene_pointer>0,'Exact current Scene pointer required')
        with DirectPoolReadback(cap, 'pbr2x', guard) as owner:
            for label in ('C', 'C2'):
                check('before_'+label); state.setdefault('entry', {})[label] = {}
                need(cap.s is scene and scene.as_pointer()==scene_pointer,'Current repeat Scene identity changed')
                if label=='C':
                    first_sample=wait_gpu_entry(check,gpu_check,state['entry'][label],**({} if idle_proof is None else dict(idle_proof=idle_proof)))
                else:
                    need(first_verified and state['actual_bpy_jobs']==1 and len(state['rows'])==1
                         and state['rows'][0]['label']=='C','Current repeat requires one decoded guarded first film')
                    _repeat_gpu_entry(check,gpu_check,state['entry'][label],first_sample,**({} if idle_proof is None else dict(idle_proof=idle_proof)))
                need(cap.s is scene and scene.as_pointer()==scene_pointer,'Current Scene changed during GPU admission')
                if label=='C2':state['entry'][label]['same_scene_verified']=True
                nonce = str(__import__('os').getpid())+'-'+str(time.time_ns())
                state['jobs'].append(dict(label=label, nonce=nonce))
                print('CAT_CATALOGUE_FILM_BEGIN '+nonce, file=sys.stderr, flush=True)
                records = None
                try:
                    with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
                        records, timing = cap._render_arm(film.plan, boxes, 'pbr2x', {entry:i for i,entry in enumerate(entries)})
                    state['actual_bpy_jobs'] += 1
                    print('CAT_CATALOGUE_FILM_END '+nonce, file=sys.stderr, flush=True)
                    row = current_return(np, records, timing, cap.encode, decode,packet_sink=lambda packet,digest:
                        _retain_target_packet(out,label,packet,digest))
                    row.update(label=label, settings=_settings(cap)); state['rows'].append(row)
                finally:
                    if records is not None: records.clear()
                guard(); check('after_'+label)
                first_verified=True
        state['readbackOwner'] = owner.record
        state['numeric_observation_complete'] = True
        return state
    finally:
        _restore_current(cap, saved, camera, report)


def _closed_arm_bytes(record, maximum):
    """Check detached bounded bytes; this pure reader never opens an input path."""
    need(type(record) is dict and set(record) == {'pin','raw'}, 'Pinned detached evidence bytes required')
    pin,raw=record['pin'],record['raw']
    need(type(pin) is dict and set(pin)=={'path','bytes','sha256'}
         and type(pin['path']) is str and len(pin['path'])<=2048 and Path(pin['path']).is_absolute()
         and type(pin['bytes']) is int and type(raw) is bytes and 0<len(raw)<=maximum
         and len(raw)==pin['bytes'] and type(pin['sha256']) is str
         and hashlib.sha256(raw).hexdigest()==pin['sha256'], 'Detached evidence pin differs from actual bytes')
    return raw


def _closed_arm_json(record):
    def unique(pairs):
        value={}
        for key,item in pairs:
            need(key not in value, 'Duplicate closed-arm evidence key')
            value[key]=item
        return value
    def nonfinite(value):raise ValueError('Nonfinite closed-arm evidence JSON')
    value=json.loads(_closed_arm_bytes(record,2**20),object_pairs_hook=unique,parse_constant=nonfinite)
    need(type(value) is dict, 'Closed-arm evidence must be an object')
    return value


def closed_arm_checkpoint(evidence):
    """Validate one normally closed two-film observation, never launch authority.

    Inputs are detached actual JSON/log/packet bytes with their producer pins.
    The caller retains those original files; this function does no I/O, native
    query, rendering, mutation or publication. Only fixed single-arm profiles
    qualify. Failed/cancelled/reconciled paired runs never become checkpoints.
    Original actor cleanup stays pending in its historical report: the exact
    parent/renderer terminal proof below, not a rewritten ACK, resolves exit.
    Root/owner proof is historical producer evidence, not independent current
    OS attestation. This yields TARGET numeric evidence only, no quality credit.
    """
    from ordinary_profiles import profile_for_scope,exact
    from native_packet_read import decode
    from catalogue_slice_probe import parse_native_log
    need(type(evidence) is dict and set(evidence) in (
        {'documents','stderr','packets'},{'documents','stderr','packets','predecessor'}), 'Exact closed-arm evidence domain')
    documents=evidence['documents']
    need(type(documents) is dict and set(documents)=={'root','materialization','command','scope','owner','supervision','actor'}
         and sum(len(row.get('raw',b'')) for row in documents.values())<=4*2**20,
         'Seven bounded actual closed-arm documents required')
    values={key:_closed_arm_json(row) for key,row in documents.items()}
    root,mat,command,scope,owner,supervision,actor=(values[key] for key in
        ('root','materialization','command','scope','owner','supervision','actor'))
    pins={key:row['pin'] for key,row in documents.items()}
    profile=profile_for_scope(scope);arm=profile.split_arm
    need(arm is not None and exact(scope.get('limits'),profile.limits), 'Fixed standard single-arm checkpoint only')
    need(('predecessor' in evidence)==(arm=='current'), 'Only current consumes a closed original checkpoint')
    source=scope['sourceRef']
    need(type(source) is str and len(source)==40 and all(c in '0123456789abcdef' for c in source)
         and root.get('sourceRef')==mat.get('sourceRef')==owner.get('sourceRef')==actor.get('source_ref')==source,
         'One exact immutable closed-arm source cohort required')
    project=Path(scope['owner']['entry']['path']).parents[2]
    profile.validate_hold(mat['releasedHold'],scope,project)
    need(mat.get('schema')=='ordinary-materialization/1' and mat.get('scopePin')==pins['scope']
         and exact(mat.get('sourcePins'),scope.get('sourcePins'))
         and mat['releasedHold'].get('authoritySource')==mat['releasedHold'].get('runtimeSourceRef')==mat['releasedHold'].get('actorSourceRef')==source
         and mat.get('commandPin')==pins['command'] and mat.get('launcherResultPath')==pins['root']['path']
         and root.get('materializationPin')==pins['materialization'] and root.get('launcherPin')==mat.get('launcherPin')
         and root.get('schema')=='ordinary-root-launch-result/1'
         and root.get('passed') is True and root.get('ownedClosureComplete') is True
         and root.get('withinWholeDeadline') is True and root.get('tokenReleased') is True
         and not any(key in root for key in ('failure','error','reconciled','reconciliation')),
         'Only exact linked successful Root output qualifies; restoration is not completion')
    closure=root.get('closure',{});terminal=closure.get('workerTerminal',{});empty=closure.get('normalEmpty',{})
    need(closure.get('originalJobClose',{}).get('closeSucceeded') is True
         and closure['originalJobClose'].get('originalHandleInvalidated') is True
         and closure['originalJobClose'].get('duplicateJobHandleCreated') is False
         and closure.get('retainedMembersComplete') is True and closure.get('heldProofHandlesClosed') is True
         and closure.get('watchdogStopped') is True
         and all(terminal.get(key) is True for key in ('identityExact','signaled','handleClosed'))
         and type(terminal.get('exitCode')) is int and terminal['exitCode']==0
         and empty.get('complete') is True and empty.get('empty') is True and empty.get('pids')==[]
         and not closure.get('cancelTerminal'), 'Normally closed complete Root roster required')
    profile.validate_retirement(empty['retained'],terminal['identity'])
    need(exact(empty.get('snapshot'),empty['retained']['emptyJobSnapshot']), 'Root empty snapshot association differs')
    argv=command.get('command',[])
    need(type(argv) is list and len(argv)==11 and argv[:5]==[
        scope['executables'][0]['path'],'-I','-B',scope['owner']['entry']['path'],profile.cli]
         and argv[5:9]==['--scope',pins['scope']['path'],'--scope-sha',pins['scope']['sha256']]
         and argv[9]=='--run-root' and Path(argv[10]).is_absolute()
         and command.get('cwd')==str(project) and pins['owner']['path']==str(Path(argv[10])/'RESULT.json'),
         'Exact single-arm command/result association required')
    need(owner.get('schema')==profile.protocol('owner-result') and owner.get('scope')==pins['scope']
         and exact(owner.get('selection'),profile.selection) and exact(owner.get('limits'),profile.limits)
         and owner.get('passed') is True and owner.get('outerJobCloseCompleted') is True
         and owner.get('outerJobCloseError') is None and owner.get('watchdogStopped') is True
         and not any(key in owner for key in ('failure','closureFailure','controllerCloseFailure','memberCloseFailure'))
         and owner.get('workloadSequence')==[arm] and type(owner.get('arms')) is list and len(owner['arms'])==1,
         'One successful complete owner arm required')
    observed=owner['arms'][0];paths=profile.arm_paths(scope['paths'],arm)
    need(observed.get('arm')==arm and observed.get('supervision')==pins['supervision']
         and observed.get('actor')==pins['actor']
         and pins['supervision']['path']==str(paths['out'].parent/'SUPERVISION.json')
         and pins['actor']['path']==str(paths['out']/'ACTOR_SAME_FILM.json'), 'Exact actual arm output paths required')
    retired=observed['closure'];renderer=retired['rendererIdentity']
    profile.validate_retirement(retired,renderer)
    need(supervision.get('pid')==renderer['pid'] and supervision.get('ownedJobCloseCompleted') is True
         and supervision.get('cleanupErrors')==[] and type(supervision.get('exitCode')) is int and supervision['exitCode']==0,
         'Successful exact renderer supervision required')
    state=actor.get('original_depth14',{});labels=['O','O2'] if arm=='original' else ['C','C2']
    witness=actor.get('final_source',{})
    need(witness.get('schema')=='cat-fast-action-source-witness/1' and witness.get('complete') is True
         and witness.get('stage')=='final-close' and witness.get('construction_verified') is True
         and witness.get('newly_authenticated_helpers')==[]
         and type(witness.get('source_files')) is dict and 0<len(witness['source_files'])<=256
         and exact(witness['source_files'],actor.get('source_files')), 'Exact final constructed source witness required')
    admitted={row['path']:dict(bytes=row['bytes'],sha256=row['sha256']) for row in scope['sourcePins']}
    need(all(admitted.get(str(project/relative))==row for relative,row in witness['source_files'].items()),
         'Executed source witness differs from admitted closure')
    need(actor.get('depth_arm')==arm and actor.get('experiment_complete') is True
         and actor.get('numeric_observation_complete') is True and actor.get('errors')==[] and actor.get('cleanup_errors')==[]
         and actor.get('yielded_for_memory') is False and actor.get('gpu_deferred') is False
         and actor.get('phase_credit') is False and actor.get('quality_equivalence_verified') is False
         and state.get('arm')==arm and state.get('numeric_observation_complete') is True
         and type(state.get('actual_bpy_jobs')) is int and state['actual_bpy_jobs']==2
         and type(state.get('rows')) is list and [row.get('label') for row in state['rows']]==labels
         and type(state.get('jobs')) is list and [job.get('label') for job in state['jobs']]==labels,
         'Exactly two completed decoded arm observations required')
    if arm=='original':
        need(actor.get('complete') is False and actor.get('worker_retirement_required') is True
             and actor.get('cleanup',{}).get('pendingProcessExit') is True
             and all(state.get(key,{}).get('preserved') is True for key in ('imageAfterO','imageAfterO2','finalImageGuard')),
             'Original pending-exit report must retain all image bookends and resolve only through parent proof')
    else:
        need(actor.get('complete') is True and actor.get('cleanup',{}).get('complete') is True
             and actor.get('cleanup',{}).get('remaining_owned_resources')==0
             and actor.get('image_after',{}).get('preserved') is True,
             'Current complete cleanup and final image bookend required')
    association=actor.get('closed_arm_inputs',{})
    need(association.get('schema')=='cat-depth14-closed-arm-inputs/1' and association.get('arm')==arm
         and exact(association.get('qualification'),profile.qualification) and exact(association.get('films'),profile.films)
         and type(association.get('recipe')) is dict and association['recipe'].get('action',{}).get('action')=='lance_walk',
         'Actual selected recipe/context association required')
    preparation=actor.get('prepared_cache',{})
    need(preparation.get('schema')=='cat-prepared-production-hit/1' and type(preparation.get('validated_gets')) is int
         and preparation['validated_gets']==1 and preparation.get('discovery_blocked') is True
         and preparation.get('scene_identity_unchanged') is True and preparation.get('cache',{}).get('hit') is True,
         'Actual fresh single validated preparation hit required')
    final_log=_closed_arm_bytes(evidence['stderr'],8*2**20)
    need(evidence['stderr']['pin']['path']==str(paths['out'].parent/'stderr.log'), 'Actual same-arm native log required')
    sampling=actor.get('native_sampling',[]);jobs=state['jobs']
    need(type(sampling) is list and len(sampling)==2, 'Two native sampling proofs required')
    prefix_bytes=sampling[0].get('log_bytes')
    need(type(prefix_bytes) is int and 0<prefix_bytes<=len(final_log)
         and all(row.get('log_bytes')==prefix_bytes and row.get('log_sha256')==sampling[0].get('log_sha256') for row in sampling),
         'One exact actor-recorded bounded native log prefix required')
    # Actor sampling precedes final cleanup/exit. Authenticate its produced
    # prefix, not an invented whole-file claim; later bytes earn no film credit.
    log=final_log[:prefix_bytes]
    need(hashlib.sha256(log).hexdigest()==sampling[0].get('log_sha256'), 'Actor-recorded native log prefix changed')
    devices=actor.get('gpu_selection',{}).get('devices',[])
    active=[device for device in devices if type(device) is dict and device.get('use') is True]
    need(len(active)==1 and active[0].get('type')=='OPTIX' and active[0].get('name')=='NVIDIA GeForce RTX 3080 Ti'
         and type(active[0].get('id')) is str and bool(active[0]['id']), 'One exact actual OptiX device required')
    expected_device=active[0]['name']+' (OptiX) ['+active[0]['id']+']'
    replayed=[parse_native_log(log,active[0]['id'],job['nonce'],**({} if index==0 else
        dict(prior_nonce=jobs[0]['nonce']))) for index,job in enumerate(jobs)]
    need(exact(replayed,sampling), 'Saved native sampling differs from actual bounded log replay')
    for index,row in enumerate(sampling):
        nonce=jobs[index]['nonce'];parts=nonce.split('-')
        need(len(parts)==2 and parts[0]==str(renderer['pid']) and parts[1].isdigit() and int(parts[1])>0
             and row.get('verified') is True and type(row.get('samples')) is int and row['samples']==64
             and row.get('nonce')==nonce
             and row.get('device')==expected_device
             and row.get('log_bytes')==len(log) and type(row.get('sampling_seconds')) in (int,float)
             and math.isfinite(row['sampling_seconds']) and 0<row['sampling_seconds']<=300,
             'Exact same-process finite native64 sampling proof required')
    need(int(jobs[0]['nonce'].split('-')[1])<int(jobs[1]['nonce'].split('-')[1])
         and sampling[0].get('device')==sampling[1].get('device')
         and sampling[1].get('pipeline_initialization',{}).get('prior_nonce')==jobs[0]['nonce']
         and sampling[1]['pipeline_initialization'].get('prior')==sampling[0], 'Exact prior-film pipeline association required')
    rows=state['rows'];packets=evidence['packets']
    need(type(packets) is dict and set(packets)==set(labels), 'Two actual retained TARGET artifacts required')
    for row in rows:
        artifact=packets[row['label']];raw=_closed_arm_bytes(artifact,2**20-1)
        need(artifact['pin']==row.get('targetPacketArtifact')
             and artifact['pin']['path']==str(paths['out']/('TARGET_'+row['label']+'.cly'))
             and packet_sample(raw,decode)==row.get('packet'), 'Retained actual TARGET packet/sample differs')
    need(exact(rows[0].get('settings'),rows[1].get('settings'))
         and rows[0].get('settings',{}).get('samples')==64 and rows[0]['settings'].get('seed')==0
         and rows[0]['settings'].get('sourceFrame')==0, 'Same exact arm settings required')
    identity=dict(sourceRef=source,sourcePins=scope['sourcePins'],executables=scope['executables'],
        preparedCache=preparation['cache'],recipe=association['recipe'],settings=rows[0]['settings'],
        officialSignature=actor.get('official_signature'),gpuSelection=actor.get('gpu_selection'),
        reference=actor.get('original_depth14_reference'),gpuScheduling=mat['releasedHold'].get('gpuScheduling'))
    # Cache receipt timing is observational; the verified bytes/dependency/environment are the identity.
    identity['preparedCache']={key:identity['preparedCache'][key] for key in
        ('path','bytes','sha256','namespace','dependency_sha256','dependency_manifest_sha256','dependency_manifest')}
    need(type(identity['officialSignature']) is dict and type(identity['gpuSelection']) is dict
         and type(identity['reference']) is dict, 'Actual runtime/reference identities required')
    metadata=actor.get('metadata',{});reference_files=metadata.get('reference_files',{})
    metadata_pins={key:mat['releasedHold'][key] for key in ('metadataOracle','metadataResult')}
    need(metadata.get('enabled') is True and metadata.get('scope',{}).get('helpers_restored') is True
         and type(reference_files) is dict
         and exact(reference_files,{row['path']:dict(bytes=row['bytes'],sha256=row['sha256']) for row in metadata_pins.values()})
         and all(row.get('unchanged') is True for row in metadata.get('reference_bookends',[]))
         and [row.get('stage') for row in metadata.get('reference_bookends',[])]==[
             'before_constructor','after_source_and_image_bookends'], 'Actual metadata-reference bookends differ')
    identity['metadataReference']=metadata_pins
    checkpoint=dict(schema='cat-depth14-closed-arm-checkpoint/1',arm=arm,closed=True,
        evidencePins=pins,stderrPin=evidence['stderr']['pin'],packetPins=[packets[label]['pin'] for label in labels],
        nativeLogPrefix=dict(bytes=prefix_bytes,sha256=sampling[0]['log_sha256'],laterBytesReceiveNoFilmCredit=True),
        comparisonIdentity=identity,executedSourceWitness=witness,rows=rows,qualityCredit=False,launchAuthority=False)
    if arm=='current':
        predecessor=_closed_arm_json(evidence['predecessor'])
        need(mat.get('artifactPins',{}).get('closedOriginalArm')==evidence['predecessor']['pin']
             and predecessor.get('schema')=='cat-depth14-closed-arm-checkpoint/1'
             and predecessor.get('arm')=='original' and predecessor.get('closed') is True
             and predecessor.get('qualityCredit') is False and predecessor.get('launchAuthority') is False
             and predecessor.get('comparisonIdentity',{}).get('sourceRef')==source
             and predecessor.get('evidencePins',{}).get('root',{}).get('path')!=pins['root']['path'],
             'Current materialization must bind the already closed original artifact')
        # Existing materializer hashes every artifact before prepare and again
        # before release. This is causal data lineage, not wall-clock inference
        # or a retained renderer/START capability from the previous invocation.
        checkpoint.update(predecessorPin=evidence['predecessor']['pin'],originalCheckpoint=predecessor)
    return json.loads(json.dumps(checkpoint,allow_nan=False))


def compare_closed_arms(original_evidence,current_evidence):
    """Authenticate both closed invocations before the existing TARGET join."""
    from ordinary_profiles import exact
    original=closed_arm_checkpoint(original_evidence);current=closed_arm_checkpoint(current_evidence)
    need(original['arm']=='original' and current['arm']=='current', 'One original then one current checkpoint required')
    need(exact(current['originalCheckpoint'],original), 'Current predecessor is not this exact closed original checkpoint')
    for field,value in original['comparisonIdentity'].items():
        need(exact(value,current['comparisonIdentity'].get(field)), 'Closed-arm comparison identity differs: '+field)
    need(original['evidencePins']['root']['path']!=current['evidencePins']['root']['path'], 'Separate closed Root invocations required')
    joined=compare_rows(original['rows'],current['rows'])
    return dict(schema='cat-depth14-closed-arm-comparison/1',original=original,current=current,
        comparison=joined,qualityCredit=False,completeBank=False,full45MinuteQualified=False)
