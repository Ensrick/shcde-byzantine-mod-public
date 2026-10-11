"""Read-only approved-asset and gear-only library inventory, never import actors."""
from pathlib import Path
import json,hashlib,bpy,sys
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
def read(rel):
    p=R/rel;d=json.loads(p.read_text(encoding='utf8'));inputs[rel]=sha(p);return d
def check(path,digest):
    p=R/path;found=p.exists();actual=sha(p) if found else None
    return {'path':path,'expected_sha256':digest,'actual_sha256':actual,'exists':found,'matches':actual==digest}
inputs={}
catalog=read('art/cataphract/shields/current_review_catalog.json');old=read('art/cataphract/shields/catalog.json')
mounted=read('art/cataphract/review/movement_shields_r77/scene_receipt.json');approval=read('art/cataphract/review/movement_shields_r77/author_approval.json')
walk=read('art/cataphract/review/sprite_pilot_r96/approved_sources.json')['actions'][0]
assert walk['action']=='walk';source=check(mounted['scene'],mounted['scene_sha256']);assert source['matches'] and approval['scene_sha256']==mounted['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/mounted['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();carrier=bpy.data.objects['Cataphract_Shield'];inv=np.array(carrier.matrix_world.inverted());parts=[]
assert len(mounted['variants'])==16 and {v['key'] for v in mounted['variants']}=={v['key'] for v in catalog['entries']}
for v in mounted['variants']:
    meshes=[]
    for n in v['parts']:
        o=bpy.data.objects[n];xyz,tri=gk.world_mesh(o);local=(np.column_stack([xyz,np.ones(len(xyz))])@inv.T)[:,:3]
        mats=[]
        for m in o.data.materials:
            if not m:continue
            mats.append({'name':m.name,'team_colour':bool(m.get('team_colour')),'team_color_region':m.get('team_color_region'),'mask_eligibility_node':bool(m.use_nodes and m.node_tree.nodes.get('Sprite_Team_Mask_R11')),'images':[{'name':q.image.name,'packed':bool(q.image.packed_file),'filepath':q.image.filepath} for q in m.node_tree.nodes if q.type=='TEX_IMAGE' and q.image] if m.use_nodes else []})
        meshes.append({'object':n,'vertices':len(xyz),'triangles':len(tri),'carrier_local_bounds_m':[local.min(axis=0).tolist(),local.max(axis=0).tolist()],'carrier_local_vertices_sha256':hashlib.sha256(local.astype('<f8').tobytes()).hexdigest(),'uv_layers':list(o.data.uv_layers.keys()),'attributes':list(o.data.attributes.keys()),'materials':mats,'visible_at_source_frame0':not o.hide_render})
    parts.append({'key':v['key'],'shape':v['shape'],'parts':meshes,'all_object_names':v['all_objects'],'scope':'Gear geometry only; source rider/bones are obsolete relative to R81 and must never be transferred.'})
assert check(mounted['scene'],mounted['scene_sha256'])['matches']
libraries=[]
for v in old['entries']:
    integrity=check(v['library'],v['library_sha256']);objects=[]
    if integrity['matches']:
        with bpy.data.libraries.load(str(R/v['library']),link=False) as (src,dst):objects=list(src.objects)
    libraries.append({'key':v['key'],'integrity':integrity,'library_objects':objects,'expected_objects':sorted(v['objects'].values()),'gear_only_named_object_inventory_matches':bool(integrity['matches'] and sorted(objects)==sorted(v['objects'].values())),'in_current_catalog':v['key'] in {e['key'] for e in catalog['entries']},'limits':'Object directory only, no append/material-dependency or current-shape equivalence test. Matching key does not prove the updated silhouette is packaged.'})
coats=read('art/cataphract/review/horse_coats_r41/manifest.json');black=read('art/horse/kenchoo_coats/darker_black_r43/receipt.json');currentblack=next(x for x in black['actors'] if x['actor']=='Cataphract')
horses=[]
for v in coats['variants']:
    selected=currentblack if v['coat']=='Black' else v
    horses.append({'coat':v['coat'],'current_art_donor':check(selected['scene'],selected['scene_sha256']),'superseded_black_preview':check(v['scene'],v['scene_sha256']) if v['coat']=='Black' else None,'runtime_pool_current':v['coat'] in ['Bay','Black','IronGrey','Chestnut'],'scope':'Accepted appearance donor, not a current-outfit motion scene. Copy horse material branches/texture bindings only, never its old rider/rig.'})
appearance=[{'key':v['key'],'source':check(v['scene'],v['scene_sha256'])} for v in catalog['entries']]
actions=read('art/cataphract/review/sprite_pilot_r96/approved_sources.json')['actions'];native_actions=[{'action':v['action'],'source':check(v['scene'],v['sha256']),'receipt':check(v['receipt'],v['receipt_sha256']),'approval':check(v['author_approval'],v['approval_sha256'])} for v in actions]
missing_current_keys=sorted({v['key'] for v in catalog['entries']}-{v['key'] for v in old['entries']})
report={'status':'READ-ONLY coverage audit, no new approval or asset replacement','inputs':inputs,'canonical_mounted_source':source,'current_shields':parts,'catalog_actor_sources':appearance,'legacy_gear_libraries':libraries,'current_keys_missing_gear_library':missing_current_keys,'horse_art_donors':horses,'approved_scale_action_sources':native_actions,'scope':'Actual native frame0 gear inventory and file/object integrity. No change/save of any scene, no render, no whole-action/contact certification, no runtime or install.'}
dest=H/'audit_receipt.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2)+'\n');print('## R99 audit16 current shields,',len(libraries),'legacy gear libraries,6 coat donors,11 approved scale actions; missing library keys',len(missing_current_keys),flush=True)
