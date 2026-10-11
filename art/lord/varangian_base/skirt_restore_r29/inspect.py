"""Inspect the restored equipped rig and original moving skirt attachment."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
sys.path.insert(0,str(Path(__file__).parent));from evidence import write_evidence
s=bpy.context.scene;sk=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];source=Path(bpy.data.filepath)
report=dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),objects=[],armatures=[],samples=[])
for o in bpy.data.objects:
 if o.type=='ARMATURE':
  ad=o.animation_data;report['armatures'].append(dict(name=o.name,bones=len(o.data.bones),parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,world=[list(r) for r in o.matrix_world],action=ad.action.name if ad and ad.action else None))
 if o.type=='MESH' and not o.hide_render:
  names={g.index:g.name for g in o.vertex_groups};unknown=[];mods=[]
  for m in o.modifiers:
   if m.type=='ARMATURE':
    mods.append(dict(name=m.name,rig=m.object.name if m.object else None,preserve_volume=m.use_deform_preserve_volume,vertex_groups=m.use_vertex_groups,envelopes=m.use_bone_envelopes))
    unknown.extend(n for n in names.values() if m.object and n not in m.object.data.bones and any(any(g.group==i and g.weight>.001 for g in v.groups) for i,x in names.items() if x==n for v in o.data.vertices))
  report['objects'].append(dict(name=o.name,vertices=len(o.data.vertices),parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,modifiers=mods,weighted_groups_without_bone=sorted(set(unknown))))
targets=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso']
for f in range(240,361,10):
 s.frame_set(f);bpy.context.view_layer.update();V,T=gk.world_mesh(sk);a=BVHTree.FromPolygons(V,T,all_triangles=True);row=dict(frame=f,contact_regions={},world_bounds={})
 for n in targets:
  points,tris=gk.world_mesh(bpy.data.objects[n]);b=BVHTree.FromPolygons(points,tris,all_triangles=True);pairs=a.overlap(b);ids=sorted({i for k,j in pairs for i in T[k]});raw=[sk.data.vertices[i].co for i in ids]
  row['contact_regions'][n]=dict(triangle_pairs=len(pairs),vertex_ids=ids,raw_z_bounds=[min(p.z for p in raw),max(p.z for p in raw)] if raw else None)
  q=np.asarray(points);row['world_bounds'][n]=[q.min(axis=0).tolist(),q.max(axis=0).tolist()]
 report['samples'].append(row)
write_evidence(out/'inspection.json',report)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for f in [240,270,300,330]:
 s.frame_set(f);bpy.context.view_layer.update()
 for name,d in [('front',(0,-4,.1)),('side',(4,0,.1))]:
  cam=gk.ensure_camera('R29 diagnostic '+name);target=Vector((0,-.04,1.02));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.05;gk.render_png(cam,out/f'{name}_{f}.png',(640,720))
  print('## R29 original skirt phase',name,f,flush=True)
print('## R29 equipped binding inspection saved',flush=True)
