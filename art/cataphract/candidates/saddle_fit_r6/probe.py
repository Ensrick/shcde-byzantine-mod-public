import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/saddle_fit_r6'
sys.path.insert(0,str(R/'art/cataphract/candidates/barding_r3'));import fitted_armor as fa
ob=bpy.data.objects['BR_Tack'];q=np.array([list(v.co) for v in ob.data.vertices]);pieces=[]
for ids in fa.components(ob.data):
 faces=[p for p in ob.data.polygons if set(p.vertices).issubset(ids)]
 pieces.append({'ids':ids,'bounds':[q[ids].min(0).tolist(),q[ids].max(0).tolist()],
  'materials':sorted({p.material_index for p in faces}),'faces':len(faces)})
mats=[]
for mat in bpy.data.materials:
 if mat.name.startswith(('BR_','Warrior_Trousers','team_colour')):
  mats.append({'name':mat.name,'diffuse':list(mat.diffuse_color),'properties':dict(mat.items()),
   'images':[n.image.filepath for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image] if mat.use_nodes else []})
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];arm=next(m.object for m in horse.modifiers if m.type=='ARMATURE')
report={'tack_materials':[m.name for m in ob.data.materials],'pieces':pieces,'materials':mats,
 'horse_rig':arm.name,'horse_bones':{b.name:{'head':list(b.head_local),'tail':list(b.tail_local)} for b in arm.data.bones if any(s in b.name.lower() for s in ('leg','torso','hoof','knee','thigh'))},
 'source_properties':dict(ob.items()),'armor_modifiers':[(m.name,m.type) for m in bpy.data.objects['Cataphract_R3_Full_Croup_Flanks_Tail_Split'].modifiers]}
(OUT/'probe.json').write_text(json.dumps(report,indent=2));print('## tack roles',report['tack_materials'],[(len(p['ids']),p['materials'],p['bounds']) for p in pieces],flush=True)
print('## rider trouser material candidates',[(m['name'],m['images']) for m in mats if m['name'].startswith('Warrior_Trousers')],flush=True)
print('## horse leg frame',report['horse_bones'],flush=True)
