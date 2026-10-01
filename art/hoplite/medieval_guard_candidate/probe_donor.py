"""Read the supplied guard's real mesh, skinning, components and materials."""
import bpy, json
from pathlib import Path
ROOT=Path.cwd()
HERE=ROOT/'art/hoplite/medieval_guard_candidate'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(HERE/'source/unpacked/Character_Enemy.FBX'))
report={'objects':[]}
for obj in bpy.data.objects:
    row={'name':obj.name,'type':obj.type,'world_matrix':list(map(list,obj.matrix_world)),
         'parent':obj.parent.name if obj.parent else None}
    if obj.type=='ARMATURE':
        row['bones']=[{'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local),
                       'parent':b.parent.name if b.parent else None} for b in obj.data.bones]
    elif obj.type=='MESH':
        row.update(vertices=len(obj.data.vertices),faces=len(obj.data.polygons),
                   materials=[m.name if m else None for m in obj.data.materials],
                   groups=[g.name for g in obj.vertex_groups],
                   modifiers=[(m.name,m.type) for m in obj.modifiers])
        adj={v.index:set() for v in obj.data.vertices}
        for e in obj.data.edges:
            a,b=e.vertices;adj[a].add(b);adj[b].add(a)
        remaining=set(adj);components=[];vc={}
        while remaining:
            stack=[remaining.pop()];seen=set(stack)
            while stack:
                for v in adj[stack.pop()]:
                    if v not in seen:seen.add(v);remaining.discard(v);stack.append(v)
            number=len(components)
            for i in seen:vc[i]=number
            pts=[obj.matrix_world@obj.data.vertices[i].co for i in seen]
            faces=[p for p in obj.data.polygons if p.vertices[0] in seen]
            components.append({'id':number,'vertices':len(seen),'faces':len(faces),
                               'vertex_ids':sorted(seen),'face_ids':[p.index for p in faces],
                               'bbox':[[min(p[a] for p in pts) for a in range(3)],[max(p[a] for p in pts) for a in range(3)]],
                               'materials':sorted({p.material_index for p in faces})})
        row['components']=components
    report['objects'].append(row)
    print('## object',obj.name,obj.type,row.get('vertices'),row.get('faces'),row.get('materials'),flush=True)
for mat in bpy.data.materials:
    print('## material',mat.name,[(n.type, n.image.filepath if n.type=='TEX_IMAGE' and n.image else '') for n in mat.node_tree.nodes] if mat.use_nodes else [],flush=True)
(HERE/'donor_probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'source/guard_imported.blend'),compress=True)
