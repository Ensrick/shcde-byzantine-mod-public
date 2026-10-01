"""R15: reverse the rejected R14 bow turn; static direction proof only."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bow_inward_r14 as r14
base=r14.base;r12=r14.r12
OUT=base.ART/'border_rider'/'review'/'bow_reverse_r15'
CANDIDATES={'gentle':-30.0,'further':-60.0}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=r14.prepare()
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    materials={m.name:r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    # Latest user direction supersedes R14's unvalidated medial-to-torso proxy.
    # Compare opposite signed turns directly, never optimize that proxy again.
    checks={}
    for name,deg in CANDIDATES.items():
        rows=[]
        for f in frames:
            changed=r14.adjust(stage,f,deg);assert changed['pose'] is f['pose']
            r14.apply(stage,changed)
            rows.append({'phase':f['p'],**r14.contacts(stage)})
        checks[name]=rows
        print('## R15 contact maxima',name,{k:max(r[k] for r in rows) for k in rows[0] if k.endswith('_pairs')},flush=True)
    base.rs.setup_render(base.CFG,24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BowReverseR15_Direction')
    views={'front':(0,1,-.15),'left':(-1,0,-.1),'front_left':(-1,1,-.22)}
    for prefix,deg in [('rejected',r14.ROLL_DEG),*CANDIDATES.items()]:
        f=r14.adjust(stage,frames[0],deg);r14.apply(stage,f)
        target=stage.sc.rig.matrix_world@((f['pose'].head('upperarm_l')+f['bow_m'].translation)*.5)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),1.4)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
            print('## R15 rendered',prefix,view,flush=True)
    for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    (OUT/'manifest.json').write_text(json.dumps({'baseline':'R13 assembly, R14 turn rejected by author',
        'rejected_roll_deg':r14.ROLL_DEG,'candidate_roll_deg_from_r13':CANDIDATES,
        'checks':checks,'source_sha256':frozen,'protected_mesh_hashes':protected,'material_signatures':materials,
        'scope':'Bow-only opposite-direction static proofs; same original hand and body poses',
        'author_review':'pending','loop_rendered':False,'installed':False},indent=2))

if __name__=='__main__':main()
