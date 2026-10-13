"""Inspect failed exact-static seam gate; retain raw contacts and native appearance."""
from pathlib import Path
import bpy, sys, json, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
static=read(H.parent/'cape_restore_r90/scene_receipt.json');p=R/static['scene'];assert sha(p)==static['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
ob=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
name='R109 Diagnostic Original Sewn Region'
attr=ob.data.attributes.new(name=name,type='FLOAT',domain='POINT')
weights=np.zeros(285,dtype=np.float32);weights[:30]=1;attr.data.foreach_set('value',weights)
bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
try:
    v=np.empty(len(me.vertices),dtype=np.float32);me.attributes[name].data.foreach_get('value',v)
    regions={p.index:{'minimum':float(v[list(p.vertices)].min()),'maximum':float(v[list(p.vertices)].max())} for p in me.polygons}
finally:ev.to_mesh_clear()
failed=read(H/'head_turn_saved_checks_N_exact_static_seam_FAILED.json')
all_ids=sorted({i for row in failed['cape_contacts'] for i in row['outside_approved_static_seam_cape_triangles']['R97_Cataphract_R83_Full_Original_Torso']})
worst=max(failed['cape_contacts'],key=lambda x:x['outside_approved_static_seam_pairs']['R97_Cataphract_R83_Full_Original_Torso'])
report={'status':'DIAGNOSTIC; no passed clearance inferred','failed_check':'head_turn_saved_checks_N_exact_static_seam_FAILED.json',
        'source_sewn_group':'R90 Sewn Contact Exclusion: original first30 vertices only',
        'all_new_contact_polygon_regions':{i:regions[i] for i in all_ids},
        'minimum_source_exclusion_weight':min(regions[i]['minimum'] for i in all_ids),
        'maximum_source_exclusion_weight':max(regions[i]['maximum'] for i in all_ids),
        'worst_phase':worst['frame'],'new_polygon_count':len(all_ids)}
rec=read(H/'head_turn_scene_receipt.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
cfg=read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.render.use_motion_blur=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=gk.ensure_camera('R109 Fitted-seam diagnostic');rows=[]
for phase in [0,worst['frame']]:
    s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update()
    for name,direction in {'front':(0,1,-.1),'right':(1,0,-.1),'left':(-1,0,-.1),'rear':(0,-1,-.1)}.items():
        gk.aim_camera(cam,(0,.08,1.87),direction,1.25)
        dest=W/'fit_N_diagnostic'/f'p{phase:05.1f}_{name}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
        gk.render_png(cam,dest,(720,720));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)})
    print('## R109 actual sewn-region diagnostic phase',phase,flush=True)
report['native_views']=rows
(H/'seam_region_diagnostic_N.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('## R109 source seam weights',report['minimum_source_exclusion_weight'],report['maximum_source_exclusion_weight'],'new polygons',len(all_ids),flush=True)
