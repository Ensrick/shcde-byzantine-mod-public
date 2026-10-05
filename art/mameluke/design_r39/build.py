"""Reorient the complete bow/case flat along the left flank, exposed limb aft."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk,recurve_bow as rb
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=json.loads((H.parent/'design_r38/manifest.json').read_text())
source=Path(previous['candidate']);assert sha(source)==previous['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
names=[previous['bow_object'],'Mameluke_R38_Curved_Leather_Bow_Case','Mameluke_R38_Bow_Case_Rolled_Lip','Mameluke_R38_BR_Braced_Bowstring']
parts=[bpy.data.objects[n] for n in names];bow=parts[0];saved=bow.data
before_blocks={kind:set(getattr(bpy.data,kind).keys()) for kind in ('meshes','materials','images')}
rb.MODEL_BLEND=Path(previous['native_bow_source']);rb.MODEL_DATA=Path(previous['native_bow_data'])
assert sha(rb.MODEL_BLEND)==previous['native_bow_source_sha256'] and sha(rb.MODEL_DATA)==previous['native_bow_data_sha256']
rb.use_model(bow,'bow','cavalry')
targets=[bpy.data.objects[n] for n in ('Mameluke_Dark_Metal_Lamellar_R8','Mameluke_Seljuk_Eagle_Shield_R28','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor')]
trees={o.name:gk.world_bvh(o) for o in targets}
# Horse forward=-Y, rear=+Y. Bow +Z is its exposed upper limb. Bow plane
# normal +X matches the flank: no yaw cant, no outward-projecting limb.
axis=Vector((0,math.cos(math.radians(25)),math.sin(math.radians(25))))
trials=[];found=False
# Case mouth below the belt, on the horse flank rather than against the
# rider's broad armored thigh. Search bounded placement, not limb anatomy.
positions=[(x,y,z) for z in (1.38,1.32,1.44) for y in (.02,.10,-.10) for x in (.375,.395,.415,.435,.455,.475)]
for x,y,z in positions:
    world=gk.frame((x,y,z),axis,(1,0,0),primary_axis='Z',secondary_axis='X')
    assert world.to_3x3().col[0].dot(Vector((1,0,0)))>.99999
    for o in parts:o.matrix_world=world
    bpy.context.view_layer.update()
    contacts={}
    for o in (bow,parts[1]):
        tree=gk.world_bvh(o);contacts[o.name]={n:len(tree.overlap(t)) for n,t in trees.items()}
    trials.append({'flank_origin_m':[x,y,z],'contacts':contacts})
    if sum(v for row in contacts.values() for v in row.values())==0:
        found=True;break
if not found:
    (H/'rejected_fit_trials.json').write_text(json.dumps(trials,indent=2))
    diagnostics={}
    for obj in (bow,parts[1],targets[0]):
        co,tri=gk.world_mesh(obj)
        diagnostics[obj.name]={'world_matrix':list(map(list,obj.matrix_world)),
                              'evaluated_bounds':[co.min(axis=0).tolist(),co.max(axis=0).tolist()]}
    co,tri=gk.world_mesh(targets[0]);ptree=gk.world_bvh(parts[1]);pairs=ptree.overlap(trees[targets[0].name])
    ids=sorted({j for _,j in pairs});points=co[tri[ids].flatten()]
    diagnostics['case_contact_body_bounds']=[points.min(axis=0).tolist(),points.max(axis=0).tolist()] if ids else None
    diagnostics['body_modifiers']=[(o.name,o.type,o.show_viewport,o.show_render) for o in targets[0].modifiers]
    (H/'contact_location_probe.json').write_text(json.dumps(diagnostics,indent=2))
    raise RuntimeError('No close flank fit; stop for review rather than moving farther out')
assert world.to_3x3().col[0].dot(Vector((1,0,0)))>.99999
assert world.to_3x3().col[2].y>.90
straps=['Mameluke_R38_Kit_Suspension_2','Mameluke_R38_Kit_Suspension_3']
for name,start,local_end in zip(straps,[(.240,-.18,1.61),(.232,-.08,1.59)],[(.026,-.045,-.045),(.026,-.035,-.23)]):
    obj=bpy.data.objects[name];end=world@Vector(local_end);start=Vector(start)
    mid=(start+end)/2;mid.z-=.015
    inv=obj.matrix_world.inverted();points=obj.data.splines[0].points
    assert len(points)==3
    for p,co in zip(points,(start,mid,end)):p.co=(*(inv@co),1)
bow.data=saved
removed={}
for kind in ('meshes','materials','images'):
    blocks=getattr(bpy.data,kind);new=[b for b in blocks if b.name not in before_blocks[kind] and 'gear_model' in b]
    removed[kind]=[b.name for b in new]
    for b in new:blocks.remove(b)
assert bow.data==saved and 'gear_model' not in bow.data
D=Path('D:/CodexArt/shcde-mameluke-design/design_r39');D.mkdir(parents=True,exist_ok=True)
dest=D/'Mameluke_Bow_Flat_Aft_On_Flank_R39.blend';assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={**previous,'source':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),
   'review_directory':str(D/'review'),'changed_world_objects':names,'changed_curve_points':straps,
   'bow_case_world':list(map(list,world)),'flank_angle_above_horizontal_deg':25,'flank_fit_trials':trials,
   'removed_native_bow_blocks':removed,'scope':'Only bow, case, lip and string rigid placement, plus two suspension straps. Native plane flat to left flank; upper exposed limb points rearward. Existing rider/hands/shield/scabbard/quiver/horse/materials exact.',
   'author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R39 flat rearward bow/case fitted',json.dumps(trials[-1]),flush=True)
