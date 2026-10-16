"""Thin R43 paths/bindings around the unchanged native cloth core; no Blender."""
import importlib.util
import json
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PIPE = OWN.parents[1] / 'cloth_pipeline'
WORK = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43')
NATIVE = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43')
MODEL_SHA = '03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
PROFILE_FREEZE = Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/inspection_bend012_r40_v3/FREEZE.json')
PROFILE_SHA = '66ac03e2dc7fc9705db0f285050ca549f180047bfc5ccb0531d6313e8386d95e'
MONITOR = OWN.parents[1] / 'greeting_r41/cloth/owned_process.py'
CODE = ('case_common.py', 'prepare_case.py', 'verify_model.py', 'native_bootstrap.py',
        'dispatch.py', 'audit_dispatch.py', 'SOURCE_BINDINGS.json', 'attachment.py', 'R42_REFERENCE.json', 'ATTACHMENT.json', 'TAILORED_INPUT.json', 'make_initial_fit.py')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def load(name, path, text=None):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    if text is None:
        spec.loader.exec_module(module)
    else:
        exec(compile(text, str(path), 'exec'), module.__dict__)
    return module


def case_from_freeze(path):
    value = read(path)
    return Path(value['case'] if 'case' in value else read(value['solve_freeze'])['case']).resolve()


def install(case):
    case = Path(case).resolve()
    if not case.is_relative_to(WORK.resolve()) or case == WORK.resolve():
        raise ValueError('Exact owned R43 cloth case child required')
    path = PIPE / 'contract.py'
    text = path.read_text(encoding='utf-8')
    replacements = {
        'D:/CodexArtWork/Lord_Remaining_Actions_R39/cloth_pipeline': WORK.as_posix(),
        'D:/CodexArtBackups/lord-varangian/remaining_actions_r39/cloak': NATIVE.as_posix(),
        "'bending_stiffness': .006": "'bending_stiffness': .012",
        'def make_clock(manifest, warmup=120, cycles=4, terminal_settle=0):': 'def make_clock(manifest, warmup=240, cycles=4, terminal_settle=0):',
        'require(warmup == 120 and cycles == 4': 'require(warmup == 240 and cycles == 4',
        "and freeze['warmup'] == 120 and freeze['cycles'] == 4": "and freeze['warmup'] == 240 and freeze['cycles'] == 4",
    }
    for before, after in replacements.items():
        if text.count(before) != 1:
            raise ValueError('Original core path/profile anchor changed: ' + before)
        text = text.replace(before, after)
    c = load('contract', path, text)
    c.verify_files({str(REPO / relative): digest for relative, digest
                    in read(OWN / 'SOURCE_BINDINGS.json')['sources'].items()})
    c.require(c.sha(PROFILE_FREEZE) == PROFILE_SHA, 'Approved R40 quiet profile changed')
    c.require(read(PROFILE_FREEZE)['profile'] == c.profile_for('quiet_standing'),
              'Complete R40 quiet profile differs; no partial physics override')
    base_dependencies = c.dependencies

    def dependencies():
        result, colliders = base_dependencies()
        binding_path = case / 'ACTOR_BINDING.json'
        binding = c.read(binding_path)
        c.require(binding['schema'] == 'lord_r43_tailored_cloth_binding/3'
                  and binding['source_sha256'] == MODEL_SHA,
                  'Actual R43 actor binding required')
        c.verify_files(binding['authorities'])
        result.update(binding['authorities'])
        for name in CODE:
            result[str(OWN / name)] = c.sha(OWN / name)
        result[str(binding_path)] = c.sha(binding_path)
        result[str(PROFILE_FREEZE)] = PROFILE_SHA
        result[str(MONITOR)] = c.sha(MONITOR)
        return result, colliders

    from attachment import configure
    configure(c, case)
    original_dependencies = dependencies
    def dependencies():
        result, colliders = original_dependencies()
        result.update(c.R43_REFERENCE_FILES)
        return result, colliders
    c.dependencies = dependencies
    c.R43_CASE = case
    sys.path[:0] = [str(OWN), str(PIPE)]
    return c


def stage_source(stage):
    """Existing native stages, with the proven deadline/readback additions only."""
    if stage not in ('prepare', 'solve', 'saved_audit'):
        raise ValueError('Explicit native stage required')
    recipe = PIPE / ('audit_saved.py' if stage == 'saved_audit' else stage + '_native.py')
    text = recipe.read_text(encoding='utf-8')
    if stage == 'prepare':
        old = "    c.write(out / 'RESULTS.json', result)\n    print('R39 prepared actual action'"
        new = "    c.require(time.monotonic()-started<600, 'Final preparation work exceeded600s')\n" + old
    elif stage == 'saved_audit':
        old = "        c.write(out / 'RESULTS.json', result)\n        print('R39 actual saved audit'"
        new = "        c.require(time.monotonic()-started<1200, 'Final saved audit work exceeded1200s')\n" + old
    else:
        old = "        c.write(out / 'SETUP.json', {"
        new = ("        c.require(abs(cs.bending_stiffness-.012)<1e-8 and abs(settings.self_distance_min-.002)<1e-8, 'Actual R40 physics readback differs')\n"
               "        c.write(out / 'PHYSICS_READBACK.json', {'actual_bending_stiffness': cs.bending_stiffness, 'actual_self_distance_min': settings.self_distance_min})\n" + old)
    if text.count(old) != 1:
        raise ValueError('Original native stage anchor changed: ' + stage)
    from attachment import adapt_stage
    return recipe, adapt_stage(stage, text.replace(old, new))


def host_source(recipe):
    """Retain the established R41/R48 startup and fresh pre-Popen gate fixes."""
    text = recipe.read_text(encoding='utf-8')
    old = "OWN / 'owned_process.py'"
    if text.count(old) != 1:
        raise ValueError('Original retained-monitor provenance anchor changed')
    text = text.replace(old, 'R43_MONITOR_PATH')
    for before, after in (("'gate_seconds': 600.", "'gate_seconds': 300."),
                          ('now - gate_start < 600', 'now - gate_start < 300')):
        if text.count(before) != 1:
            raise ValueError('Original startup deadline anchor changed')
        text = text.replace(before, after)
    old = "            def factory():\n                return subprocess.Popen"
    new = ("            def factory():\n"
           "                fresh=api.ram()\n"
           "                c.require(fresh>=6. and time.monotonic()-gate_start<300, 'Fresh6GiB/300s gate refused before child')\n"
           "                record['actual_pre_popen_available_gib']=fresh\n"
           "                return subprocess.Popen")
    if text.count(old) != 1:
        raise ValueError('Original owned native factory anchor changed')
    return text.replace(old, new)


def preload_core_dispatch():
    """R48 fix: resolve core free_memory before the audit imports dispatch."""
    module = load('dispatch', PIPE / 'dispatch.py')
    if not callable(module.free_memory):
        raise ValueError('Original core dispatch.free_memory missing')
    return module
