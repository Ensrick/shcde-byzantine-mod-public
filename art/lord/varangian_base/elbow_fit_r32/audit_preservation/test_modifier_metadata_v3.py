"""Pure self-cycle/control regression against immutable actual serializers."""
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
class NativeNumericSequence:
    def __init__(self, values):
        self.values = values
    def __len__(self):
        return len(self.values)
    def __getitem__(self, index):
        return self.values[index]
sys.modules['mathutils'] = types.SimpleNamespace(**{
    name: NativeNumericSequence for name in ['Vector', 'Color', 'Euler', 'Quaternion', 'Matrix']})

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, OWN/filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def prop(name, kind, readonly=False):
    return types.SimpleNamespace(identifier=name, type=kind, is_readonly=readonly)

class RNA:
    def __init__(self, identifier='PointCache', pointer=None):
        self.bl_rna = types.SimpleNamespace(identifier=identifier, properties=[
            prop('frame_start', 'INT'), prop('vertex_group', 'STRING'),
            prop('is_baked', 'BOOLEAN', True)])
        self.frame_start = 240
        self.vertex_group = ''
        self.is_baked = False
        self.pointer = id(self) if pointer is None else pointer
        self.custom = {}
        self.custom_mode = 'unsupported'

    def as_pointer(self):
        return self.pointer

    def keys(self):
        if self.custom_mode == 'unsupported':
            raise TypeError("bpy_struct.keys(): this type doesn't support IDProperties")
        if self.custom_mode == 'unexpected':
            raise TypeError('Unrelated custom API error')
        return self.custom.keys()

    def __getitem__(self, key):
        return self.custom[key]

    def add(self, name, kind, value):
        self.bl_rna.properties.append(prop(name, kind, True))
        setattr(self, name, value)
        return self

def cycle():
    cache = RNA()
    cache.add('point_caches', 'COLLECTION', [cache])
    return cache

def rejects(call, kind, text=None):
    try:
        call()
    except kind as error:
        if text:
            assert text in str(error), (text, str(error))
        return
    raise AssertionError('Expected failure was silently accepted')

old = load('metadata_previous_v2', 'modifier_metadata_v2.py')
new = load('metadata_cycle_v3', 'modifier_metadata_v3.py')
rows = []
def record(name, callback):
    callback()
    rows.append({'name': name, 'status': 'PASS'})

record('v2_reported_PointCache_self_cycle_RED', lambda: rejects(
    lambda: old.rna(cycle(), 'Object/0/Cloth/point_cache'), PreservationViolation, 'Cyclic/deep'))

source = cycle()
source_snapshot = new.rna(source, 'Object/0/Cloth/point_cache')
def reference():
    assert source_snapshot['settings_containers']['point_caches'] == [
        {'rna_back_reference': {'ancestor_path': 'Object/0/Cloth/point_cache', 'rna_type': 'PointCache'}}]
    assert source_snapshot['writable_properties'] == {'frame_start': 240, 'vertex_group': ''}
    assert source_snapshot['custom_property_capability'] == 'UNSUPPORTED_ID_PROPERTIES'
record('self_cycle_stable_reference_and_all_normal_writable_fields_GREEN', reference)

candidate = cycle()
record('fresh_process_pointer_identity_not_part_of_source_candidate_snapshot',
       lambda: new.check(new.rna(candidate, 'Object/0/Cloth/point_cache'), source_snapshot))
def control():
    candidate.frame_start = 241
    rejects(lambda: new.check(new.rna(candidate, 'Object/0/Cloth/point_cache'), source_snapshot), PreservationViolation)
    candidate.frame_start = 240
    candidate.vertex_group = 'lowerarm_l'
    rejects(lambda: new.check(new.rna(candidate, 'Object/0/Cloth/point_cache'), source_snapshot), PreservationViolation)
    candidate.vertex_group = ''
    new.check(new.rna(candidate, 'Object/0/Cloth/point_cache'), source_snapshot)
record('self_cyclic_container_changed_controls_reject_and_restored_match', control)

def peer():
    other = RNA()
    source.point_caches = [source, other]
    snap = new.rna(source, 'Object/0/Cloth/point_cache')
    other.frame_start = 999
    rejects(lambda: new.check(new.rna(source, 'Object/0/Cloth/point_cache'), snap), PreservationViolation)
    source.point_caches = [source]
record('nonancestor_collection_peer_controls_traversed_and_changes_reject', peer)

def topology():
    candidate.point_caches = []
    rejects(lambda: new.check(new.rna(candidate, 'Object/0/Cloth/point_cache'), source_snapshot), PreservationViolation)
    candidate.point_caches = [candidate]
    changed = new.rna(candidate, 'Other/0/Cloth/point_cache')
    rejects(lambda: new.check(changed, source_snapshot), PreservationViolation)
record('changed_collection_and_changed_ancestor_path_reject', topology)

def bound():
    root = RNA()
    node = root
    for _ in range(12):
        child = RNA()
        node.add('settings', 'POINTER', child)
        node = child
    rejects(lambda: new.rna(root, 'deep'), PreservationViolation, 'Deep noncyclic')
    root = RNA()
    node = root
    for _ in range(11):
        child = RNA()
        node.add('settings', 'POINTER', child)
        node = child
    node.add('root', 'POINTER', root)
    new.rna(root, 'bounded-cycle')
record('noncycle_depth12_fails_but_exact_backedge_at_bound_is_explicit', bound)

def alias_identity():
    root = RNA(pointer=1234)
    alias = RNA(identifier='PointCacheItem', pointer=1234)
    alias.frame_start = 777
    root.add('alias', 'POINTER', alias)
    alias.add('root', 'POINTER', root)
    snap = new.rna(root, 'alias')
    child = snap['settings_containers']['alias']
    assert child['rna_type'] == 'PointCacheItem'
    assert child['writable_properties']['frame_start'] == 777
    assert child['settings_containers']['root'] == {
        'rna_back_reference': {'ancestor_path': 'alias', 'rna_type': 'PointCache'}}
    alias.frame_start = 778
    rejects(lambda: new.check(new.rna(root, 'alias'), snap), PreservationViolation)
record('same_pointer_distinct_RNA_view_retains_controls_and_typed_backedge', alias_identity)

record('unrelated_IDProperty_errors_still_fail', lambda: (
    setattr(candidate, 'custom_mode', 'unexpected'),
    rejects(lambda: new.rna(candidate, 'candidate'), TypeError, 'Unrelated')))
candidate.custom_mode = 'supported'
candidate.custom = {'invalid': object()}
record('unsupported_custom_values_still_fail', lambda: rejects(
    lambda: new.rna(candidate, 'candidate'), TypeError, 'Unsupported modifier property value'))
candidate.custom = {'valid': [1.0, True]}
record('valid_IDProperties_remain_complete', lambda: (
    new.check(new.rna(candidate, 'candidate')['custom_properties'], candidate.custom)))
bad_pointer = RNA().add('settings', 'POINTER', object())
record('unsupported_pointer_still_fails', lambda: rejects(
    lambda: new.rna(bad_pointer, 'bad'), TypeError, 'Unsupported modifier settings pointer'))
def native_vector():
    vector = NativeNumericSequence([0.0, 0.0, -9.81])
    assert not hasattr(vector, '__iter__')
    assert new.plain(vector, 'gravity') == [0.0, 0.0, -9.81]
    rejects(lambda: new.plain(NativeNumericSequence([float('nan')]), 'gravity'), PreservationViolation, 'Nonfinite')
record('native_numeric_sequence_without_iter_attribute_is_complete_and_finite', native_vector)

report = {'status': 'PASS 13 FOCUSED PURE RNA CYCLE/NUMERIC PROBES', 'probes': rows,
          'files': {name: file_sha(OWN/name) for name in ['modifier_metadata_v2.py', 'modifier_metadata_v3.py', 'test_modifier_metadata_v3.py']},
          'native_processes': 0, 'native_saves': 0,
          'limits': 'Pure reported PointCache self-cycle behavior. Full source smoke and saved candidate audit remain separately required.'}
for folder in [OWN, Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation')]:
    path = folder/'MODIFIER_METADATA_V3_PROBES.json'
    assert not path.exists(), 'Preserve probe receipts'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
