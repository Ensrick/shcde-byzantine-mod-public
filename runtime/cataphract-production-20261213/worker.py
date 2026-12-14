"""Render consecutive frames of one Cataphract action into a resumable 80-stream bank.

Runs inside Blender, started by run.py in a memory-capped Windows Job. It uses the
existing renderer, readback, packet encoder and shadow service from
cataphract-fast-export-20261102 unchanged; only the one-use qualification gates of
action_export.py (three frames, lance_walk only) are left out. The author released
the render hold on 2026-12-13.

Every finished frame is flushed, read back against its hashes and saved in
progress.json, so a stop or crash loses at most the frame being drawn.
"""
import argparse, copy, hashlib, importlib.util, json, os, struct, sys, time
from contextlib import contextmanager
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAST = HERE.parent / 'cataphract-fast-export-20261102'
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
WORK = ROOT / '_work/cataphract-fast-export-20261102'
CORE = '826179ba507e59334417179da7214797dd2d8a75'
SHADOW = WORK / 'root/native_shadow_adaptive_20261105'
CACHE = WORK / 'prepared/references.cpr'
ORACLE = WORK / 'image_key_oracle_20261103T064321Z/numeric/ORACLE.json'
GUARD = 'original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'


# A falling shield reaches the edge of the frozen 512 pixel death canvas. The larger one has the
# same scale and ground point: 64 more pixels on every side. Each receipt records its canvas.
DEATH_CANVAS = dict(width=640, height=640, pivot_px=[320, 272])


class DeathCanvas(dict):
    def update(self, **values):
        need(values == dict(width=512, height=512, pivot_px=[256, 208]), 'Unexpected canvas change')
        super().update(copy.deepcopy(DEATH_CANVAS))


# Walk and canter show cloth-simulated copies of the two large horse armour pieces. The variant
# code knows only the original names, so those copies stayed steel scale on every look.
MOVING_ARMOUR = {'R50_Physics_' + name: name
                 for name in ('Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor')}


def cover_moving_armour(loadout):
    """Give the simulated pieces the same style and finish as the pieces they stand in for."""
    start = loadout.Session.__init__

    def init(self, *args, **kwargs):
        start(self, *args, **kwargs)
        present = [name for name in MOVING_ARMOUR if any(o.name == name for o in self.objects)]
        need(bool(present) == (self.item['original_action'] in ('walk', 'lance_walk', 'canter')),
             'Unexpected simulated armour in this scene')
        for name in present:
            self.horse_lamellar_materials[name] = self.horse_lamellar_materials[MOVING_ARMOUR[name]]
    loadout.Session.__init__ = init
    loadout.HORSE_ARMOR.extend(MOVING_ARMOUR)


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def save(path, value):
    temp = path.with_name(path.name + '.new')
    with temp.open('w', encoding='utf-8') as stream:
        json.dump(value, stream, indent=1)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def log(*parts):
    print('## CAT', *parts, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', required=True)
    parser.add_argument('--bank', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True, help='fresh owned folder for this attempt')
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--max-frames', type=int, default=64)
    parser.add_argument('--planner', choices=('original', 'default'), default='original')
    parser.add_argument('--no-metadata', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    started = time.monotonic()
    stop_file = args.run / 'STOP'
    sys.path.insert(0, str(FAST))

    import bpy
    from execution_inputs import ExecutionInputs
    from git_batch_reader import GitBatchReader
    from shadow_client import ShadowClient
    from hybrid_batch import create_capture, inventory_cases
    from assembly_probe import shadow_catalog
    from source_refs import load_prepared
    from native_packet import encode
    from phase_export import PhaseExporter
    from action_export import prefix_state, catalog_action
    from source_file_hashes import SourceFileHashScope
    from view_probe import validated_preparation_hit
    import action_readback
    from action_export_readback import action_scope

    execution = ExecutionInputs(ROOT, args.source_ref, args.action, committed_reader=GitBatchReader)
    reference = load_module('cat_reference', HERE.parent / 'cataphract-low-memory-pilot-20261029/reference.py')
    reference.committed_reader = GitBatchReader
    catalog = json.loads((FROZEN / 'inputs.json').read_text(encoding='utf-8-sig'))
    item = catalog_action(catalog, args.action)
    recipe = dict(producer_commit=CORE, recipe_sha256={p.name: reference.sha(p) for p in FROZEN.glob('*.py')},
                  input_catalog_sha256=reference.sha(FROZEN / 'inputs.json'), action=item)
    reference.frozen_sources(recipe)
    original = load_module('cat_native_writer', FROZEN / 'export_action.py')

    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))

    def cached_only(path, root, loadout, **kwargs):
        def refuse():
            raise RuntimeError('The verified prepared cache must be a hit')
        return load_prepared(path, root, loadout,
                             discovery_context_factory=kwargs.get('discovery_context_factory', refuse))
    loadout = sys.modules['loadout']
    prepared, _ = validated_preparation_hit(cached_only, CACHE, ROOT, loadout, identity)

    # Image hashes were qualified once in an oracle file; without it every texture is decoded again.
    metadata = None
    if not args.no_metadata:
        from metadata_option import MetadataOption
        metadata = MetadataOption(ORACLE, work_root=ROOT / '_work')
        metadata.activate(loadout.n, sys.modules['hybrid_batch'].staged.efficient.speed_capture.cache.Images,
                          identity=identity, decoder=(bpy.app.version_string, bpy.app.build_hash.hex()),
                          native_path=ROOT / 'art/cataphract/review/relaxed_idle_r109/native.py',
                          image_path=FROZEN / 'image_reuse.py')

    native = ROOT / 'art/cataphract/review/relaxed_idle_r109/native.py'
    native_sha = hashlib.sha256(native.read_bytes()).hexdigest()

    @contextmanager
    def hashes():
        with SourceFileHashScope(native) as scope:
            scope.bind(loadout.n, expected_sha256=native_sha)
            yield

    options = {}
    if args.planner == 'original':
        from original_facing_group import OriginalFacingGroupPlanner
        options.update(max_contexts=30, max_pixels=2 * 2**20, plan_policy=OriginalFacingGroupPlanner)
        encode = partial(encode, original_facing_groups=True)

    # The readback entry check names lance_walk, the only action its qualification used.
    # Nothing behind it depends on the action; every other check still runs.
    strict_entry = action_readback.validate_entry

    def any_action(proof, cap, main_identity):
        need(proof.get('action') == args.action == proof['execution_inputs'].get('action'), 'Readback action changed')
        proof = copy.deepcopy(proof)
        proof['action'] = proof['execution_inputs']['action'] = 'lance_walk'
        return strict_entry(proof, cap, main_identity)
    action_readback.validate_entry = any_action

    folder = args.bank / args.action
    folder.mkdir(parents=True, exist_ok=True)
    need(not (folder / 'receipt.json').exists(), 'This action is already complete')
    recipe_path = folder / 'recipe.json'
    if recipe_path.exists():
        need(json.loads(recipe_path.read_text(encoding='utf-8')) == recipe, 'Bank belongs to another recipe')
    else:
        need(not list(folder.glob('*.partial')), 'Partial files without a recipe')
        save(recipe_path, recipe)
    progress_path = folder / 'progress.json'
    progress = json.loads(progress_path.read_text(encoding='utf-8')) if progress_path.exists() else {}
    done, total = progress.get('phases_done', 0), item['phases']
    need(total == len(item['frames']) and 0 <= done <= total, 'Saved frame count is out of range')
    _, shadows = shadow_catalog()
    keys = (*inventory_cases(), *shadows)
    need(len(keys) == len(set(keys)) == 80, '80 streams expected')

    native_read = loadout.n.read

    def read_config(path):
        value = native_read(path)
        if Path(path).name == 'sprite_config.json':
            value['canvas'] = DeathCanvas(value['canvas'])
        return value

    cover_moving_armour(loadout)
    with hashes():
        loadout.n.read = read_config
        try:
            capture = create_capture(json.loads(json.dumps(item)), args.run / 'scratch', full_inventory=True,
                                     prepared=prepared, encoder=encode, **options)
        finally:
            loadout.n.read = native_read
    canvas = dict(capture.native_cfg['canvas'])
    capture.native_cfg['canvas'] = canvas
    if 'death' in args.action:
        need({key: canvas[key] for key in DEATH_CANVAS} == DEATH_CANVAS, 'The death canvas was not applied')
    need(not progress or progress.get('canvas', canvas) == canvas, 'Saved frames use another canvas')

    class Guarded:
        """Scoped source hashing, plus the unbound inner capture the readback asks for."""
        readback_capture = property(lambda self: capture)

        def __getattr__(self, name):
            return getattr(capture, name)

        def verify(self):
            with hashes():
                guard = capture.verify()
            error = guard.get('maximum_snapshot_error_m')
            need(guard.get(GUARD) is True and type(error) in (int, float) and 0 <= error < 4e-6
                 and guard.get('source') == item, 'Source scene or pose changed')
            return guard
    guarded = Guarded()
    guard = guarded.verify()
    shadow = ShadowClient(Path(original.PYTHON), SHADOW / 'shadow_batch.dll', SHADOW / 'BUILD.json',
                          args.run / 'shadow', max_job_bytes=int(os.environ['CAT_JOB_BYTES']))
    writers = {key: original.Writer(folder, key, done * 8) for key in keys}
    save(args.run / 'RESUME.json', dict(phases_done=done, tails=[w.tail for w in writers.values()]))
    readback = None

    def after_snapshot():
        nonlocal readback
        if readback is None:
            readback = action_scope(guarded, guard, bpy=bpy, execution=execution, source_ref=args.source_ref,
                                    identity=identity, verify_inputs=lambda stage: None, omit_builtin_depth=True)
            readback.__enter__()

    exporter = PhaseExporter(guarded, writers, shadow, args.run / 'spool', encoder=encode,
                             after_snapshot=after_snapshot)
    log('ready', args.action, done, '/', total, 'setup', round(time.monotonic() - started, 1))
    segments = progress.get('segments', [])
    segment = dict(begin=done, end=done, source_ref=args.source_ref, planner=args.planner,
                   run=args.run.name, source_verified_after=False)
    end = min(total, done + args.max_frames)
    for phase in range(done, end):
        if stop_file.exists():
            log('stop requested')
            break
        step = time.monotonic()
        receipt = exporter.export_phase(phase, item['frames'][phase])
        need(receipt['render_packets'] == 592 and receipt['shadow_packets'] == 48, 'Incomplete frame')
        prefixes = prefix_state(folder, keys, (phase + 1) * 8, records=receipt['records'], strict=True)
        segment['end'] = done = phase + 1
        spool = exporter.last_spool_path
        save(progress_path, dict(schema='cat-production-progress/1', action=args.action, complete=False,
             phases_done=done, phases_total=total, canvas=canvas, last_phase_seconds=time.monotonic() - step,
             saved_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), prefixes=prefixes,
             segments=segments + [segment]))
        if spool is not None and Path(spool).parent == args.run / 'spool':
            Path(spool).unlink(missing_ok=True)  # Its packets are now verified in the bank.
        log('frame', args.action, done, '/', total, round(time.monotonic() - step, 2))

    if readback is not None:
        readback.close()
    guard = guarded.verify()
    segment['source_verified_after'] = True
    if metadata is not None:
        metadata.finish()
    shadow.close()
    progress = json.loads(progress_path.read_text(encoding='utf-8')) if progress_path.exists() else {}
    if segment['end'] > segment['begin']:
        progress['segments'] = segments + [segment]
    if done == total:
        banks = [writer.finish(total * 8) for writer in writers.values()]
        save(folder / 'receipt.json', dict(guard, status='CLOSED_NATIVE_PART_BANK_AUTHOR_GAME_REVIEW_PENDING',
             partial=False, producer=recipe, banks=banks, slots=total * 8, phases=total,
             segments=progress['segments'], moving_armour_styled=True, exporter='runtime/cataphract-production-20261213/worker.py',
             team_source='Native PBR shader-authored team AOV / native constant coverage; PBR opacity',
             shadow_source='Native posed triangles, first-test quantization, shared native raster service'))
        progress['complete'] = True
    else:
        for writer in writers.values():
            writer.flush()
            writer.close()
    if progress:
        save(progress_path, progress)
    save(args.run / 'END.json', dict(complete=True, phases_done=done, phases_total=total,
         seconds=time.monotonic() - started))
    log('closed', args.action, done, '/', total, round(time.monotonic() - started, 1))


if __name__ == '__main__':
    main()
