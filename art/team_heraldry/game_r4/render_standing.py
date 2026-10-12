"""Eight native facings of the current approved idle pose, R3 source colors.

Temporary in-game color review only; all original action sources stay read-only.
The normal production wrappers retain their camera, lights, mask and pose guards.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--standing-unit', dest='unit', choices=('Hoplite', 'Sentinel', 'Vanguard', 'IconBearer'), required=True)
a, extra = p.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
if a.unit == 'Sentinel':
    read = Path.read_text
    def standing_read(path, *args, **kwargs):
        code = read(path, *args, **kwargs)
        if path.resolve() == (HERE.parents[2] / 'art/sentinel/game_ready_r66/render.py').resolve():
            old = '    planned=list(slots.frames(args.block))'
            assert code.count(old) == 1
            code = code.replace(old, old + '\n    planned=[row for row in planned if row[0]==0 and not row[2]]\n    assert len(planned)==8')
        return code
    Path.read_text = standing_read
filename = HERE / {'Hoplite':'render_hoplite.py', 'Sentinel':'render_sentinel.py',
                   'Vanguard':'render_vanguard.py', 'IconBearer':'render_icon.py'}[a.unit]
sys.argv = [sys.argv[0], '--', *extra]
exec(compile(filename.read_text(), str(filename), 'exec'), {'__file__':str(filename), '__name__':'__main__'})
