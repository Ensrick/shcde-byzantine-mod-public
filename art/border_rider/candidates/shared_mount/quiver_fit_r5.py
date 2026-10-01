"""Quiver-only fit probe on the textured R3 hold; original motion stays intact."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import review as base
import warrior_textures_r4 as maps
OUT=HERE/'_work'/'quiver_r5'

def fit(stage, offset=.18):
    quiver=stage.kit['quiver']
    # Read the actual posed rider joints, not a new IK solve.
    rig=stage.sc.rig
    hip=rig.matrix_world @ rig.pose.bones['thigh_r'].head
    knee=rig.matrix_world @ rig.pose.bones['calf_r'].head
    down=(knee-hip).normalized()
    # Anatomical sides come from the actor's forward/up frame instead of the
    # pelvis bone's local axis convention.
    right=stage.sc.tt.matrix_world.to_3x3() @ Vector((-1,0,0))
    back=stage.sc.tt.matrix_world.to_3x3() @ Vector((0,1,0))
    mouth=hip+down*.14+right.normalized()*offset+back.normalized()*.015
    quiver.matrix_world=base.bm.hang(mouth,down)
    bpy.context.view_layer.update()
    return {'hip':list(hip),'knee':list(knee),'mouth':list(mouth),'down':list(down)}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    base.rr.wear_on_build(shield=True,team=base.cs.RED)
    stage=base.bid.Stage()
    base.warrior.build_parts()
    frames,_=base.bid.idle_props(stage,base.bid.idle_frames(stage))
    maps.apply(base.warrior)
    q=stage.kit['quiver']
    leather={i for p in q.data.polygons if p.material_index==0 for i in p.vertices}
    assert len(leather)>0
    for i in leather:
        q.data.vertices[i].co.z *= .72
    result=[]
    for f in frames:
        base.apply(stage,f)
        horse=base.bm.tree_of([stage.sc.horse_mesh])
        rider=base.bm.tree_of([base.warrior._STATE['display']])
        for offset in (.18,.20,.22,.24,.26):
          placement=fit(stage,offset)
          result.append({'phase':f['p'],'offset':offset,**placement,
                       'horse_pairs':base.bm.crossings([q],horse),
                       'rider_pairs':base.bm.crossings([q],rider)})
    base.apply(stage,frames[0]);fit(stage)
    for o in base.rr._SCENE['shields'].values():o.hide_render=True
    base.rs.setup_render(base.CFG,12)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    cam=base.hc.gk.ensure_camera('QuiverR5_Probe')
    for name,direction in [('right',(1,0,-.2)),('front_right',(1,1,-.25)),('back_right',(1,-1,-.25))]:
        base.hc.gk.aim_camera(cam,Vector((-.15,-.12,1.55)),Vector(direction),1.65)
        base.hc.gk.render_png(cam,OUT/f'{name}.png',(540,540))
        print('## quiver probe',name,flush=True)
    (OUT/'probe.json').write_text(json.dumps(result,indent=2))
    for offset in (.18,.20,.22,.24,.26):
        samples=[r for r in result if r['offset']==offset]
        print('## offset pairs',offset,max(r['horse_pairs'] for r in samples),max(r['rider_pairs'] for r in samples),flush=True)

if __name__=='__main__':main()
