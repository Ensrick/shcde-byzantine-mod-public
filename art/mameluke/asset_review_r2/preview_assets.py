"""Review only: remove H4's independent mask, inspect other downloaded gear."""
import sys,json,hashlib
from pathlib import Path
import bpy,bmesh
HERE=Path(__file__).resolve().parent;R1=HERE.parent/'asset_review_r1'
sys.path.insert(0,str(R1))
import preview_assets as base
base.OUT=HERE/'_work/renders';base.OUT.mkdir(parents=True,exist_ok=True)
ART=HERE.parents[1]
old=json.loads((R1/'inventory.json').read_text());new=json.loads((HERE/'inventory.json').read_text())
rows=[next(r for r in old if r['id']=='H4')]+[r for r in new if r['id'] in ('H8','H9','H10','H13')]
rows.append({'id':'S3','download':str(ART/'varangian/gear/_source/Shield.blend'),'root':str(ART/'varangian/gear/_source'),'models':[str(ART/'varangian/gear/_source/Shield.blend')]})
rows.append({'id':'H12','download':str(ART/'varangian/gear/_source/prepared/varangian_helmet.blend'),'root':str(ART/'varangian/gear/_source/prepared'),'models':[str(ART/'varangian/gear/_source/prepared/varangian_helmet.blend')]})
ids=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if ids:rows=[r for r in rows if r['id'] in ids]
report=json.loads((HERE/'render_manifest.json').read_text()) if (HERE/'render_manifest.json').exists() else []
for record in rows:
    base.clear();source=Path(record['download']);before=hashlib.sha256(source.read_bytes()).hexdigest()
    path,fixes,missing=base.load(record)
    meshes=[o for o in bpy.data.objects if o.type=='MESH'];assert meshes
    details={'id':record['id'],'source':str(path),'sha256':before,'texture_relinks':fixes,'unresolved_images':missing,'changes':[],'views':[]}
    if record['id']=='H4':
        # The GLB includes eight object transform tracks. Freeze the imported
        # assembled frame before display normalization; rendering otherwise
        # reapplies unnormalized source transforms to small fittings.
        frozen={o:o.matrix_world.copy() for o in bpy.data.objects}
        for o in frozen:o.animation_data_clear()
        for o,m in frozen.items():o.matrix_world=m
        bpy.context.view_layer.update()
        details['views'].append(base.render_group('H4_before',meshes))
        removed={'Plane','Circle','Lips_Jan 27'}
        assert removed.issubset({o.name for o in meshes})
        kept=[o for o in meshes if o.name not in removed]
        details['changes']=[{'operation':'hide independent face mask and its mouth/moustache meshes','objects':sorted(removed)}]
        details['views'].append(base.render_group('H4_open',kept,framing_meshes=meshes))
        # A private editable candidate, not a production unit or export.
        for o in list(bpy.data.objects):
            if o.name in removed or o.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(o,do_unlink=True)
        for o in kept:o.hide_render=False
        saved=HERE/'_source/H4_open.blend';saved.parent.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(saved))
        details['private_candidate']=str(saved)
    else:
        if record['id']=='H13':
            # The Assimp DAE's zero transparency becomes Alpha=0 in Blender.
            # Both supplied albedos are opaque JPEGs; mail openings are geometry.
            for mat in {s.material for o in meshes for s in o.material_slots}:
                bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                assert not bs.inputs['Alpha'].is_linked
                bs.inputs['Alpha'].default_value=1
            details['changes']=[{'operation':'repair DAE import opacity','materials':['Head_1001','CM_1001'],'alpha_from':0,'alpha_to':1}]
        if record['id']=='H8':
            obj=bpy.data.objects['Char']
            # FBX declares a named Helmet slot but assigns no faces to it.
            # The imported helmet shell is actual slot 4, verified by bounds
            # and the isolated shaded proof, rather than the unused slot name.
            slot=4;assert sum(f.material_index==slot for f in obj.data.polygons)==5230
            bm=bmesh.new();bm.from_mesh(obj.data);discard=[f for f in bm.faces if f.material_index!=slot]
            bmesh.ops.delete(bm,geom=discard,context='FACES');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
            bm.to_mesh(obj.data);bm.free();obj.data.update();assert len(obj.data.polygons)>0
            for mod in list(obj.modifiers):obj.modifiers.remove(mod)
            meshes=[obj];mat=obj.material_slots[slot].material;nt=mat.node_tree
            bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
            def tex(name):
                node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(Path(record['root'])/'textures'/name),check_existing=True);return node
            color=tex('Helmet_Diff.jpeg');nt.links.new(color.outputs['Color'],bs.inputs['Base Color'])
            normal=tex('Helmet_Norm.jpeg');normal.image.colorspace_settings.name='Non-Color';nm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(normal.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
            gloss=tex('Helmet_Gloss.jpeg');gloss.image.colorspace_settings.name='Non-Color';invert=nt.nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1;nt.links.new(gloss.outputs['Color'],invert.inputs[1]);nt.links.new(invert.outputs[0],bs.inputs['Roughness'])
            spec=tex('Helmet_Spec.jpeg');spec.image.colorspace_settings.name='Non-Color';nt.links.new(spec.outputs['Color'],bs.inputs['Specular IOR Level'])
            details['changes']=[{'operation':'isolate supplied helmet-material faces for review only','material_slot':slot,'faces':len(obj.data.polygons)}]
            details['provided_maps']=['Helmet_Diff.jpeg','Helmet_Norm.jpeg','Helmet_Gloss.jpeg','Helmet_Spec.jpeg']
        elif record['id']=='H9':meshes=[bpy.data.objects['Helm']]
        elif record['id']=='H10':meshes=[bpy.data.objects[n] for n in ('main_low','boridge_low','tridge_low','H_nape_low','top_low')]
        views=[('A',(0,1,.12)),('B',(1,1,.25))] if record['id']=='H9' else None
        if record['id']=='H13':views=[('A',(0,-1,.12)),('B',(1,-1,.25)),('C',(1,0,.12)),('D',(0,1,.12))]
        details['views'].append(base.render_group(record['id'],meshes,views=views))
    assert hashlib.sha256(source.read_bytes()).hexdigest()==before
    report=[r for r in report if r['id']!=record['id']]+[details]
    (HERE/'render_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Additional gear previews complete',flush=True)
