"""Native exact-fitted-source outfit review, with the existing sprite lighting."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r74')]
import guard as g,idle as old
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
assert g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene'])
s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
assert all(g.geo(bpy.data.objects[n])==v for n,v in S['original_mesh_hashes'].items())
assert all(old.c.rig_hash(bpy.data.objects[n])==v for n,v in S['original_rig_hashes'].items())
for row in S['parts']:
    ob=bpy.data.objects[row['object']]
    assert g.geo(ob)==row['geometry']
    assert [g.material(sl.material) for sl in ob.material_slots]==row['source_material_signatures']
bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text(encoding='utf-8'))
assert g.sha(rb.MODEL_BLEND)==bow['private_bow_source_sha256'] and g.sha(rb.MODEL_DATA)==bow['private_bow_data_sha256']
rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,16);old.rs.setup_lights(cfg,'hoplite-b')
s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R88 direct source review')
O=Path(S['scene']).parent/Path(S['scene']).stem;O.mkdir(exist_ok=True)
views=[('mounted_quarter',(0,-.3,1.13),(-.7,1,-.28),3.3,(800,800)),
    ('mounted_front',(0,-.3,1.13),(0,1,-.16),3.3,(800,800)),
    ('mounted_side',(0,-.3,1.13),(-1,0,-.12),3.3,(800,800)),
    ('mounted_back',(0,-.3,1.13),(0,-1,-.16),3.3,(800,800)),
    ('rider_front',(0,-.33,1.63),(0,1,-.10),2.45,(640,800)),
    ('rider_side',(0,-.33,1.63),(1,0,-.10),2.45,(640,800)),
    ('rider_back',(0,-.33,1.63),(0,-1,-.10),2.45,(640,800))]
rows=[]
for name,target,direction,ortho,res in views:
    if name=='rider_front':
        for ob in s.objects:
            if ob.type in ['MESH','CURVE'] and ob.name.startswith(('Cataphract_R','Kenchoo_','Mameluke_R56_')):ob.hide_render=True
    old.gk.aim_camera(cam,target,direction,ortho);p=O/(name+'.png')
    assert not p.exists(),'Never overwrite a render from a prior run'
    old.gk.render_png(cam,p,res)
    assert all(old.c.rig_hash(bpy.data.objects[n])==v for n,v in S['original_rig_hashes'].items())
    rows.append(dict(view=name,file=str(p),sha256=g.sha(p),target=target,direction=direction,ortho=ortho,resolution=res))
    print('## R88 native review',name,flush=True)
assert g.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,
    method='Saved native Cycles CPU 16 samples; exact original hoplite-b sprite lighting and fitted source materials. Rider inspection hides horse/tack only in memory. Detailed private bow substituted in memory under original R74 source hashes.',
    author_review='pending',installed=False),indent=2),encoding='utf-8')
