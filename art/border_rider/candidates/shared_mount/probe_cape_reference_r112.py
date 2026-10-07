"""R112 probe only: the chest reference the approved cape is fitted to.

prepare_capture places the R60 cape with chest_t @ reference^-1, where
reference = rig world @ the shot setup's rest spine_03. Baked action scenes do
not run that setup, so this records the reference (and the rest pelvis and
rig world matrix) once. Run on the uniform-scale Spearman candidate.
Writes review/cape_baked_r112/cape_reference.json. No scene is saved.
"""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
OUT=HERE.parents[1]/'review/cape_baked_r112'

def rows(m):return [list(r) for r in m]

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    s=recipe.motion.setup();rig=s['stage'].sc.rig;rest=s['rest']['pose']
    result=dict(rig=rig.name,rig_world=rows(rig.matrix_world),
        reference_chest=rows(rig.matrix_world@rest.m['spine_03']),
        rest_pelvis=rows(rig.matrix_world@rest.m['pelvis']),
        note='Cape samples = chest_world(t) @ reference_chest^-1 @ R60 settled cape coordinates (mantle_motion_r89.prepare_capture).')
    (OUT/'cape_reference.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R112 cape reference recorded',rig.name,flush=True)

if __name__=='__main__':main()
