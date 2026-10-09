"""Read-only assembly check before another cape simulation is dispatched."""
import sys,json,bpy
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.dont_write_bytecode=True;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
from attach_livelier_banners import attach_livelier_banners
source=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r11')
rep=json.loads((source/'receipt.json').read_text());body=json.loads((source/'body_receipt.json').read_text())
cache=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r15_SETUP_FAILED/blendcache_icon_bearer_varangian_cut_response_r15_INPUT')
assert cache.exists()
attach_livelier_banners(rep,body,cache)
(HERE/'banner_assembly_preflight.json').write_text(json.dumps({'passed':True,'phase_mapping':rep['banner_phase_mapping'],'materials':len(bpy.data.materials),'images':len(bpy.data.images),'limits':'No simulation or scene save. Source art unchanged; copied cache manifests retained only in rejected setup folder.'},indent=2)+'\n')
print('## banner setup preflight passed',flush=True)
