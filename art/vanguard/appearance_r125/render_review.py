"""Bounded current-source review and before/after mask regression probe."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];O=Path('C:/CodexArtReviews/vanguard-r125');V=O/'review';V.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import material_adapter as adapter,gear_kit as gk,render_sprites as rs,anim_cookbook as ac,common as checks
group=json.loads((HERE/'scene_inventory.json').read_text())['source'];source=Path(group['scene']);assert checks.sha(source)==group['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
action=bpy.data.actions[group['action']];rig=next(o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action)
ac.play(rig,action);scene.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.render.use_motion_blur=False;scene.render.threads=2;scene.cycles.device='GPU'
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
for d in pref.devices:d.use=d.type=='CUDA'
assert any(d.use for d in pref.devices),'No CUDA device'
bpy.data.objects['Ground'].hide_render=True
table=bpy.data.objects['Shared_Humanoid_Height'];table.rotation_euler.z=0;bpy.context.view_layer.update()
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
protected={o.name:checks.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
states={o.name:checks.state(o) for o in scene.objects if o.type in ['MESH','ARMATURE']}
rigs={o.name:checks.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
mats={m.name:checks.material_hash(m) for m in bpy.data.materials}
before_slots={o.data:tuple(o.data.materials) for o in visible}
before_indices={data:[p.material_index for p in data.polygons] for data in before_slots}
shared={data.name:[o.name for o in visible if o.data==data] for data in before_slots}
cam=gk.ensure_camera('Vanguard_R125_FixedReview')
gk.aim_camera(cam,Vector((0,0,1.05)),(.28,1,-.32),2.72)
def render(name,res=(480,560)):
    p=V/(name+'.png');gk.render_png(cam,p,res);return {'path':str(p),'sha256':checks.sha(p)}
# Reproduce the previous renderer exactly: it clears live shared data, then
# reads its already replaced slots when it encounters the next instance.
for ob in visible:
    original=list(ob.data.materials);ob.data.materials.clear()
    for m in original or [None]:ob.data.materials.append(adapter.mask_material(m))
scene.view_settings.view_transform='Raw';scene.view_settings.look='None'
legacy=render('legacy_team_mask')
adapter.restore_mask(before_slots)
legacy_index_changes={data.name:sum(p.material_index!=i for p,i in zip(data.polygons,indices)) for data,indices in before_indices.items()}
# Restore the exact protected original after demonstrating the destructive
# legacy operation. This is not a candidate edit or a waiver of the failure.
for data,indices in before_indices.items():
    for p,i in zip(data.polygons,indices):p.material_index=i
corrected=adapter.apply_mask(visible);fixed=render('unique_mesh_team_mask');adapter.restore_mask(corrected)
assert all([p.material_index for p in data.polygons]==indices for data,indices in before_indices.items())
scene.view_settings.view_transform=cfg['render']['view_transform'];scene.view_settings.look=cfg['render']['look']
baseline=render('source_before')
art=json.loads((HERE/'artwork_manifest.json').read_text());change=adapter.install(art[0])
assert all(checks.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items() if n not in [o.name for o in scene.objects if o.type=='MESH' and o.data.name in change['shield_meshes']])
assert all(checks.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
assert all(checks.material_hash(bpy.data.materials[n])==h for n,h in mats.items())
for n,old in states.items():
    current=checks.state(bpy.data.objects[n]);current.pop('materials',None);expect=dict(old);expect.pop('materials',None);assert current==expect,n
records=[]
for a in art:
    adapter.set_pattern(a);adapter.set_team((.80,.109,.219));records.append({'key':a['key'],**render('pattern_'+a['key'])})
adapter.set_pattern(next(a for a in art if a['key']=='tetragrammatic_cross'))
for name,rgb in [('red',(.80,.109,.219)),('blue',(.12,.24,.72)),('green',(.15,.50,.22))]:
    adapter.set_team(rgb);render('team_'+name)
adapter.set_team((.80,.109,.219))
for name,direction in [('front',(0,1,-.20)),('side',(1,0,-.15)),('rear',(0,-1,-.15))]:
    gk.aim_camera(cam,Vector((0,0,1.05)),direction,2.72);render('model_'+name)
gk.aim_camera(cam,Vector((0,0,1.05)),(.28,1,-.32),2.72)
originals=adapter.apply_mask(visible);paintmask=render('paint_team_mask');adapter.restore_mask(originals)
adapter.set_team(None)
# Store only the new shaders/images, rather than fourteen huge actor copies.
library=O/'vanguard_appearance_r125.blend'
newmats={m for m in bpy.data.materials if m.name.endswith('_R125') and not m.name.startswith('R125_Mask_')}
bpy.data.libraries.write(str(library),newmats,fake_user=True,compress=True)
assert checks.sha(source)==group['sha256']
report={'state':'PROPOSED, author review required before full sprite export','source':group,'patterns':records,'new_library':str(library),'library_sha256':checks.sha(library),'change':change,'original_geometry_rigs_attachments_actions_and_materials_preserved':True,'legacy_face_material_index_changes':{k:v for k,v in legacy_index_changes.items() if v},'visible_shared_meshes':{k:v for k,v in shared.items() if len(v)>1},'baseline':baseline,'legacy_mask':legacy,'unique_mesh_mask':fixed,'paint_mask':paintmask,'limits':'Fixed original pose and lighting; approximate team palette in 3D, not game acceptance. No full sprite export/runtime/install.'}
(O/'review_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print('REVIEW COMPLETE',library,flush=True)
