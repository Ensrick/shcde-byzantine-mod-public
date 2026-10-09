import os, json, hashlib
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
H=Path(__file__).absolute().parent
ACTION=os.environ.get('VARANGIAN_OVERNIGHT_ACTION','melee')
assert ACTION in ('melee','arrow','climb')
ROUND=os.environ.get('VARANGIAN_OVERNIGHT_ROUND','r1')
assert ROUND in ('r1','r2','r3','loop_audition')
OUT=ROOT/'art/varangian/review/sword_remaining_overnight_r1'/(ACTION if ROUND=='r1' else ACTION+'_'+ROUND)
OUT.mkdir(parents=True,exist_ok=True)
DEATH=ROOT/'art/varangian/review/sword_disease_r5/Varangian_Sword_Disease_R5.blend'
DEATH_SHA='611922f1e821886692a96fcc20a4dc283f08288e875ea06d8ea19331eebaf69a'
GUARD=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
GUARD_SHA='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def record(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2),encoding='utf-8')
def finish(source,source_sha,end,method,extra=None):
    import bpy
    bpy.context.scene.frame_start=0;bpy.context.scene.frame_end=end;bpy.context.scene.render.fps=30
    bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
    path=OUT/f'Varangian_Sword_{ACTION.title()}_Overnight_R1.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=False)
    r=dict(source=str(source),source_sha256=source_sha,candidate=path.name,candidate_sha256=sha(path),frames=[0,end],fps=30,method=method,state='PROPOSED',author_review='pending',game_installed=False)
    if extra:r.update(extra)
    record('manifest.json',r)
