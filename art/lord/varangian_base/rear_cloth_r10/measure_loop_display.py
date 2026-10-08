"""Inspect derived display strain/steps against the retained native material rest.

Read-only headless diagnostic; does not save the scene or alter raw samples.
"""
from pathlib import Path
base = Path(__file__).with_name('measure_reference_native.py')
code = base.read_text()
assert code.count("folder/'raw_cloth.npz'") == 1
code = code.replace("folder/'raw_cloth.npz'", "folder/report['display_samples']")
code = code.replace("folder/'native_fabric_audit.json'", "folder/'display_fabric_audit.json'")
code = code.replace('maximum_native_step_m', 'maximum_display_step_m')
code = code.replace('Exact native samples against', 'Declared derived loop samples against')
code = code.replace('No smoothing or force attribution.',
                    'Recovery loop closure declared in report; no force attribution or universal self-contact approval.')
exec(compile(code, str(base), 'exec'), globals())
