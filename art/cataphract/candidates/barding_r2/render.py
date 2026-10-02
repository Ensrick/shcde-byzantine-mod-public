"""Cataphract horse-armor review, local-only, through the real sprite renderer."""
import sys, os, json, shutil, hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/barding_r2'
sys.path[:0]=[str(R/'runtime/preview/tools'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(Path(__file__).parent)]
os.environ['CLOAK_CHECKS']='0'
import unit_cataphract_kenchoo as unit
import render_sprites as rs
import barding

def main():
    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
    scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
    if bpy.data.objects.get('Ground'):bpy.data.objects['Ground'].hide_render=True
    OUT.mkdir(parents=True,exist_ok=True)
    p=unit.Posing();p.cloth_cache=OUT/'_work/cloak';p.cloth_cache.mkdir(parents=True,exist_ok=True)
    for fam in 'AB':
        name=f'cloth_{p.fingerprint[:16]}_idle_{fam}.npz'
        for root in [R/'art/cataphract/review/rest_idle_r1/_work/cloth_cache',unit.CLOTH_CACHE]:
            if (root/name).is_file():shutil.copyfile(root/name,p.cloth_cache/name);break
    p.pose('idle_A',1,False)
    st=p.st;sc=st.sc;hc=p.cc.hc
    import cat_horse
    frozen=cat_horse.freeze_inputs(unit.INPUTS)
    for f in Path(__file__).parent.glob('*.py'):frozen[str(f.relative_to(R))]=hashlib.sha256(f.read_bytes()).hexdigest()
    # Protected source geometry and current source idle poses are measured before
    # the new gear is built. The inherited animation is a regression baseline,
    # not a human-motion quality benchmark.
    protected=[o for o in st.objects()+p.cloak.objects()+[p.shield.obj] if o.type=='MESH' and o not in (st.barding,st.skirt.obj)]
    def digest_mesh(o):
        return hashlib.sha256(np.array([list(v.co) for v in o.data.vertices],dtype=np.float64).tobytes()).hexdigest()
    fixed=[o for o in protected if o not in p.cloak.objects() and o not in (st.plume.obj,st.reins)]
    geometry={o.name:digest_mesh(o) for o in fixed}
    before_pose={}
    for phase in range(1,13):
        p.pose('idle_A',phase,False)
        before_pose[phase]=np.array([list(map(list,b.matrix_basis)) for b in sc.rig.pose.bones])
    p.pose('idle_A',1,False)
    armor=barding.Barding(p)
    if '--fit-only' in sys.argv:
        armor.cloth.show_viewport=False;armor.cloth.show_render=False
        physics={'solver':'not yet evaluated; static fitting only'}
    elif '--reuse-physics' in sys.argv:physics=armor.load_idle(OUT/'_work')
    else:physics=armor.bake_idle(OUT/'_work')
    if '--physics-only' in sys.argv:return
    original=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())
    checks=[]
    for phase in range(1,13):
        p.pose('idle_A',phase,False);armor.enable(True);armor.show(phase);bpy.context.view_layer.update()
        current=np.array([list(map(list,b.matrix_basis)) for b in sc.rig.pose.bones])
        assert np.array_equal(current,before_pose[phase]),('rider pose changed',phase)
        assert all(digest_mesh(o)==geometry[o.name] for o in fixed),('protected mesh changed',phase)
        colliders={'horse':[sc.horse_mesh],'rider_legs':[o for o in st.body if o.name in ('Male_Peasant_Legs','Male_Peasant_Feet')],
                   'cloak':p.cloak.objects(),'shield':[p.shield.obj]}
        row={'phase':phase}
        for name,objects in colliders.items():
            assert objects,name
            row[name]=p.cc.crossings([armor.ob],p.cc.tree_of(objects))
        row['head_horse']=p.cc.crossings([armor.head],p.cc.tree_of([sc.horse_mesh]))
        checks.append(row)
    (OUT/'attachment_checks.json').write_text(json.dumps({'sampled_mace_idle':checks,'protected_source_meshes':geometry,
        'rider_pose_max_drift':0,'fingers':'exact source mesh and complete rider matrix_basis preserved',
        'coverage':'12 mace-idle output phases; not continuous collision proof; lance, gaits, attacks and deaths pending'},indent=2))
    cam=hc.gk.ensure_camera('Cataphract_Barding_R2')
    palette=(.800,.109,.219)
    def draw(name,facing,after,phase=1,close=False,fam='A'):
        sc.tt.rotation_euler.z=0;p.pose('idle_'+fam,phase,False)
        st.team_colour(palette);p.cloak.tint(palette);p.shield.tint(palette)
        armor.enable(after);armor.show(phase)
        sc.tt.rotation_euler.z=hc.facing_turn(facing);bpy.context.view_layer.update()
        if close:
            point=sc.horse.matrix_world @ sc.horse.pose.bones['Head'].matrix @ Vector((0,.16,.055))
            hc.gk.aim_camera(cam,point,Vector(hc.GAME_DIR),.83);size=(640,640)
        else:
            c=original['cameras'][str(facing)];hc.gk.aim_camera(cam,Vector(c['target']),Vector(c['direction']),c['ortho']);size=(640,640)
        path=OUT/'frames'/f'{name}.png';path.parent.mkdir(parents=True,exist_ok=True)
        hc.gk.render_png(cam,path,size)
        print('## rendered',name,flush=True)
    for facing in (3,5,4):
        for after in (False,True):draw(f"{'after' if after else 'before'}_f{facing}",facing,after)
    for facing in (3,5,4):draw(f'head_after_f{facing}',facing,True,close=True)
    if '--fit-only' not in sys.argv:
        for facing in (2,1,0,7,6):draw(f'after_f{facing}',facing,True)
        for phase in range(1,13):
            for facing in (5,4):draw(f'idle_{phase:02d}_f{facing}',facing,True,phase)
        draw('lance_after_f4',4,True,fam='B')
        sc.tt.rotation_euler.z=0;p.pose('idle_A',1,False);armor.enable(True);armor.show(1)
        scene.frame_set(1);p.pose('idle_A',1,False);armor.show(1);bpy.context.view_layer.update()
        # Private proof blend: original source is never saved over.
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_barding_R2_PROOF.blend'))
    cat_horse.verify_inputs(frozen)
    (OUT/'manifest.json').write_text(json.dumps({'source':str(unit.BLEND.relative_to(R)),'source_sha256':frozen,
        'pinned_common_git':cat_horse.PINNED_COMMIT,'allowed':'new connected horse barding backing, barding materials and head defense only',
        'protected':'rider/horse source meshes, rider fingers and poses, shield, weapons, cape and all runtime/sprites',
        'physics':physics,'checks':checks,'render':{'engine':'CYCLES','samples':8,'lighting':cfg['lighting']['preset'],'pixels':640},
        'review':'pending','installed':False},indent=2))
    print('## completed armor review',flush=True)

if __name__=='__main__':main()
