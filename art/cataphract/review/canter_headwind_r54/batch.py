"""Run several simulate.py configurations in one Blender process: args after '--' are ';'-separated configs of '+'-separated key=value."""
import runpy, sys
from pathlib import Path
script = str(Path(__file__).resolve().parent / 'simulate.py')
for spec in sys.argv[sys.argv.index('--') + 1:][0].split(';'):
    sys.argv = ['blender', '--'] + spec.split('+')
    print('## === config', spec, flush=True)
    runpy.run_path(script, run_name='__main__')
