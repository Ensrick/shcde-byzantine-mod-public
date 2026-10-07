"""Freeze the selected R52 native assembly for cheap saddle-gap iterations.
No source geometry, material, skin or simulation changes.
"""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent
OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r56');OUT.mkdir(parents=True,exist_ok=True)
src=H.parent/'design_r52/render.py'
code=src.read_text().split('checks=[]')[0]
code=code.replace("H/'render_setup_receipt.json'",f"Path({(H/'capture_setup_receipt.json').as_posix()!r})")
# Keep the R52 input/output cache paths intact, but never run/write its audit/render.
g={'__file__':str(src),'__name__':'__main__'}
exec(compile(code,str(src),'exec'),g)
r51=g['g']
g['pose'](0,True)
scene=bpy.context.scene
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
data={};meta={};frozen=[]
for ph in range(33):
    # Native original cycle; the armor includes its actual final cache sample.
    if ph<32:g['pose'](ph,True)
    else:
        g['pose'](0,True)
        for nm,o in r51['garments'].items():o.data.vertices.foreach_set('co',r51['loop'][nm][32].ravel());o.data.update()
        g['trim'].data.vertices.foreach_set('co',g['candidate'][32].ravel());g['trim'].data.update()
        bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in visible:
        e=ob.evaluated_get(dg);me=e.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
        q=np.array([e.matrix_world@v.co for v in me.vertices],dtype=np.float32)
        if ph==0:
            cp=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);cp.transform(e.matrix_world)
            fo=bpy.data.objects.new('R56_Frozen_'+ob.name,cp)
            for i,s in enumerate(ob.material_slots):
                if i<len(cp.materials):cp.materials[i]=s.material
            frozen.append(fo)
            meta[ob.name]={'frozen':fo.name,'vertices':len(q),'faces':len(cp.polygons),'materials':[s.material.name if s.material else None for s in ob.material_slots]}
            data[ob.name]=[]
        assert len(q)==meta[ob.name]['vertices'],('Topology changed',ob.name,ph)
        data[ob.name].append(q);e.to_mesh_clear()
    if ph%8==0:print('## R56 captured original phase',ph,flush=True)
for o in list(scene.objects):
    if o.type not in ('LIGHT','CAMERA'):scene.collection.objects.unlink(o) if o.name in scene.collection.objects else None
# Collections may retain native children: remove old objects from this scene only.
for o in visible:o.hide_render=True
for o in frozen:scene.collection.objects.link(o)
for o in scene.objects:
    if o.type=='MESH' and o not in frozen:o.hide_render=True
np.savez_compressed(OUT/'original_assembly.npz',**{k:np.array(v) for k,v in data.items()},rear_inner=g['r7p'])
# Raw rear template is the identity source for a new additive strip.
raw=g['r7'].data.copy();raw.vertices.foreach_set('co',g['r7p'][0].ravel());raw.update()
template=bpy.data.objects.new('R56_Original_Rear_Inner_Template',raw);scene.collection.objects.link(template);template.hide_render=True
for i,s in enumerate(g['r7'].material_slots):raw.materials[i]=s.material
meta['rear_template']=template.name
(OUT/'assembly.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
scene.render.resolution_x=scene.render.resolution_y=640
scene.camera=r51['cam']
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Original_R52_Frozen_Assembly.blend'))
r51['VIEWS']['gap_left']=(Vector((.17,-.10,1.2)),(-1,.2,-.32),1.25)
r51['VIEWS']['gap_right']=(Vector((-.17,-.10,1.2)),(1,.2,-.32),1.25)
r51['VIEWS']['gap_top']=(Vector((0,-.08,1.2)),(-.5,.1,-1),1.4)
for view in ('gap_left','gap_right','gap_top'):
    r51['shoot'](OUT/'inspection'/f'{view}.png',view,640)
print('## R56 original full-material assembly saved',flush=True)
