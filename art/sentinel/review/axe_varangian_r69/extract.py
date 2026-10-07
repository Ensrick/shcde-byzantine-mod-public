"""Read the approved Varangian R4 native action; never write its scene."""
import bpy, hashlib, json, math
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
SOURCE=REPO/'art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
EXPECTED='707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045'
OUT=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69');OUT.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)==EXPECTED
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
action=rig.animation_data.action
assert action.name=='Varangian_R4_Deep_Overhead_Backswing',action.name
rows=[]
for phase in range(65):
    frame=25+48*phase/64
    scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
    rows.append({b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones})
result={'source':str(SOURCE),'source_sha256':EXPECTED,'action':action.name,
    'source_interval':[25,73],'fps':30,'duration_s':1.6,
    'reason':'Approved Varangian R4 complete active interval, also used by its side/quarter/game reviews; excludes 24 setup/cloth warmup frames.',
    'rest':{b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones},'basis':rows}
(OUT/'donor_motion.json').write_text(json.dumps(result)+'\n',encoding='utf-8')
assert sha(SOURCE)==EXPECTED
print('R69 source extracted',action.name,'65 poses / 1.6 seconds',flush=True)
