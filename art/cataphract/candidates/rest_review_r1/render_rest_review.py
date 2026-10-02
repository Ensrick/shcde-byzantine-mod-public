"""Read-only Cataphract idle review through its current Kenchoo posing recipe."""
import sys,os,json,math,hashlib,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
REPO=Path(__file__).resolve().parents[4]
OUT=REPO/'art/cataphract/review/rest_idle_r1'
sys.path[:0]=[str(REPO/'runtime/preview/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/tools')]
os.environ['CLOAK_CHECKS']='1'
import unit_cataphract_kenchoo as unit
import render_sprites as rs


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert Path(bpy.data.filepath).resolve()==unit.BLEND.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
    rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
    scene=bpy.context.scene;scene.render.threads=2
    scene.render.use_motion_blur=False;scene.render.use_border=False;bpy.context.view_layer.material_override=None
    ground=bpy.data.objects.get('Ground')
    if ground:ground.hide_render=True
    posing=unit.Posing()
    posing.cloth_cache=OUT/'_work/cloth_cache'
    posing.cloth_cache.mkdir(parents=True,exist_ok=True)
    # Reuse only the current fingerprint's idle cache, in a private review copy.
    for fam in 'AB':
        filename=f'cloth_{posing.fingerprint[:16]}_idle_{fam}.npz'
        previous=unit.CLOTH_CACHE/filename
        if previous.exists():shutil.copyfile(previous,posing.cloth_cache/filename)
    import unit_cataphract_cloak as cloakmod
    cloakmod.CHECKS_DIR=OUT/'_work/checks'
    import cat_horse
    frozen=cat_horse.freeze_inputs(unit.INPUTS)
    frozen[str(Path(__file__).relative_to(REPO))]=sha(__file__)
    hc=None;checks={};bounds={f:[float('inf'),-float('inf'),float('inf'),-float('inf')] for f in range(8)}
    palette=(.800,.109,.219)
    for fam in 'AB':
        posing.pose('idle_'+fam,1,False)
        st=posing.st;hc=posing.cc.hc;sc=st.sc
        checks[fam]=posing.reports[('idle',fam)]
        # Account for both holds and every source idle phase before fitting a
        # shared camera scale. A tall lance never causes the horse to be cropped.
        for phase in range(1,13):
            sc.tt.rotation_euler.z=0
            posing.pose('idle_'+fam,phase,False)
            objects=[o for o in st.objects()+posing.cloak.objects()+[posing.shield.obj] if o.type=='MESH' and not o.hide_render]
            assert len(objects)>10
            points=np.vstack([hc.ac.world_mesh(o)[0] for o in objects])
            assert len(points)>1000
            cam=hc.gk.ensure_camera('Cataphract_Rest_AllAngles')
            hc.gk.aim_camera(cam,Vector((0,0,1.5)),Vector(hc.GAME_DIR),5)
            bpy.context.view_layer.update()
            right=np.array(cam.matrix_world.to_3x3().col[0]);up=np.array(cam.matrix_world.to_3x3().col[1])
            for facing in range(8):
                rot=np.array(Matrix.Rotation(hc.facing_turn(facing),3,'Z'))
                q=points@rot.T;u=q@right;v=q@up;b=bounds[facing]
                b[0]=min(b[0],float(u.min()));b[1]=max(b[1],float(u.max()));b[2]=min(b[2],float(v.min()));b[3]=max(b[3],float(v.max()))
        print('## idle prepared',fam,checks[fam],flush=True)
    margin=.14
    scale=max(max(b[1]-b[0],b[3]-b[2])+2*margin for b in bounds.values())
    labels={0:'rear right',1:'right side',2:'front right',3:'front',4:'front left',5:'left side',6:'rear left',7:'rear'}
    cameras={}
    for facing,b in bounds.items():
        target=right*(b[0]+b[1])/2+up*(b[2]+b[3])/2
        cameras[facing]={'target':target.tolist(),'direction':list(hc.GAME_DIR),'ortho':scale,'label':labels[facing]}
    samples=range(1,13) if '--stills-only' not in sys.argv else (1,)
    for fam in 'AB':
        for phase in samples:
            for facing in range(8):
                sc.tt.rotation_euler.z=0
                posing.pose('idle_'+fam,phase,False)
                st.team_colour(palette);posing.cloak.tint(palette);posing.shield.tint(palette)
                sc.tt.rotation_euler.z=hc.facing_turn(facing);bpy.context.view_layer.update()
                cc=cameras[facing]
                hc.gk.aim_camera(cam,Vector(cc['target']),Vector(cc['direction']),scale)
                path=OUT/'frames'/fam/f'{phase:02d}_f{facing}.png';path.parent.mkdir(parents=True,exist_ok=True)
                hc.gk.render_png(cam,path,(480,480))
            print('## rendered idle',fam,phase,flush=True)
    sc.tt.rotation_euler.z=0
    for rel,digest in frozen.items():assert sha(REPO/rel)==digest,rel
    report={'unit':'Cataphract','source_module':'unit_cataphract_kenchoo','blend':str(unit.BLEND.relative_to(REPO)),
            'source_sha256':frozen,'pinned_common_git':cat_horse.PINNED_COMMIT,'phases':list(samples),
            'families':{'A':'mace','B':'lance'},'cameras':cameras,'checks':checks,'cycle_ms':1800,'frame_ms':150,
            'render':{'engine':'CYCLES','samples':8,'pixels':[480,480],'lighting':cfg['lighting']['preset'],'team':palette},
            'scope':'Current 12-phase resting idle rendered without changes to models, materials, sockets or motion; cloak/shield checks run on both groups. No sprites or runtime files written.',
            'author_review':'pending','installed':False}
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## completed Cataphract eight-angle idle review',flush=True)

if __name__=='__main__':main()
