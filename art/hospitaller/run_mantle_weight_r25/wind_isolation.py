"""Diagnostic E replay with mantle wind response off; not a final headwind recipe."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
implementation = HERE / 'build.py'
code = implementation.read_text()
marker = '    old_mass=cloth.settings.mass'
assert code.count(marker) == 1
replacement = '''    previous_wind_weight=cloth.settings.effector_weights.wind
    cloth.settings.effector_weights.wind=0.
    r['mantle_wind_isolation']=dict(before=previous_wind_weight,after=0.,
        diagnostic_only=True,base_builder_sha256=sha(implementation),
        change='Only mantle wind response disabled; original mass, native headwind field and frozen cloak unchanged')
    old_mass=cloth.settings.mass'''
code = code.replace(marker, replacement)
marker = "    r['correction_round']='R25 mass-only native-stage replay'"
assert code.count(marker) == 1
code = code.replace(marker, """    r['correction_round']='R25 wind-off isolation, diagnostic only'
    r['mantle_mass_trial']['change']='Mass unchanged; see explicit mantle_wind_isolation receipt'
    assert a.mass_multiplier==1""")
scope = dict(__file__=str(Path(__file__)), __name__='r25_wind_isolation', implementation=implementation)
exec(compile(code, str(implementation), 'exec'), scope)
scope['main']()
