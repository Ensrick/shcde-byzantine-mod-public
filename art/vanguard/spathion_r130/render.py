"""Unobstructed close equipment review; no source geometry/pose/material edits."""
import argparse,json,sys,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);a.out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as checks,importlib.util
sp=importlib.util.spec_from_file_location('r127_paint',H.parent/'appearance_r127/adapter.py');paint=importlib.util.module_from_spec(sp);sp.loader.exec_module(paint)
inputs=json.loads(a.inputs.read_text());receipts=[]
def bounds(objects):
    vs=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    lo=Vector([min(v[i] for v in vs) for i in range(3)]);hi=Vector([max(v[i] for v in vs) for i in range(3)])
    return (lo+hi)/2,(hi-lo).length
for kit in ['rest_sword','rest_javelin']:
    row=next(x for x in inputs if x['kit']==kit);p=Path(row['path']);assert checks.sha(p)==row['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
    meshes={o.name:checks.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
    rigs={o.name:checks.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
    bases={o.name:checks.digest([list(v) for v in o.matrix_basis]) for o in scene.objects}
    visible={o.name:not o.hide_render for o in scene.objects if o.type=='MESH'}
    drawn=[o for o in scene.objects if o.type=='MESH' and o.name.startswith('Drawn_')]
    sheathed=[o for o in scene.objects if o.type=='MESH' and o.name.startswith('Sheathed_')]
    assert len(drawn)==12 and len(sheathed)==18,(len(drawn),len(sheathed))
    # Audit the saved proposal first. A hidden blade inside the scabbard is intentional;
    # all supplied hilt/guard pieces must be visible in the javelin source.
    hilt=[o for o in sheathed if any(t in o.name for t in ['quillon','finial','Pommel_rivet','rounded_grip','Blade_base_cuff'])]
    assert len(hilt)==11,len(hilt)
    assert all(not o.hide_render for o in hilt)==(kit=='rest_javelin')
    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset'])
    scene.render.threads=2;scene.render.use_motion_blur=False;scene.cycles.device='GPU'
    pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
    for d in pref.devices:d.use=d.type=='CUDA'
    assert any(d.use for d in pref.devices)
    bpy.data.objects['Ground'].hide_render=True;paint.set_team((.80,.109,.219))
    cam=gk.ensure_camera('Vanguard_R130_Equipment_Review');out=a.out/kit;out.mkdir(exist_ok=True);images=[]
    def render(name,target,direction,scale,res=(960,1200)):
        gk.aim_camera(cam,target,direction,scale);f=out/(name+'.png');gk.render_png(cam,f,res);images.append(dict(name=name,path=str(f),sha256=checks.sha(f)))
    def restore():
        for o in scene.objects:
            if o.type=='MESH':o.hide_render=not visible.get(o.name,False)
    # Review-only obstruction removal: no shield, strap/rivet or left spare javelins.
    hidden=[n for n in visible if visible[n] and ('Shield' in n or 'Vanguard_Javelin_Left_' in n)]
    for n in hidden:bpy.data.objects[n].hide_render=True
    render('equipped_unobstructed',Vector((0,0,1.02)),(-.35,1,-.12),2.35)
    scab=[o for o in sheathed if not o.hide_render];center,size=bounds(scab)
    for name,direction in [('sheath_front',(0,1,-.1)),('sheath_outer_side',(-1,.35,-.1)),('sheath_rear',(-.4,-1,-.1))]:
        render(name,center,direction,size*1.12)
    # Mouth/hilt close-ups with body visible: prove the actual equipped fit.
    root=bpy.data.objects['SPATHION_SHEATHED__mouth_grip_origin'];mouth=root.matrix_world@Vector((0,0,.06))
    render('mouth_closeup',mouth,(-.35,1,-.2),.39,(1200,1200))
    # Isolated geometry, same transform/materials; remove body occlusion entirely.
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o not in scab
    for name,direction in [('isolated_sheath_face',(-.2,1,-.05)),('isolated_sheath_side',(-1,.2,-.05))]:
        render(name,center,direction,size*1.1)
    if kit=='rest_sword':
        for o in scene.objects:
            if o.type=='MESH':o.hide_render=o not in drawn
        center,size=bounds(drawn);root=bpy.data.objects['SPATHION_DRAWN__grip_origin'];rot=root.matrix_world.to_quaternion()
        for name,local in [('sword_broad_face',(0,1,-.03)),('sword_oblique',(.55,1,-.08)),('sword_edge',(1,.08,-.03))]:
            render(name,center,rot@Vector(local),size*1.15)
        grip=bpy.data.objects['Drawn_Continuous_rounded_grip_and_pommel'];center,_=bounds([grip,bpy.data.objects['Drawn_Short_straight_quillons']])
        render('sword_hilt',center,rot@Vector((.35,1,-.07)),.34,(1200,1200))
    restore()
    assert all(checks.mesh_hash(bpy.data.objects[n])==v for n,v in meshes.items())
    assert all(checks.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items())
    assert all(checks.digest([list(v) for v in bpy.data.objects[n].matrix_basis])==h for n,h in bases.items())
    assert checks.sha(p)==row['sha256']
    receipts.append(dict(kit=kit,source=row,sheathed_hilt_visible=kit=='rest_javelin',hilt_part_count=len(hilt),review_only_hidden=hidden,geometry_rigs_transforms_source_bytes_preserved=True,images=images))
(a.out/'receipt.json').write_text(json.dumps(receipts,indent=2)+'\n');print('R130 UNOBSTRUCTED EQUIPMENT REVIEW COMPLETE',flush=True)
