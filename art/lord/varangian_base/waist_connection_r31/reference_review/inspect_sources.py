"""Read-only original donor and R30 attachment topology; never saves a scene."""
import bpy, hashlib, json, sys
from pathlib import Path
from collections import Counter
import numpy as np
from mathutils import Vector

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend')
DONOR = REPO/'art/lord/model_edits/r14/_source/model/textured.blend'
HASHES = {SOURCE: '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08', DONOR: '62f7d506d6c72c6635c4e156389cb41c7dc315c81706e99febba42d58709fc7b'}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=False)

def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()

def capture(o):
    m = o.data
    q = np.asarray([v.co[:] for v in m.vertices])
    p = np.asarray([(o.matrix_world @ v.co)[:] for v in m.vertices])
    weights = [{o.vertex_groups[g.group].name:float(g.weight) for g in v.groups} for v in m.vertices]
    adj = {i:set() for i in range(len(q))}
    for e in m.edges:
        a,b=e.vertices; adj[a].add(b); adj[b].add(a)
    seen=set(); components=[]
    for i in range(len(q)):
        if i in seen: continue
        stack=[i]; ids=[]
        while stack:
            j=stack.pop()
            if j in seen: continue
            seen.add(j); ids.append(j); stack.extend(adj[j]-seen)
        ids=sorted(ids); c=q[ids]; cw=p[ids]
        faces=[f for f in m.polygons if f.vertices[0] in ids]
        mats=Counter(m.materials[f.material_index].name if m.materials[f.material_index] else '<none>' for f in faces)
        components.append(dict(ids=ids, vertices=len(ids), faces=len(faces), bounds_raw=[c.min(0).tolist(),c.max(0).tolist()], bounds_world=[cw.min(0).tolist(),cw.max(0).tolist()], materials=dict(mats)))
    incidence=Counter(tuple(sorted((f.vertices[i], f.vertices[(i+1)%len(f.vertices)]))) for f in m.polygons for i in range(len(f.vertices)))
    boundary=[list(e) for e,n in incidence.items() if n==1]
    raw_rows=[]
    # Report exact mesh topology rows; no arbitrary anatomical height is inferred.
    zq=np.round(q[:,2],6)
    for z,n in Counter(zq).most_common():
        if n < 8: continue
        ids=np.where(zq==z)[0]
        raw_rows.append(dict(z=float(z), count=n, ids=ids.tolist(), weights={g:float(np.mean([weights[i].get(g,0) for i in ids])) for g in sorted({g for i in ids for g in weights[i]})}))
    m.calc_loop_triangles()
    return dict(name=o.name, vertices=len(q),faces=len(m.polygons),edges=len(m.edges),matrix_world=[list(r) for r in o.matrix_world],bounds_raw=[q.min(0).tolist(),q.max(0).tolist()],bounds_world=[p.min(0).tolist(),p.max(0).tolist()],components=components,boundary_edges=boundary,raw_rows=sorted(raw_rows,key=lambda r:r['z']), weights=weights, raw=q.tolist(),faces_indices=[list(f.vertices) for f in m.polygons],face_materials=[f.material_index for f in m.polygons],uv_layers=[dict(name=l.name,data=[d.uv[:] for d in l.data]) for l in m.uv_layers],modifiers=[dict(name=m.name,type=m.type,armature=m.object.name if m.type=='ARMATURE' and m.object else None,preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in o.modifiers],parent=o.parent.name if o.parent else None,custom_properties={k:str(o[k]) for k in o.keys()})

report=dict(status='READ-ONLY SOURCE/ATTACHMENT REFERENCE; NO MODEL SAVED',sources={},comparisons={})
for path,expected in HASHES.items():
    actual=hashlib.sha256(path.read_bytes()).hexdigest(); assert actual==expected,(str(path),actual)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.scene.frame_set(240 if path==SOURCE else bpy.context.scene.frame_current)
    bpy.context.view_layer.update()
    if path==SOURCE:
        names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
        rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
        boneguide={n:dict(head=rig.data.bones[n].head_local[:],tail=rig.data.bones[n].tail_local[:],parent=rig.data.bones[n].parent.name if rig.data.bones[n].parent else None) for n in ['pelvis','spine_01','spine_02','thigh_l','thigh_r']}
    else:
        names=['Side_skirt1_low','Body_piece_low','Waist_cushion1_low','strap_high','buckle_low']; boneguide={}
    entry=dict(path=str(path),sha256=actual,frame=bpy.context.scene.frame_current,armatures=[o.name for o in bpy.data.objects if o.type=='ARMATURE'],actions=[a.name for a in bpy.data.actions],bones=boneguide,objects={n:capture(bpy.data.objects[n]) for n in names})
    report['sources']['r30' if path==SOURCE else 'original_donor']=entry

a=report['sources']['r30']['objects']['Lord_R12_Articulated_Lamellar_Skirt']
b=report['sources']['original_donor']['objects']['Side_skirt1_low']
report['comparisons']['skirt_index_correspondence']=dict(vertex_counts_equal=a['vertices']==b['vertices'],face_index_arrays_equal=a['faces_indices']==b['faces_indices'],edge_component_id_arrays_equal=[c['ids'] for c in a['components']]==[c['ids'] for c in b['components']],face_material_indices_equal=a['face_materials']==b['face_materials'],limits='Exact topology correspondence can establish original vertex IDs; current geometry and plate UV crop differ intentionally. Static donor has no authored rig/animation to transplant.')
# Measured original plate/backing material groups and exact component bounds,
# including the top header and long trim edges crossing the weight fade.
groups=[]
for ci,c in enumerate(a['components']):
    ids=c['ids']; p=np.asarray(a['raw'])[ids]
    active={g for i in ids for g in a['weights'][i]}
    groups.append(dict(component=ci, vertices=len(ids), id_min=min(ids),id_max=max(ids), bounds_raw=c['bounds_raw'], materials=c['materials'], owners=sorted(active), owner_ranges={g:[min(a['weights'][i].get(g,0) for i in ids),max(a['weights'][i].get(g,0) for i in ids)] for g in sorted(active)}, top_ids=[i for i in ids if a['raw'][i][2]>=float(p[:,2].max())-1e-5]))
report['r30_skirt_component_attachment']=groups
(OUT/'reference.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## source topology',report['comparisons'],flush=True)
for src in report['sources'].values():
    print('## source',src['path'],'armatures',len(src['armatures']),'actions',len(src['actions']),flush=True)
    for n,o in src['objects'].items():
        print('## mesh',n,o['vertices'],len(o['components']),o['bounds_raw'],[(c['vertices'],c['bounds_raw'],c['materials']) for c in o['components'] if c['vertices']>100],flush=True)
print('## reference saved',str(OUT/'reference.json'),flush=True)
