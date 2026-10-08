"""Read-only source/candidate floor regression through the entire saved action."""
import bpy,sys,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
OUT=Path(bpy.data.filepath).parent
rep=json.loads((OUT/'body_receipt.json').read_text(encoding='utf-8'))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
ac.play(rig,bpy.data.actions[rep['action']]);std=bpy.data.objects['IB_Icon_Standard']
start,end=rep['frames']['action'];rows=[]
for h in range(start*2,end*2+1):
    f=h/2;sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    rows.append([f,min((std.matrix_world@v.co).z for v in std.data.vertices)])
delta=min(z for f,z in rows)-rows[0][1]
report={'action':rep['action'],'body_sha256':rep['body_sha256'],'sample_count':len(rows),'lowest_delta_m':delta,'rows':rows,'result':'PASS' if delta>-.002 else 'FAIL'}
(OUT/'pole_floor.json').write_text(json.dumps(report,indent=1),encoding='utf-8');print('## pole floor',report['result'],delta,flush=True)
assert delta>-.002,'Pole dips below approved baseline'
