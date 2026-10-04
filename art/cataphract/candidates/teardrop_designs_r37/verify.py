"""Reload all saved variants and protect the current rider, horse and carry."""
import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/teardrop_designs_r37'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
rec=json.loads((OUT/'manifest.json').read_text());source=R/rec['source'];assert c.sha(source)==rec['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));ignored={'Cataphract_Variant_Board','Cataphract_Variant_Paint','Cataphract_Shield_Anchor'}
meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in ignored}
states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o.name not in ignored}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials};checks=[]
for v in rec['variants']:
 path=R/v['candidate'];assert c.sha(path)==v['candidate_sha256'];assert c.sha(R/v['library'])==v['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
 assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
 assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
 assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
 assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items() if n in bpy.data.materials)
 assert all(c.mesh_hash(bpy.data.objects[v['objects'][role]])==h for role,h in v['shield_geometry_hashes'].items())
 assert bpy.data.objects[v['objects']['anchor']].parent.name=='Cataphract_Shield'
 assert all(bpy.data.materials[n].get('team_depth_r36')==.56 for n in v['team_materials_deepened'])
 for role in ['board','paint']:assert not bpy.data.objects[v['objects'][role]].hide_render
 for role in ['mounted','shield']:assert c.sha(R/v[role])==v[role+'_sha256']
 checks.append({'key':v['key'],'saved_rider_horse_geometry_and_rigs_exact':True,'existing_equipment_and_materials_exact':True,'shield_geometry_exact_after_reload':True,'original_rigid_carrier_parent':True,'depth_gain':.56})
assert len(checks)==7
(OUT/'verified.json').write_text(json.dumps({'checks':checks,'source_unchanged':True,'author_review':'pending seven-design review','coverage':'Static saved assembly preservation; not complete-action or game acceptance'},indent=2));print('## saved variants verified',len(checks),flush=True)
