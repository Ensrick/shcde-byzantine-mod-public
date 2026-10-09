"""Native preview of one common bake with different accepted shield designs."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np
sys.path.insert(0,str(R/'art/hoplite/sprites'))
import render_sprites as rs,gear_kit as gk

receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
checks=json.loads((H/'saved_checks.json').read_text(encoding='utf-8'))
assert checks['scene_sha256']==receipt['scene_sha256']==sha(Path(receipt['scene']))
assert checks['status']=='NUMERICAL PASS ONLY','Do not render a contact-failing result as compatible'
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
lightweight=[]
def open_preview(key):
    bpy.ops.wm.open_mainfile(filepath=receipt['scene']);set_frame(1)
    own={n for item in receipt['variants'] for n in item['all_objects']}
    originals=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in own]
    def fingerprint(o):
        v,t=gk.world_mesh(o)
        return hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
    before={o.name:fingerprint(o) for o in originals}
    removed=[]
    for item in receipt['variants']:
        if item['key']!=key:
            for name in item['all_objects']:
                bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True);removed.append(name)
        else:
            for name in item['all_objects']:
                o=bpy.data.objects[name];o.hide_render=False;o.hide_set(False)
    if key.startswith('almond'):
        bpy.data.objects.remove(bpy.data.objects[receipt['round_ground_contact']['object']],do_unlink=True)
    bpy.context.view_layer.update()
    assert before=={o.name:fingerprint(o) for o in originals},'Preview pruning affected original geometry'
    lightweight.append({'key':key,'removed_only_in_memory_R72_objects':removed,'original_evaluated_meshes_exact_at_frame1':True})
    rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);bpy.context.scene.render.threads=2
    me=bpy.data.meshes.new('R72 Review Ground');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)])
    ground=bpy.data.objects.new('R72 Review Ground',me);bpy.context.scene.collection.objects.link(ground)
    mat=bpy.data.materials.new('R72 Review Gray Ground');mat.use_nodes=True;p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.085,.09,.095,1);p.inputs['Roughness'].default_value=.9;ground.data.materials.append(mat)
    return gk.ensure_camera('R72 Fixed Review Camera')
framing=json.loads((OLD/'teardrop_framing.json').read_text(encoding='utf-8'))
v=framing['game']
for key in ['sentinel_round/flower_border','almond_kite/chevrons_white']:
    # White chevrons reproduce the approved reference; the round uses its exact keys.
    cam=open_preview(key)
    folder=W/('round' if key.startswith('sentinel') else 'teardrop')/'game'
    # Contact/end proofs first; native frozen caches permit direct phase seeking.
    for f in [1,49,193]+[f for f in range(1,194,2) if f not in [1,49,193]]:
        set_frame(f);gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
        gk.render_png(cam,folder/f'p{f:03d}.png',(480,480))
        if f%40==1:print('## shared-bake native',key,f,flush=True)
    # Whole-chain/contact views at meaningful phases; exact R71 cameras retained.
    for view in ['right','opposite']:
        fv=framing[view]
        for f in [1,17,21,33,49,73,193]:
            set_frame(f);gk.aim_camera(cam,fv['target'],fv['direction'],fv['ortho'])
            gk.render_png(cam,W/('round' if key.startswith('sentinel') else 'teardrop')/view/f'p{f:03d}.png',(480,480))
    print('## common-bake representative complete',key,flush=True)

# All appearance previews use the same mounted pose, camera and native lighting.
for i,item in enumerate(receipt['variants']):
    cam=open_preview(item['key']);set_frame(1)
    gk.aim_camera(cam,(0,-.35,1.18),(-.65,1,-math.tan(math.radians(30))),3.4)
    gk.render_png(cam,W/'catalog'/f'{i:02d}.png',(600,600))
    print('## shared-bake appearance',item['key'],flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':receipt['scene_sha256'],'samples':6,'threads':2,'full_views':{'round':97,'teardrop':97},'contact_views_per_shape':14,'catalog':16,'renderer_sha256':sha(Path(rs.__file__)),'sprite_config_sha256':sha(R/'art/hoplite/sprites/sprite_config.json'),'frames':[1,193],'fps':40,'source':'same original R71 teardrop carrier keys for both shapes','lightweight_preview_checks':lightweight,'installed':False},indent=2)+'\n',encoding='utf-8')
