"""Material-only R43 comparison from the two frozen R42 scenes."""
import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
OUT=HERE/'review';WORK=HERE/'_work'
OUT.mkdir(exist_ok=True);WORK.mkdir(exist_ok=True)
sys.path[:0]=[str(HERE.parent),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import apply_coat as coats,common as c,gear_kit as gk
oldfile=WORK/'apply_coat_r42.py'
namespace={'__file__':str(HERE.parent/'apply_coat.py')}
exec(compile(oldfile.read_text(),str(oldfile),'exec'),namespace)
old_apply=namespace['apply_coat']
source=json.loads((HERE.parent/'darker_black_r42/receipt.json').read_text());rows=[]
textures={str(p.relative_to(R)):c.sha(p) for p in coats.TEXTURES.glob('*.png')}
def graph(mat):
    def value(s):
        v=getattr(s,'default_value',None)
        if v is None or isinstance(v,(str,int,float,bool)):return v
        try:return list(v)
        except TypeError:return str(v)
    nt=mat.node_tree
    return c.digest({'diffuse':list(mat.diffuse_color),'nodes':sorted([
        {'name':n.name,'type':n.bl_idname,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,
         'inputs':[value(s) for s in n.inputs],'outputs':[value(s) for s in n.outputs]}
        for n in nt.nodes],key=lambda n:n['name']),
        'links':sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)})
for entry in source['actors']:
    actor=entry['actor'];p=R/entry['scene'];assert c.sha(p)==entry['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p))
    body=bpy.data.objects[coats.BODY];original=body.data.materials[0]
    private=original.copy();private.name='KenchooCoat_R43_Private';body.data.materials[0]=private
    meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
    states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o!=body}
    body_state=c.state(body);body_state.pop('materials')
    rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    mats={m.name:c.material_hash(m) for m in bpy.data.materials if m!=private}
    norms={o.name:c.digest([list(n.vector) for n in o.data.corner_normals]) for o in bpy.context.scene.objects if o.type=='MESH'}
    # Both old and current helper on the same material must yield identical
    # non-black graphs, including full restoration of the source IOR level.
    switches={}
    for coat in ['Bay','IronGrey','Chestnut']:
        old_apply(body,coat);expected=graph(private)
        coats.apply_coat(body,'Black');coats.apply_coat(body,coat)
        assert graph(private)==expected,coat
        switches[coat]=True
    camera=bpy.data.objects['R42_Black_Coat_Review'];scene=bpy.context.scene
    # Keep the exact R42 camera/lights/render settings/pose for comparison.
    files={}
    for state in ['before','after']:
        if state=='before':
            coats.apply_coat(body,'Black',black_gain=.4,black_specular_gain=1.)
            old_apply(body,'Black')
        else:coats.apply_coat(body,'Black')
        image=OUT/(actor+'_'+state+'.png');gk.render_png(camera,image,(680,760))
        files[state]={'path':str(image.relative_to(R)),'sha256':c.sha(image)}
    signature=graph(private);coats.apply_coat(body,'Black');assert graph(private)==signature
    assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
    assert all(c.digest([list(v.vector) for v in bpy.data.objects[n].data.corner_normals])==h for n,h in norms.items())
    assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
    actual=c.state(body);actual.pop('materials');assert actual==body_state
    assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
    assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items())
    candidate=WORK/(actor+'_Darker_Black_R43.blend');bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    rows.append({'actor':actor,'source':entry['scene'],'source_sha256':entry['scene_sha256'],'files':files,
        'scene':str(candidate.relative_to(R)),'scene_sha256':c.sha(candidate),'base_gain':coats.BLACK_COAT_GAIN,'specular_gain':coats.BLACK_SPECULAR_GAIN,
        'checks':{'meshes':len(meshes),'rigs':len(rigs),'protected_materials':len(mats),'geometry_uv_weights_normals_and_poses_exact':True,
                  'other_materials_exact':True,'non_black_shader_switches_exact':switches,'black_reapply_exact':True}})
    print('## R43 darker Black complete',actor,flush=True)
assert all(c.sha(R/p)==h for p,h in textures.items())
(HERE/'receipt.json').write_text(json.dumps({'actors':rows,'shared_helper_sha256':c.sha(HERE.parent/'apply_coat.py'),
    'r42_helper_sha256':c.sha(oldfile),'coat_textures_unchanged':textures,
    'scope':'Black-only base color and specular intensity; original maps, roughness, normals, poses, geometry, other coats unchanged. Matched static Cycles renders; no sprites or deployment.',
    'author_review':'Pending R43 darker Black; five other coats accepted','installed':False},indent=2))
