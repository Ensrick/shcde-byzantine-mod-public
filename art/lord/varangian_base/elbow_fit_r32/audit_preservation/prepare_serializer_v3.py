"""Create narrow immutable v3 serializers/recipes, preserving v1/v2 bytes."""
from pathlib import Path

own = Path(__file__).parent
s = (own/'modifier_metadata_v2.py').read_text()
old = '''    pointer = value.as_pointer()
    require(pointer not in ancestors and len(ancestors) < 12,
            (path, 'Cyclic/deep modifier settings need an explicit serializer'))
    ancestors = ancestors + (pointer,)
'''
new = '''    pointer = value.as_pointer()
    identity = value.bl_rna.identifier
    # RNA collections such as PointCache.point_caches can contain their
    # owning PointCache. Serialize every normal node, and represent only an
    # exact typed ancestor-pointer recurrence by stable path/type, never a
    # process address. A distinct RNA view sharing a pointer retains its own
    # normal fields once. No global memo or blanket collection exemption.
    for ancestor_pointer, ancestor_path, ancestor_identity in ancestors:
        if pointer == ancestor_pointer and identity == ancestor_identity:
            return {'rna_back_reference': {'ancestor_path': ancestor_path,
                                           'rna_type': ancestor_identity}}
    require(len(ancestors) < 12,
            (path, 'Deep noncyclic modifier settings need an explicit serializer'))
    ancestors = ancestors + ((pointer, path, identity),)
'''
assert old in s
s = s.replace(old, new)
s = s.replace('import math\n', 'import math\nfrom mathutils import Vector, Color, Euler, Quaternion, Matrix\n')
s = s.replace("    # mathutils vectors/matrices and bpy_prop_array expose sequence iteration.\n    if (type(value).__module__ in {'mathutils', 'bpy'} or type(value).__name__ == 'bpy_prop_array') and hasattr(value, '__iter__'):",
'''    # These native numeric types support Python's sequence protocol, including
    # versions without an explicit __iter__ attribute. Do not accept arbitrary
    # iterables or stringify unknown native values.
    if isinstance(value, (Vector, Color, Euler, Quaternion, Matrix)) or type(value).__name__ == 'bpy_prop_array':''')
out = own/'modifier_metadata_v3.py'
assert not out.exists(), 'Keep immutable existing version'
out.write_text(s, encoding='utf-8')
s = (own/'capture_fitted_addition_v2.py').read_text()
s = s.replace('modifier_metadata_v2', 'modifier_metadata_v3')
s = s.replace('capture_fitted_addition_v2.py', 'capture_fitted_addition_v3.py')
out = own/'capture_fitted_addition_v3.py'
assert not out.exists()
out.write_text(s, encoding='utf-8')
s = (own/'freeze_fitted_addition_v2.py').read_text()
s = s.replace('freeze_fitted_addition_v2.py', 'freeze_fitted_addition_v3.py')
s = s.replace('FITTED_ADDITION_HELPER_FREEZE_V2.json', 'FITTED_ADDITION_HELPER_FREEZE_V3.json')
s = s.replace('modifier_metadata_v2.py', 'modifier_metadata_v3.py')
s = s.replace('capture_fitted_addition_v2.py', 'capture_fitted_addition_v3.py')
out = own/'freeze_fitted_addition_v3.py'
assert not out.exists()
out.write_text(s, encoding='utf-8')
