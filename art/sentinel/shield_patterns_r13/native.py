"""Single-frame game-size color/layout proof, not a sprite export."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pattern_common as c
key,color=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3]
c.setup_after(key);c.team(c.r9.RED if color=='red' else c.r9.BLUE)
cfg=json.loads((c.HERE.parents[1]/'hoplite/game_ready_r1/sprite_config.json').read_text())
c.h.render.rs.Camera(cfg)
c.h.render.render(color+'_native',180)
