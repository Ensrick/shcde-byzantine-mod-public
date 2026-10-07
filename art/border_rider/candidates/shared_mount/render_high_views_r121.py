"""R121 native six-angle review, plus the actual sprite-camera angle.

Use the hash-checked complete cape-loop scene; retain the R116 camera bank.
The additional game view uses the original atlas direction and lighting.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_views_r116 as render

render.VIEWS = {'game': tuple(render.base.hc.GAME_DIR), **render.VIEWS}

if __name__ == '__main__':
    render.main()
