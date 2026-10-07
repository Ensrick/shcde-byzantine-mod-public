"""Export private packed-map diagnostics without modifying the saved source."""
import json
from pathlib import Path
import sys
import bpy
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import selection
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene;bank=json.loads(scene['r12_bank'])
selection.select(scene,'templar','team_on_white','heater','gold',True)
report={};images={}
for key in ('Hospitaller R11 | rider body','Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
    obj=bpy.data.objects[bank['copies'][key]]
    mats=[]
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        mats.append(dict(name=mat.name,textures=[dict(node=n.name,image=n.image.name,size=list(n.image.size),
                         colorspace=n.image.colorspace_settings.name,vector=[l.from_node.name for l in n.inputs['Vector'].links])
                         for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image],
                         shader_inputs={n.name:{s.name:[l.from_node.name for l in s.links] for s in n.inputs if s.is_linked}
                                        for n in mat.node_tree.nodes if n.type in ('BSDF_PRINCIPLED','NORMAL_MAP')}))
        for node in mat.node_tree.nodes:
            if node.type=='TEX_IMAGE' and node.image:
                images[node.image.name]=node.image
    report[key]=mats
for name in ('Templar_Base_color.png','Templar_Normal.png','Templar_Roughness.png'):
    if name in bpy.data.images:
        images[name]=bpy.data.images[name]
for index,(name,image) in enumerate(images.items()):
    copy=image.copy();copy.file_format='PNG';copy.filepath_raw=str(out/f'map_{index:02}.png')
    copy.save()
    print(json.dumps(dict(index=index,name=name,size=list(image.size),colorspace=image.colorspace_settings.name)))
(out/'materials.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
