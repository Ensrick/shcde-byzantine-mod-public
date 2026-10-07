"""R114: re-render a one-shot cape bake (deaths) with a wide ground-level camera.

The close R89 review camera frames the seated chest, so a falling rider leaves
the frame. Open <folder>/_work/segmented/<pre>_full_cycles6.blend; this renders
the same frames through mantle_motion_r89.render() with a wider CAM and
rewrites the raw receipt's frame hashes (the candidate scene is not saved or
changed). Then re-run the raw audit and the composer.
  run_blender.ps1 -Blend <...full_cycles6.blend> -Script render_wide_r114.py -ScriptArgs <shot>,<folder>
"""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe

def main():
    shot,folder=sys.argv[sys.argv.index('--')+1:][:2]
    OUT=HERE.parents[1]/'review'/folder;recipe.OUT=OUT;recipe.WORK=OUT/'_work/segmented'
    receipt=json.loads((OUT/(shot+'_receipt.json')).read_text())
    assert recipe.sha(Path(__import__('bpy').data.filepath))==receipt['candidate_sha256']
    recipe.COUNT=receipt['cycle_samples']
    # Centred between the seated chest (0,-.31,1.84) and the corpse chest (2.29,-.28,.24), R56 inventories.
    recipe.CAM=dict(target=(1.15,-.3,.75),distance=5.2,views={'back':(0,-1,-.3),'quarter':(-.8,-.6,-.3)})
    receipt['review_camera']=dict(recipe.CAM,views={k:list(v) for k,v in recipe.CAM['views'].items()},target=list(recipe.CAM['target']))
    recipe.render(shot,receipt)
    print('## R114 wide review frames rendered',shot,recipe.COUNT,flush=True)

if __name__=='__main__':main()
