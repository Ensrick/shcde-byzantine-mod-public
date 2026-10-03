"""Camera-only eight-side review: current R47 jab and preserved R40 spear cycle."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import straight_jab_r47 as jab
base=jab.base;OUT=base.ART/'border_rider/review/all_sides_r48'

def direction(heading):
    return Matrix.Rotation(-base.hc.facing_turn(heading),3,'Z')@Vector(base.hc.GAME_DIR)

def native():
    receipt=json.loads((jab.OUT/'build_receipt.json').read_text(encoding='utf-8'))
    checked=json.loads((jab.OUT/'saved_checks.json').read_text(encoding='utf-8'))
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']==checked['candidate_sha256']
    rig=bpy.data.objects[base.br.RIG];assert rig.animation_data.action.name==jab.ACTION
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R48_Eight_Sides')
    files={}
    for heading in range(8):
        for frame in range(1,50,2):
            bpy.context.scene.frame_set(frame)
            base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),direction(heading),4.7)
            dest=OUT/'frames/low_thrust'/f'h{heading}'/f'{frame:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(480,480))
            files[str(dest.relative_to(OUT))]=base.sha(dest)
        print('## R48 low thrust side',heading+1,flush=True)
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    report={'candidate_scene':bpy.data.filepath,'candidate_sha256':receipt['candidate_sha256'],
        'source_action':jab.ACTION,'source_checks_sha256':base.sha(jab.OUT/'saved_checks.json'),
        'operation':'Camera-only; original native action, bones, meshes, sockets and material content unchanged.',
        'facings':8,'sample_frames':list(range(1,50,2)),'fps':24,'cycle_ms':2000,'resolution':[480,480],
        'rendered_files_sha256':files,'renderer':'Cycles, atlas lighting/materials, eight samples',
        'checks_reused':'97 joint/grip/contact and 97 direction samples on exactly this saved native scene.',
        'author_review':'pending','installed':False}
    (OUT/'low_thrust_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

def legacy():
    import melee_free_reins_r40 as old
    prior=old.prior;original_render=base.hc.gk.render_png;original_setup=base.rs.setup_render;files={}
    previous=json.loads((old.OUT/'manifest.json').read_text(encoding='utf-8'))
    prior.OUT=OUT/'legacy_cycle';old.reins.apply=old.free_reins
    def render(cam,path,size):
        path=Path(path)
        if path.parent.name!='side':return
        phase=int(path.stem)
        for heading in range(8):
            base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),direction(heading),4.7)
            dest=OUT/'frames/earlier_spear_cycle'/f'h{heading}'/f'{phase:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            original_render(cam,dest,(480,480));files[str(dest.relative_to(OUT))]=base.sha(dest)
    try:
        base.hc.gk.render_png=render
        base.rs.setup_render=lambda cfg,samples:original_setup(cfg,8)
        prior.main()
    finally:
        base.hc.gk.render_png=original_render;base.rs.setup_render=original_setup
    result=json.loads((prior.OUT/'manifest.json').read_text(encoding='utf-8'))
    assert result['material_signatures']==previous['material_signatures']
    for a,b in zip(result['checks'],previous['checks']):
        for key in ('phase','body_and_right_arm_solve','left_original_fist_error_m','right_spear_palm_error_m','seat'):
            assert a[key]==b[key],('Changed R40 source choreography',key,a['phase'])
    result.update({'operation':'Reproduce R40 without motion/fitting edits; replace only the three review cameras with eight native camera azimuths.',
        'previous_receipt_sha256':base.sha(old.OUT/'manifest.json'),'facings':8,'resolution':[480,480],
        'rendered_files_sha256':files,'rein_checks':old.CHECKS[:-1],
        'limitations':'Older two-strike upper spear choreography, not the R47 low jab. Original R40 joint/cloth/contact limitations remain; not protected by the R44 native right-arm controls.',
        'author_review':'pending','installed':False})
    (OUT/'earlier_spear_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    legacy() if '--legacy' in sys.argv else native()
