from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preview import run
probe=json.loads((Path(__file__).resolve().parent/'gpu_comparison.json').read_text())
assert probe['pixel_comparison']['mean_abs_RGB_delta_8bit']<1 and probe['native_pose_error']<2e-5
run('loops_gpu')
