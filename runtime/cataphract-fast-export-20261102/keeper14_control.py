"""Default-off six-film test of the ORIGINAL fourteen-case geometry group.

This module owns only camera-only keeper Objects and bounded numeric references.
It does not render from an engine callback, change a native source, issue tokens,
or grant export/quality credit. The maintained actor worker owns START, source,
images, device, finite output and cleanup; its ordinary diagnostic role must be
separately released before this can run. Native behavior remains unqualified.
"""
from pathlib import Path
import hashlib
import json
import sys
import time

QUALIFICATION_SCOPE = dict(schema='cat-original-keeper14-control/1', action='lance_walk',
    sourceFrame=0, facings=[2, 3, 2], groupIndex=0, contexts=14, width=1536,
    maximumFilmPixels=2**21, renderJobs=6, keepersPerMesh=2, fullPhase=False, qualityCredit=False)
SAME_FILM_SCOPE = dict(action='lance_walk', phase=0, maximumContexts=14, renderJobs=6,
    labels=['C_A', 'C_B', 'C_A2', 'K_A', 'K_B', 'K_A2'], facings=[2, 3, 2, 2, 3, 2],
    samples=64, scale=2, keepersPerMesh=2)
MAX_REFERENCE_BYTES = 112*2**20
MAX_TARGET_PIXELS = 256*1024
TARGET_CASE = 'core_scale_steel'
REFERENCE_RELATIVE = '_work/cataphract-fast-export-20261102/composition_quality_20261106T170803Z/numeric/left/p0_f2_core_scale_steel.cly'
REFERENCE_SHA256 = 'cb600377d075277b44d1f91a646f9f7a128014e26ebd95ce496e233036e8f8d1'
REFERENCE_BYTES = 184255
TARGET_SITE = (437, 316)


def need(value, message):
    if not value:
        raise RuntimeError(message)


class KeeperOwner:
    """Only the exact newly created keeper Objects extend render isolation.

    No staging, Mesh release, snapshot transition or backend close is legal while
    this lease is live. Retire keepers BEFORE the existing backend's unchanged
    Mesh-owner preflight. On failed ownership preflight retain registrations;
    never make subsequent generic cleanup mistake an unknown owner for ours.
    """
    def __init__(self, cap, bpy):
        from camera_geometry_keeper import CameraGeometryKeepers
        need(getattr(cap, '_keeper14_owner', None) is None, 'One explicit keeper lease required')
        self.cap, self.registered, self.closed = cap, {}, False
        self.meshes = tuple(value[0] for value in cap.tile_geometry.values())
        need(self.meshes and len(self.meshes) <= 256, 'Staged derived Mesh domain required')
        self.owner = CameraGeometryKeepers(bpy, cap.s, cap.cam.cam, self.meshes,
            protected_meshes=cap._protected_geometry(), on_create=self._register, keepers_per_mesh=2)
        cap._keeper14_owner = self

    def _register(self, ob):
        self.cap._own('objects', ob)
        self.registered[ob.as_pointer()] = ob

    def build(self):
        need(not self.closed, 'Closed keeper owner cannot build')
        return self.owner.build()

    def allowed(self):
        self.owner.validate()
        actual = {ob.as_pointer(): ob for ob in self.owner.objects}
        need(actual == self.registered and all(self.cap._owned['objects'].get(p) is ob
             for p, ob in actual.items()), 'Keeper registration identity changed')
        return set(actual)

    def close(self):
        if self.closed:
            return dict(complete=True, already_closed=True)
        # The production keeper owner handles partially completed construction.
        result = self.owner.close()
        for pointer, ob in self.registered.items():
            need(self.cap._owned['objects'].get(pointer) is ob, 'Keeper registration changed before retirement')
        for pointer in self.registered:
            del self.cap._owned['objects'][pointer]
        self.registered.clear()
        self.cap._keeper14_owner = None
        self.closed = True
        return result

    def mesh_preflight(self, meshes, *, allow_slots):
        """Fresh production census; only exact additional keeper owners admitted."""
        allowed = self.allowed()
        pointers = [mesh.as_pointer() for mesh in meshes]
        derived = {mesh.as_pointer() for mesh in self.meshes}
        need(allow_slots is True and len(set(pointers)) == len(pointers)
             and set(pointers) <= derived, 'Live keeper lease cannot remove or admit another Mesh')
        rows = self.cap._mesh_owners(meshes)
        need(all(not row['protected_mesh'] and not row['use_fake_user'] and row['users_minus_object_owners'] == 0
            and all(ob['classification'] == 'pool_slot' or
                    ob['classification'] == 'nonpool_object' and ob['pointer'] in allowed
                    and self.registered[ob['pointer']].data.as_pointer() == row['pointer']
                    for ob in row['owners']) for row in rows), 'Keeper-aware census found an unknown Mesh owner')
        return rows


class KeeperIsolation:
    """Finite diagnostic subclass; production staging/render methods are inherited."""
    def assert_render_isolation(self):
        owner = getattr(self, '_keeper14_owner', None)
        if owner is None:
            return super().assert_render_isolation()
        allowed = owner.allowed()
        allowed.update(ob.as_pointer() for ob in self.clones.values())
        allowed.update(ob.as_pointer() for slot in self._slots for ob in slot['objects'])
        need(not [ob.name for ob in self.s.objects if ob.type in ('MESH', 'CURVE')
                  and not ob.hide_render and ob.as_pointer() not in allowed], 'Unexpected visible non-keeper geometry')

    def _preflight_meshes(self, meshes, *, allow_slots):
        owner = getattr(self, '_keeper14_owner', None)
        if owner is None:
            return super()._preflight_meshes(meshes, allow_slots=allow_slots)
        return owner.mesh_preflight(meshes, allow_slots=allow_slots)

    def _stage_pool(self, entries):
        need(getattr(self, '_keeper14_owner', None) is None, 'Retire keeper lease before restaging')
        return super()._stage_pool(entries)

    def _release_meshes(self, next_phase=None):
        need(getattr(self, '_keeper14_owner', None) is None, 'Retire keeper lease before Mesh release')
        return super()._release_meshes(next_phase)


def create_capture(item, scratch, *, full_inventory=False, **kwargs):
    from hybrid_batch import FullHybridFaceBatchCapture
    from original_facing_group import OriginalFacingGroupPlanner
    need(full_inventory is True and kwargs.get('max_contexts') == 30,
         'Keeper diagnostic requires complete original inventory')
    class Keeper14Capture(KeeperIsolation, FullHybridFaceBatchCapture):
        pass
    return Keeper14Capture(item, scratch, **dict(kwargs, max_pixels=2**21,
        tile_width=1536, plan_policy=OriginalFacingGroupPlanner))


def original_plans(cap):
    from original_facing_group import OriginalFacingGroupPlanner
    from view_batch import plan_batches
    from render_catalog import SourceRenderCatalog
    need(cap.full_source is True and type(cap.phase) is int and cap.phase == 0
         and cap.plan_policy is OriginalFacingGroupPlanner and type(cap.render_catalog) is SourceRenderCatalog,
         'Exact original-facing source catalog/phase required')
    boxes = cap._boxes(tuple(cap.entry_views))
    schedule = OriginalFacingGroupPlanner(cap.render_keys, cap.entry_views, boxes, plan_batches,
        full_source=True, mode='pbr2x', max_contexts=30, max_pixels=2**21)
    by_face = {film.facing: film for film in schedule.films if film.group == 0}
    films = tuple(by_face[face] for face in (2, 3, 2))
    for film in films:
        need(film.cases == tuple(cap.render_keys[:14]) and len(film.plan.placements) == 14
             and film.plan.width == 1536 and film.plan.pixels <= 2**21
             and tuple(value for _, value in film.offsets) == tuple(float(i*100) for i in range(14)),
             'Complete original14 plan/depth domain required')
    return films, boxes


def bindings(cap, entries):
    """Fresh actual piece/material/coordinate contracts, excluding facing name."""
    result = []
    for entry in entries:
        key, _ = cap.entry_views[entry]
        pieces = cap.render_catalog.pieces(key, entry)
        result.append(tuple((p.key, p.prototype.data.as_pointer(), p.facing_anchor,
            tuple(m.as_pointer() if m else 0 for m in p.materials), p.camera_visible,
            p.coordinate_source, p.logical_assignments) for p in pieces))
    return tuple(result)


def input_witness(cap, plan, boxes, np):
    """Existing full typed witness; normalize ONLY verified added keeper IDs/cache."""
    from actor_film_witness import film_witness
    from catalogue_repeat_probe import StagedInputWitness
    from persistent_join import fields
    from hybrid_probe import shader_signature
    witness = film_witness(cap, plan, boxes, np=np, fields_fn=fields, shader_fn=shader_signature)
    value = json.loads(witness.raw)
    owner = getattr(cap, '_keeper14_owner', None)
    keepers = set() if owner is None else owner.allowed()
    value['objects'] = [row for row in value['objects'] if row['identity'][0] not in keepers]
    linking = value['film_light_linking']
    linking['objects'] = [row for row in linking['objects'] if row['object'][0] not in keepers]
    for collection in linking['collections']:
        collection['objects'] = [identity for identity in collection['objects'] if identity[0] not in keepers]
    cache = [row.pop('has_data') for row in value.get('film_target_images', [])]
    return StagedInputWitness(value, dict(witness.populations)), dict(
        witness_sha256=hashlib.sha256(witness.raw).hexdigest(),
        normalized_sha256=hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
        excluded_verified_keeper_ids=sorted(keepers), image_cache_has_data=cache,
        full_evaluated_identity_proven=False)


def run_film(cap, np, bpy, cycles, out, *, check, guard, stage, gpu_check, report):
    """Six ordinary bpy jobs via the existing _render_arm and direct readback.

    Raw comparisons are diagnostic; encoded input inequality is a strict failure.
    Exact encoded inputs are sufficient input identity for later composition, not
    a declaration that the shipping C# compositor or complete unit was tested.
    Only six single-target packets and bounded metadata are saved. At most two
    immutable native field sets are retained (112MiB), never six film archives.
    """
    from actor_same_film_probe import array_stats, compare_array, wait_gpu_entry
    from native_scale_probe import PixelScale
    from native_packet import encode, quantize_depth_mm
    from pool_readback import DirectPoolReadback
    from raw_float_mode import pinned
    reference_pin = report.get('keeper14_reference')
    need(type(reference_pin) is dict and reference_pin.get('bytes') == REFERENCE_BYTES
         and reference_pin.get('sha256') == REFERENCE_SHA256, 'Exact known old-reference association required')
    reference = pinned(reference_pin, 2**20)  # Encoded bytes only; no packet decode or Raw authority.
    camera = PixelScale(cap); saved = None; keeper = None
    previous_stage = cap.stage; references = {}; encoded = {}; inputs = {}; byte_count = 0
    keeper_close_attempted = False; active_film = None; active_index = None
    state = dict(complete=False, actual_bpy_jobs=0, jobs=[], films=[], comparisons=[],
        maximum_reference_bytes=MAX_REFERENCE_BYTES, keeper_cleanup=None,
        original_plan=True, full_group_participation=True, quality_equivalence_verified=False,
        shipping_compositor_tested=False, callback_loop_used=False, phase_credit=False)
    state['known_old_reference'] = dict(packet=reference_pin, target=TARGET_CASE, facing=2,
        site=list(TARGET_SITE), retained_reference_code=29106, quality_release_blocked=True,
        historical_a0_raw_depth_f32=29.105491638183594, historical_a0_stored_code=29105,
        historical_a0_is_current_ordinary_raw_tap=False,
        current_ordinary_site_code_observed=False)
    report['control'] = state
    cap.restore_single(); camera.set(2)
    try:
        films, boxes = original_plans(cap)
        groups = [tuple(row[0] for row in film.plan.placements) for film in films]
        initial = bindings(cap, groups[0])
        need(all(bindings(cap, entries) == initial for entries in groups),
             'Facing transition changed source/material/coordinate piece bindings')
        cap._stage_pool(groups[0]); saved = cap._field_layout()
        # Six packets use ONE bounded target per original film; no image archive.
        targets = [next(entry for entry in entries if cap.entry_views[entry][0] == TARGET_CASE) for entries in groups]
        need(all(boxes[entry][2]*boxes[entry][3] <= MAX_TARGET_PIXELS for entry in targets),
             'Target packet output forecast exceeds bounded256Ki pixels')
        state['packet_output_forecast_bytes'] = 6*(12*MAX_TARGET_PIXELS+65552)
        state['reference_forecast_bytes'] = sum(28*films[i].plan.pixels for i in (0, 1))
        need(state['reference_forecast_bytes'] <= MAX_REFERENCE_BYTES, 'Two native reference films exceed112MiB')
        def observed(name, **metadata):
            check(name); stage(name, **metadata)
            if name == 'pre_render':
                state['jobs'][-1]['fresh_gpu_entry'] = wait_gpu_entry(check, gpu_check, {})
                witness, receipt = input_witness(cap, active_film.plan, boxes, np)
                state['jobs'][-1]['input_witness'] = receipt
                if active_index < 2:
                    inputs[active_film.facing] = witness
                else:
                    comparison = inputs[active_film.facing].compare(witness)
                    state['jobs'][-1]['input_comparison'] = comparison
                    need(comparison['observed_equal'], 'Original non-keeper film inputs changed')
        cap.stage = observed
        def retired_guard():
            need(keeper is None or keeper.closed, 'Preserve backend while keeper retirement is unresolved')
            return guard()
        with DirectPoolReadback(cap, 'pbr2x', retired_guard) as backend:
            failure = None
            try:
                for index, label in enumerate(SAME_FILM_SCOPE['labels']):
                    film = films[index % 3]; entries = groups[index % 3]
                    active_film, active_index = film, index
                    if index == 3:
                        keeper = KeeperOwner(cap, bpy)
                        state['keeper_build'] = keeper.build()
                    need(bindings(cap, entries) == initial, 'Live source/material/coordinate bindings changed')
                    check('before_'+label)
                    nonce = str(__import__('os').getpid())+'-'+str(time.time_ns())
                    state['jobs'].append(dict(label=label, nonce=nonce))
                    print('CAT_CATALOGUE_FILM_BEGIN '+nonce, file=sys.stderr, flush=True)
                    observed_fields = []
                    def observe(fields):
                        nonlocal byte_count
                        row = dict(label=label, facing=film.facing, width=film.plan.width, height=film.plan.height,
                            placements=[list(x) for x in film.plan.placements], offsets=list(film.offsets),
                            fields={name:array_stats(np, value) for name, value in zip(('rgba','aid','weight','team'), fields)})
                        if index < 2:
                            added = sum(x.nbytes for x in fields)
                            need(byte_count+added <= MAX_REFERENCE_BYTES, 'Actual retained native fields exceed112MiB')
                            # Observer fields are borrowed only until return.
                            # Own independent read-only references before leaving.
                            owned = type(fields)(*(value.copy() for value in fields))
                            for value in owned:
                                value.flags.writeable = False
                            references[film.facing] = owned
                            byte_count += added
                        else:
                            row['raw_vs_control'] = {name:compare_array(np, a, b) for name, a, b in
                                zip(('rgba','aid','weight','team'), references[film.facing], fields)}
                        observed_fields.append(row)
                    records, timing = cap._render_arm(film.plan, boxes, 'pbr2x',
                        {entry:i for i, entry in enumerate(entries)}, field_observer=observe)
                    print('CAT_CATALOGUE_FILM_END '+nonce, file=sys.stderr, flush=True)
                    state['actual_bpy_jobs'] += 1
                    need(len(observed_fields) == 1 and set(records) == set(entries), 'One complete original14 field delivery required')
                    row = observed_fields[0]; row.update(timing=timing)
                    state['films'].append(row)
                    digests = {}
                    for entry in entries:
                        record = records[entry]
                        packet, info = encode(record['rgba'], record['depth'], record['team'], record['origin'], original_facing_groups=True)
                        digests[entry.split('__face_')[0]] = hashlib.sha256(packet).hexdigest()
                        if entry == targets[index % 3]:
                            target = Path(out)/('TARGET_'+label+'.cly')
                            need(len(packet) <= 12*MAX_TARGET_PIXELS+65552, 'Actual target packet exceeds forecast')
                            with target.open('xb') as stream:
                                stream.write(packet)
                            if film.facing == 2:
                                x, y = TARGET_SITE; left, top = record['origin']
                                dx, dy = x-left, y-top
                                present = 0 <= dy < record['depth'].shape[0] and 0 <= dx < record['depth'].shape[1]
                                covered = present and record['rgba'][dy,dx,3] > 0
                                row['known_reference_target'] = dict(packet_bytes_equal=packet == reference,
                                    site_present=bool(present), site_covered=bool(covered),
                                    raw_depth_f32=float(record['depth'][dy,dx]) if covered else None,
                                    encoded_depth_code=int(quantize_depth_mm(record['depth'][dy,dx],
                                        original_facing_groups=True)) if covered else None,
                                    release_quality_pass=False)
                    row['packet_sha256'] = digests
                    if index < 2:
                        encoded[film.facing] = digests
                    else:
                        same = digests == encoded[film.facing]
                        state['comparisons'].append(dict(label=label, encoded_inputs_equal=same))
                        need(same, 'Exact original14 encoded-input comparison failed; preserve diagnostic output')
                    del records, observed_fields
                need(state['actual_bpy_jobs'] == 6, 'Exactly six ordinary native film jobs required')
            except BaseException as error:
                failure = error
                raise
            finally:
                # Existing backend pre-close must see its original Mesh owners.
                if keeper is not None:
                    keeper_close_attempted = True
                    try:
                        state['keeper_cleanup'] = keeper.close()
                    except BaseException as cleanup:
                        state['keeper_cleanup_error'] = repr(cleanup)
                        if failure is not None:
                            raise BaseExceptionGroup('Keeper film and keeper retirement failed', [failure, cleanup])
                        raise
        state['direct_scope'] = backend.record
        state['complete'] = True
        report.update(jobs=state['jobs'], actual_render_calls=6, actual_bpy_jobs=6,
            qualification_scope=QUALIFICATION_SCOPE, keeper14=True)
        return state
    finally:
        references.clear(); inputs.clear(); cap.stage = previous_stage
        try:
            if keeper is not None and not keeper.closed and not keeper_close_attempted:
                state['keeper_cleanup'] = keeper.close()
        finally:
            try:
                if saved is not None:
                    cap._field_layout(saved)
            finally:
                try:
                    cap.restore_single()
                finally:
                    camera.restore()
