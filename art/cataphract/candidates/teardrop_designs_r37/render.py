"""Seven accepted teardrop libraries on the current approved rider/colors."""
import bpy,sys,json
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/teardrop_designs_r37';OUT.mkdir(parents=True,exist_ok=True);WORK=OUT/'_work';WORK.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/shields')]
import gear_kit as gk,render_sprites as rs,common as c,load as shields
frozen=json.loads((R/'art/cataphract/review/deeper_team_r36/receipt.json').read_text())
base={'scene':frozen['candidate'],'scene_sha256':frozen['candidate_sha256']};SOURCE=R/base['scene'];assert c.sha(SOURCE)==base['scene_sha256']
catalog=json.loads((R/'art/cataphract/review/shield_local_fillet_r31/manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());variants=[]
for v in catalog['variants']:
 key=v['key'].split('/')[1];library=R/v['library'];assert c.sha(library)==v['library_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
 # Replace only the already appended review shield, never the rigid carrier
 # or the rider's approved forearm/wrist pose.
 for name in ['Cataphract_Variant_Board','Cataphract_Variant_Paint','Cataphract_Shield_Anchor']:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
 protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
 states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE']}
 rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
 mats={m.name:c.material_hash(m) for m in bpy.data.materials}
 with bpy.data.libraries.load(str(library),link=False) as (src,dst):
  names=tuple(src.objects);assert set(names)==set(v['objects'].values());dst.objects=list(names)
 by_name=dict(zip(names,dst.objects));objects={role:by_name[name] for role,name in v['objects'].items()}
 for o in dst.objects:bpy.context.scene.collection.objects.link(o)
 carrier=bpy.data.objects['Cataphract_Shield'];root=objects['anchor'];root.parent=carrier;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
 shield_geometry={role:c.mesh_hash(o) for role,o in objects.items() if o.type=='MESH'}
 shields.tint_variant(objects,(.80,.109,.219))
 edited=[]
 for o in [objects['board'],objects['paint']]:
  for s in o.material_slots:
   m=s.material
   if not m or not m.get('team_colour') or m.name in edited:continue
   tint=m.node_tree.nodes['tint'];color=list(tint.inputs[7].default_value);tint.inputs[7].default_value=(*(.56*x for x in color[:3]),color[3]);m['team_depth_r36']=.56;edited.append(m.name)
 assert edited
 assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items())
 assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
 assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
 assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items())
 assert all(c.mesh_hash(objects[role])==h for role,h in shield_geometry.items())
 dest=WORK/(key+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest))
 rs.setup_render(cfg,14);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2;cam=gk.ensure_camera('Cataphract_R37_Review')
 mounted=OUT/(key+'_mounted.png');gk.aim_camera(cam,Vector((0,-.02,1.28)),(-.72,.7,-.24),3.35);gk.render_png(cam,mounted,(560,640))
 # Isolated real shield close-up to make the silhouette/design easy to read.
 # Hide actor only after saving; all mounted appearance remains in the file.
 visible=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o not in [objects['board'],objects['paint']]]
 for o in visible:o.hide_render=True
 detail=OUT/(key+'_shield.png');center=carrier.matrix_world@Vector((.4332,-.0063,.11275342));gk.aim_camera(cam,center,(-.94,.34,-.08),1.53);gk.render_png(cam,detail,(460,620))
 for o in visible:o.hide_render=False
 assert c.sha(library)==v['library_sha256'] and c.sha(SOURCE)==base['scene_sha256']
 variants.append({'key':v['key'],'library':v['library'],'library_sha256':v['library_sha256'],'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'objects':{role:o.name for role,o in objects.items()},'team_materials_deepened':edited,'shield_geometry_hashes':shield_geometry,'mounted':str(mounted.relative_to(R)),'mounted_sha256':c.sha(mounted),'shield':str(detail.relative_to(R)),'shield_sha256':c.sha(detail),'current_rider_horse_and_materials_exact':True})
 print('## design rendered',key,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':str(SOURCE.relative_to(R)),'source_sha256':base['scene_sha256'],'shape_source':'art/cataphract/review/shield_local_fillet_r31/manifest.json','variants':variants,'renderer':'Cycles / hoplite-b / current R36 rider and 0.56 team depth / fixed review cameras','scope':'Shield append and preview only; unchanged R35 carry and R36 rider/horse materials. Libraries untouched; no sprites or install.','author_review':'R36 deeper team colors accepted; seven current teardrop designs awaiting review','installed':False},indent=2))
