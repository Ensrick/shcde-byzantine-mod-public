"""Full sampled idle review on the R6 correction, using existing carrier timing."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_padded_r6 as r

def main():
    stage,frames,_=r.prepare()
    r.padded_materials()
    checks=[]
    r.base.rs.setup_render(r.base.CFG,12)
    r.base.rs.setup_lights(r.base.CFG,r.base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=r.base.hc.gk.ensure_camera('IdlePaddedR6_Loop')
    for f in frames:
        r.apply(stage,f);old=r.arm_body_check()
        pose,rep=r.move_arm(stage,f['pose']);nf={**f,'pose':pose}
        r.apply(stage,nf);new=r.arm_body_check()
        rep.update(phase=f['p'],before_contact=old,after_contact=new,
            quiver_hand_pairs=r.base.bm.crossings([stage.kit['quiver']],
                r.base.bm.tree_of([bpy.data.objects[r.base.warrior.ARMS]])))
        checks.append(rep)
        for view,d in (('front_right',(1,1,-.2)),('right',(1,0,-.15))):
            dest=r.OUT/'loop'/view/f'{f["p"]:02d}.png'
            dest.parent.mkdir(parents=True,exist_ok=True)
            r.base.hc.gk.aim_camera(cam,Vector((-.05,-.1,1.78)),Vector(d),1.32)
            r.base.hc.gk.render_png(cam,dest,(384,384))
        print('## R6 loop phase',f['p'],flush=True)
    report=json.loads((r.OUT/'manifest.json').read_text())
    report['checks']=checks
    report['recipe_sha256']=r.base.sha(Path(r.__file__))
    report['loop_recipe_sha256']=r.base.sha(Path(__file__))
    report['rendered_idle_phases']=32
    report['rendered_loop_cameras']=['front_right','right']
    report['idle_table']=r.base.bid.IDLE_TABLE
    report['entry_duration_ms']=150
    report['coverage']+=' Full 32-phase two-camera loop rendered; playback follows existing 71-entry carrier table.'
    for rel,sha in report['source_sha256'].items():assert r.base.sha(r.base.REPO/rel)==sha,rel
    (r.OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    print('## R6 forearm before/after',max(c['before_contact']['right_forearm_body_pairs'] for c in checks),
          max(c['after_contact']['right_forearm_body_pairs'] for c in checks),flush=True)

if __name__=='__main__':main()
