"""Greeting-only paths around unchanged R39 native cloth helpers.

Reuse the approved R38 pattern, eight local fastenings and R40 .012 bend
profile. No recorded cloth sample from another action is an input.
"""
from pathlib import Path
import importlib.util
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PIPE = OWN.parents[1] / 'cloth_pipeline'
WORK = Path('D:/CodexArtWork/Lord_Greeting_R41')
NATIVE = Path('D:/CodexArtBackups/lord-varangian/greeting_r41')
MODEL_SOURCE_SHA = 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
PARENT = OWN.parents[1] / 'inspection/cape_inspection_bend012_r40_v3'
PARENT_BINDING_SHA = 'c8495371b1c5aba4d8fa205ba7037f04fd64081846add5a450d65bc349f29ddb'
PARENT_FREEZE = Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/inspection_bend012_r40_v3/FREEZE.json')
PARENT_FREEZE_SHA = '66ac03e2dc7fc9705db0f285050ca549f180047bfc5ccb0531d6313e8386d95e'
CODE = ('case_common.py', 'prepare_case.py', 'dispatch.py', 'audit_dispatch.py',
        'native_bootstrap.py', 'material_readback.py', 'owned_process.py')


def load(name, path, text=None):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    if text is None:
        spec.loader.exec_module(module)
    else:
        exec(compile(text, str(path), 'exec'), module.__dict__)
    return module


def install():
    path = PIPE / 'contract.py'
    text = path.read_text(encoding='utf-8')
    old_work = 'D:/CodexArtWork/Lord_Remaining_Actions_R39/cloth_pipeline'
    old_native = 'D:/CodexArtBackups/lord-varangian/remaining_actions_r39/cloak'
    assert text.count(old_work) == 1 and text.count(old_native) == 1
    text = text.replace(old_work, str(WORK).replace('\\', '/')).replace(old_native, str(NATIVE).replace('\\', '/'))
    physical = "'bending_stiffness': .006"
    assert text.count(physical) == 1
    text = text.replace(physical, "'bending_stiffness': .012")
    c = load('contract', path, text)
    original_dependencies = c.dependencies

    def dependencies():
        deps, colliders = original_dependencies()
        for filename in CODE:
            source = OWN / filename
            deps[str(source)] = c.sha(source)
        observers = {
            'art/lord/varangian_base/cape_arms_r38/pattern_audit/generic.py': '9b5ffe8155534eb274c2a440e84ec5a285c341b6ea18c6601f157bcacaea714c',
            'art/lord/varangian_base/walk_cloak_r35/audit_review/replay_v2.py': '86d6ffbd4b0cff45e066d5d35adb53775831d36a7baf37c286fdef5d763f618c',
            'art/lord/varangian_base/walk_cloak_r35/audit_review/native_capture.py': '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
            'art/lord/varangian_base/elbow_fit_r32/audit_join/triangle_contact.py': '0142136f0e867853428cf5bdf7866972186618986555d548e65b170e3ce6d1bd',
        }
        for relative, expected in observers.items():
            source = REPO / relative
            c.require(c.sha(source) == expected, 'Original observer helper changed:' + relative)
            deps[str(source)] = expected
        binding = c.read(OWN / 'ACTOR_BINDING.json')
        c.require(binding['schema'] == 'lord_r41_greeting_cloth_binding/1'
                  and binding['model_source_sha256'] == MODEL_SOURCE_SHA,
                  'Wrong preserved greeting model authority')
        c.require(c.sha(PARENT / 'ACTOR_BINDING.json') == PARENT_BINDING_SHA,
                  'Original inspection appearance lineage changed')
        c.require(c.sha(PARENT_FREEZE) == PARENT_FREEZE_SHA,
                  'Approved .012-bend inspection profile authority changed')
        c.require(c.read(PARENT_FREEZE)['profile'] == c.profile_for('quiet_standing'),
                  'Greeting quiet cloth differs from the complete inspection profile')
        c.verify_files(binding['authorities'])
        deps.update(binding['authorities'])
        deps[str(OWN / 'ACTOR_BINDING.json')] = c.sha(OWN / 'ACTOR_BINDING.json')
        return deps, colliders

    c.dependencies = dependencies
    # Keep sibling adapters first: the core also has a prepare_case.py.
    sys.path[:0] = [str(OWN), str(PIPE)]
    return c


c = install()
