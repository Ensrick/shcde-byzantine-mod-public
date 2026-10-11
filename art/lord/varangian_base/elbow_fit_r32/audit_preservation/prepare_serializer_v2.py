"""Create narrow immutable serializer-v2 recipes; never changes old versions."""
from pathlib import Path
own = Path(__file__).parent
s = (own/'modifier_metadata.py').read_text()
old = '''    custom = {}
    if hasattr(value, 'keys'):
        custom = {str(k): plain(value[k], path + '/id_property/' + str(k))
                  for k in sorted(value.keys())}
'''
new = '''    custom = {}
    capability = 'NO_ID_PROPERTY_KEYS_API'
    if hasattr(value, 'keys'):
        # bpy_struct exposes keys() even on RNA settings that cannot own
        # IDProperties. Only this precise Blender 4.4 API refusal is valid;
        # other failures and unsupported property values still stop capture.
        try:
            custom_keys = value.keys()
        except TypeError as error:
            if str(error) != "bpy_struct.keys(): this type doesn't support IDProperties":
                raise
            capability = 'UNSUPPORTED_ID_PROPERTIES'
        else:
            capability = 'SUPPORTED_ID_PROPERTIES'
            custom = {str(k): plain(value[k], path + '/id_property/' + str(k))
                      for k in sorted(custom_keys)}
'''
assert old in s
s = s.replace(old, new).replace("'settings_containers': containers, 'custom_properties': custom,", "'settings_containers': containers, 'custom_properties': custom,\n            'custom_property_capability': capability,")
out = own/'modifier_metadata_v2.py'
assert not out.exists()
out.write_text(s, encoding='utf-8')
s = (own/'capture_fitted_addition.py').read_text()
s = s.replace('import modifier_metadata as mm', 'import modifier_metadata_v2 as mm')
s = s.replace('modifier_metadata.py', 'modifier_metadata_v2.py')
s = s.replace("recipe_path = OWN/'capture_fitted_addition.py'", "recipe_path = OWN/'capture_fitted_addition_v2.py'")
out = own/'capture_fitted_addition_v2.py'
assert not out.exists()
out.write_text(s, encoding='utf-8')
s = (own/'freeze_fitted_addition.py').read_text()
s = s.replace('freeze_fitted_addition.py', 'freeze_fitted_addition_v2.py')
s = s.replace('FITTED_ADDITION_HELPER_FREEZE.json', 'FITTED_ADDITION_HELPER_FREEZE_V2.json')
s = s.replace('modifier_metadata.py', 'modifier_metadata_v2.py')
s = s.replace('capture_fitted_addition.py', 'capture_fitted_addition_v2.py')
out = own/'freeze_fitted_addition_v2.py'
assert not out.exists()
out.write_text(s, encoding='utf-8')
