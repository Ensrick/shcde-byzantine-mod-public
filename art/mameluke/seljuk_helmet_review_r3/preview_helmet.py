"""Static, headless source-gear preview; no rider or production scene is edited."""
from pathlib import Path
import sys,json,hashlib
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'asset_review_r1'))
import preview_assets as base
base.OUT=HERE/'_work/renders';base.OUT.mkdir(parents=True,exist_ok=True)
r=json.loads((HERE/'inventory.json').read_text());src=Path(r['download']);before=hashlib.sha256(src.read_bytes()).hexdigest();assert before==r['sha256']
base.clear();path,fixes,missing=base.load(r)
meshes=[o for o in bpy.data.objects if o.type=='MESH'];assert meshes
report={'source':r,'selected_source':str(path),'meshes':[],'provided_maps':[],'unresolved_images':missing,'views':[],'review_status':'Source gear only; author review pending. No fitting, rigging or export.'}
for o in meshes:report['meshes'].append({'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'materials':[s.material.name if s.material else None for s in o.material_slots]})
for mat in {s.material for o in meshes for s in o.material_slots if s.material}:
    nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for filename,target in [('helmet Base Color.png','Base Color'),('helmet Roughness.png','Roughness'),('helmet Normal.png','Normal')]:
        p=Path(r['root'])/'textures'/filename;assert p.is_file()
        node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(p),check_existing=True)
        for link in list(bs.inputs[target].links):nt.links.remove(link)
        if target!='Base Color':node.image.colorspace_settings.name='Non-Color'
        if target=='Normal':
            normal=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(node.outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],bs.inputs[target])
        else:nt.links.new(node.outputs['Color'],bs.inputs[target])
        report['provided_maps'].append({'material':mat.name,'map':target,'file':str(p)})
    # This metal helmet supplies no metalness map; use the sprite rig's steel
    # shader coefficient while retaining the supplied color/roughness/normal.
    for link in list(bs.inputs['Metallic'].links):nt.links.remove(link)
    bs.inputs['Metallic'].default_value=.9
    if not bs.inputs['Alpha'].is_linked:bs.inputs['Alpha'].default_value=1
report['steel_metallic']=.9
frozen={o:o.matrix_world.copy() for o in bpy.data.objects}
for o in frozen:o.animation_data_clear()
for o,m in frozen.items():o.matrix_world=m
bpy.context.view_layer.update()
report['views'].append(base.render_group('seljuk',meshes,views=[('A',(0,-1,.12)),('B',(1,-1,.25)),('C',(1,0,.12)),('D',(0,1,.12))]))
assert hashlib.sha256(src.read_bytes()).hexdigest()==before
(HERE/'render_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Seljuk source review complete',flush=True)
