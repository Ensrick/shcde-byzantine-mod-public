"""One-frame profiling; no scene/action export or check weakening."""
from pathlib import Path
import cProfile,pstats
profile=cProfile.Profile();profile.enable()
script=Path(__file__).with_name('build_quick.py');code=script.read_text().split("head=[r['head_world'")[0].replace('range(433)','range(2)')
exec(compile(code,str(script),'exec'))
profile.disable();output=OUT/'profile.txt'
with output.open('w') as f:pstats.Stats(profile,stream=f).sort_stats('cumulative').print_stats(35)
print('## profile',output,flush=True)
