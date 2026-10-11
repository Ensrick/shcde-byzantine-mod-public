"""Focused pure RNA stub: reproduce Blender's keys() refusal, retain controls.

No Blender process. This tests the actual imported old/new serializers with a
stub of the reported API behavior; it does not certify all native scene types.
"""
import importlib.util
import json
import sys
import types
from pathlib import Path
from elbow_guard import PreservationViolation, file_sha

OWN = Path(__file__).parent
class FakeID:
    pass

sys.modules['bpy'] = types.SimpleNamespace(types=types.SimpleNamespace(ID=FakeID))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, OWN/filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def prop(name, kind, readonly=False):
    return types.SimpleNamespace(identifier=name, type=kind, is_readonly=readonly)


class RNA:
    def __init__(self, custom_mode='unsupported', nested=None):
        self.bl_rna = types.SimpleNamespace(identifier='ReportedRNASettings', properties=[
            prop('vertex_group', 'STRING'), prop('use_vertex_groups', 'BOOLEAN'),
            prop('use_deform_preserve_volume', 'BOOLEAN'), prop('execution_time', 'FLOAT', True)])
        self.vertex_group = ''
        self.use_vertex_groups = True
        self.use_deform_preserve_volume = True
        self.execution_time = 0.0
        self.custom_mode = custom_mode
        self.custom = {}
        if nested is not None:
            self.bl_rna.properties.append(prop('settings', 'POINTER', True))
            self.settings = nested

    def as_pointer(self):
        return id(self)

    def keys(self):
        if self.custom_mode == 'unsupported':
            raise TypeError("bpy_struct.keys(): this type doesn't support IDProperties")
        if self.custom_mode == 'unexpected':
            raise TypeError('An unrelated malformed custom-property API failure')
        return self.custom.keys()

    def __getitem__(self, key):
        return self.custom[key]


old = load('old_reported_metadata', 'modifier_metadata.py')
new = load('new_corrected_metadata', 'modifier_metadata_v2.py')
rows = []
def record(name, action):
    action()
    rows.append({'name': name, 'status': 'PASS'})


def expected_exception(call, kind, text=None):
    try:
        call()
    except kind as error:
        if text:
            assert text in str(error), (text, str(error))
        return
    raise AssertionError('Expected failure was silently accepted')


record('old_serializer_reproduces_reported_native_refusal_RED', lambda: expected_exception(
    lambda: old.rna(RNA(), 'fixture'), TypeError, "doesn't support IDProperties"))
value = RNA(nested=RNA())
captured = new.rna(value, 'fixture')
def retained():
    assert captured['custom_property_capability'] == 'UNSUPPORTED_ID_PROPERTIES'
    assert captured['custom_properties'] == {}
    assert captured['writable_properties'] == {'use_deform_preserve_volume': True,
                                                'use_vertex_groups': True, 'vertex_group': ''}
    assert captured['settings_containers']['settings']['custom_property_capability'] == 'UNSUPPORTED_ID_PROPERTIES'
    assert captured['settings_containers']['settings']['writable_properties'] == captured['writable_properties']
    assert captured['excluded_readonly_computed_scalars'] == ['execution_time']
record('corrected_serializer_retains_all_writable_RNA_and_nested_containers_GREEN', retained)
def supported():
    r = RNA('supported')
    assert new.rna(r, 'supported')['custom_property_capability'] == 'SUPPORTED_ID_PROPERTIES'
    r.custom = {'named_control': [1.0, 2.0], 'flag': True}
    assert new.rna(r, 'supported')['custom_properties'] == r.custom
record('supported_empty_and_nonempty_IDProperties_remain_serialized', supported)
record('unrelated_keys_TypeError_still_fails_closed', lambda: expected_exception(
    lambda: new.rna(RNA('unexpected'), 'unexpected'), TypeError, 'unrelated'))
def unsupported_value():
    r = RNA('supported'); r.custom = {'unsupported': object()}
    expected_exception(lambda: new.rna(r, 'unsupported-value'), TypeError, 'Unsupported modifier property value')
record('unsupported_custom_value_is_not_swallowed_by_capability_handling', unsupported_value)
def mask():
    value.vertex_group = 'lowerarm_l'
    expected_exception(lambda: new.check(new.rna(value, 'fixture'), captured), PreservationViolation)
    value.vertex_group = ''
    new.check(new.rna(value, 'fixture'), captured)
record('changed_Armature_mask_still_rejects_and_restored_snapshot_matches', mask)
def unsupported_pointer():
    r = RNA('supported')
    r.bl_rna.properties.append(prop('pointer', 'POINTER'))
    r.pointer = object()
    expected_exception(lambda: new.rna(r, 'bad-pointer'), TypeError, 'Unsupported modifier settings pointer')
record('unsupported_pointer_still_fails_closed', unsupported_pointer)
report = {'status': 'PASS FOCUSED PURE RNA-API REPRODUCTION', 'probes': rows,
          'files': {name: file_sha(OWN/name) for name in ['modifier_metadata.py', 'modifier_metadata_v2.py', 'test_modifier_metadata_v2.py']},
          'native_processes': 0, 'native_saves': 0,
          'limits': 'Stub reproduces exactly the reported bpy_struct.keys() TypeError against actual serializer functions. Full Blender 4.4 source/candidate metadata and saved preservation remain native audit_v2 requirements.'}
for folder in [OWN, Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation')]:
    (folder/'MODIFIER_METADATA_V2_PROBES.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
