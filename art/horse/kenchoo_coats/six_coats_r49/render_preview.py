"""Material-only R49 review on the exact saved Border Rider R47 scene."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE),str(REPO/'art/border_rider/candidates/shared_mount')]
import material_coats as coats
import straight_jab_r47 as jab
base=jab.base
OUT=HERE.parent/'review/six_coats_r49';OUT.mkdir(parents=True,exist_ok=True)
WORK=HERE/'_work';WORK.mkdir(parents=True,exist_ok=True)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def mesh(obj):
    data=obj.data
    return digest({'co':[list(v.co) for v in data.vertices],'faces':[list(p.vertices) for p in data.polygons],
        'uv':[(uv.name,[list(v.uv) for v in uv.data]) for uv in data.uv_layers],
        'weights':[[(g.group,g.weight) for g in v.groups] for v in data.vertices],
        'world':list(map(list,obj.matrix_world)),'visibility':[obj.hide_render,obj.hide_get()]})
def pose():
    return {o.name:digest([(b.name,list(map(list,b.matrix_basis))) for b in o.pose.bones])
            for o in bpy.data.objects if o.type=='ARMATURE'}
def normal_links(mat):
    nt=mat.node_tree
    return [(name,[(l.from_node.name,l.from_socket.identifier) for l in nt.nodes['Principled BSDF'].inputs[name].links])
            for name in ('Normal','Specular Tint','Metallic','Roughness')]

def main():
    source=Path(bpy.data.filepath);source_hash=sha(source)
    assert source_hash==json.loads((jab.OUT/'build_receipt.json').read_text())['candidate_sha256']
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    protected={o.name:mesh(o) for o in bpy.data.objects if o.type=='MESH'};bones=pose()
    body=bpy.data.objects[coats.original.BODY];baseline=body.data.materials[0]
    # Signature helper from the exact loaded review recipe.
    import idle_padded_r6
    old_materials={m.name:idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    body_node_links=normal_links(baseline)
    original_files={str(p):sha(p) for p in coats.original.TEXTURES.glob('*.png')}
    original_files[str(coats.original.TEXTURES/'manifest.json')]=sha(coats.original.TEXTURES/'manifest.json')
    base.rs.setup_render(base.CFG,16);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('Border_Rider_R49_CoatReview');files={};reports=[]
    for coat in coats.COATS:
        row=coats.apply_coat(body,coat,baseline)
        assert normal_links(body.data.materials[0])==body_node_links
        for heading in ((2,5,0) if coat in coats.PARAMETERS else (2,5)):
            direction=Matrix.Rotation(-base.hc.facing_turn(heading),3,'Z')@Vector(base.hc.GAME_DIR)
            base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),direction,4.25)
            dest=OUT/'frames'/f'{coat}_f{heading}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(640,640));files[dest.name]=sha(dest)
        # Save new coats only, retaining all source animation and equipment.
        if coat in coats.PARAMETERS:
            path=WORK/f'Border_Rider_{coat}_R49.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
            row['candidate_scene']=str(path);row['candidate_sha256']=sha(path)
        reports.append(row)
        assert pose()==bones
        for name,value in protected.items():assert mesh(bpy.data.objects[name])==value,name
        for name,value in old_materials.items():assert idle_padded_r6.material_signature(bpy.data.materials[name])==value,name
        print('## R49 material-only coat',coat,flush=True)
    assert sha(source)==source_hash
    for path,value in original_files.items():assert sha(path)==value,path
    manifest={'source_scene':str(source),'source_sha256':source_hash,'coats':reports,'rendered_files_sha256':files,
        'coats_order':list(coats.COATS),'pose':'R47 frame 1, unchanged low-thrust ready pose',
        'protected_mesh_sha256':protected,'protected_rig_pose_sha256':bones,'protected_material_sha256':old_materials,
        'original_coat_files_sha256':original_files,
        'lighting':'Cycles, existing atlas lights/tints, 16 samples','render_resolution':[640,640],
        'checks':{'protected_meshes':len(protected),'protected_rigs':len(bones),'protected_materials':len(old_materials),
            'normal_specular_metallic_roughness_links_unchanged':True,'source_scene_unchanged':True},
        'scope':'Two selectable 3D coat materials; original four coats unchanged. No geometry, animation, team colour or runtime edits.',
        'author_review':'pending','installed':False}
    (WORK/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

if __name__=='__main__':main()
