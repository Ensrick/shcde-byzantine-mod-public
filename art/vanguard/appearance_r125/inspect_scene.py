import bpy,json,hashlib
from pathlib import Path
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/CodexArtReviews/vanguard-r125');O.mkdir(parents=True,exist_ok=True)
plan=json.loads(Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-game-r123/plan.json').read_text())
g=next(x for x in plan['groups'] if x['name']=='rest_javelin')
p=Path(g['scene']);assert hashlib.sha256(p.read_bytes()).hexdigest()==g['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
report={'source':g,'objects':[], 'materials':[]}
shield=bpy.data.objects['Vanguard_Kite_Shield']
report['shield_material_regions']=[]
for idx,m in enumerate(shield.data.materials):
    ps=[p for p in shield.data.polygons if p.material_index==idx]
    verts=[shield.data.vertices[i].co for p in ps for i in p.vertices]
    report['shield_material_regions'].append({'index':idx,'material':m.name,'faces':len(ps),'bounds':[[min(v[a] for v in verts),max(v[a] for v in verts)] for a in range(3)] if verts else [],'normal':list(sum((p.normal*p.area for p in ps),__import__('mathutils').Vector()))})
for ob in bpy.context.scene.objects:
    if ob.type not in ['MESH','ARMATURE']:continue
    report['objects'].append({'name':ob.name,'type':ob.type,'hidden':ob.hide_render,'parent':ob.parent.name if ob.parent else None,'bone':ob.parent_bone,'dimensions':list(ob.dimensions),'location':list(ob.location),'rotation':list(ob.rotation_euler),'materials':[m.name if m else None for m in ob.data.materials] if ob.type=='MESH' else []})
for m in bpy.data.materials:
    ns=[]
    if m.node_tree:
        for n in m.node_tree.nodes:
            rec={'name':n.name,'type':n.type}
            if n.type=='TEX_IMAGE':rec['image']=n.image.name if n.image else None
            if n.type=='BSDF_PRINCIPLED':rec['base']=list(n.inputs['Base Color'].default_value);rec['metallic']=n.inputs['Metallic'].default_value;rec['roughness']=n.inputs['Roughness'].default_value
            if n.type in ['RGB','MIX_RGB']:rec['colors']=[list(i.default_value) for i in n.inputs if i.type=='RGBA']
            ns.append(rec)
    report['materials'].append({'name':m.name,'team':bool(m.get('team_colour')),'props':{k:str(v) for k,v in m.items()},'nodes':ns,'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links] if m.node_tree else []})
(O/'scene_inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print('INSPECTED',p)
