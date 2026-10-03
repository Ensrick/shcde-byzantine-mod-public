"""Stable rest-space saddle gap; preserve original base geometry and UVs."""
import bpy,numpy as np

def make_section(original,name,limit,front):
 ob=original.copy();ob.data=original.data.copy();ob.name=name;bpy.context.scene.collection.objects.link(ob)
 ob.hide_render=False;ob.hide_viewport=False
 group=ob.vertex_groups.new(name='Saddle_Gap_R5_Keep_'+('Front' if front else 'Hind'))
 ids=[v.index for v in ob.data.vertices if (v.co.y<=limit if front else v.co.y>=limit)]
 assert len(ids)>50,(name,'empty armor region')
 group.add(ids,1,'REPLACE')
 mod=ob.modifiers.new('Saddle_Gap_Fixed_Rest_Selection','MASK');mod.vertex_group=group.name;mod.use_smooth=False
 ob.modifiers.move(len(ob.modifiers)-1,0)
 ob['saddle_gap_region']='front' if front else 'hind';ob['saddle_gap_boundary_local_Y']=limit
 ob['saddle_gap_original']=original.name
 faces=[p for p in original.data.polygons if all(i in set(ids) for i in p.vertices)]
 assert len(faces)>30,(name,'missing visible source faces',len(faces))
 return ob,{'name':name,'group':group.name,'selection_vertices':len(ids),'source_kept_faces':len(faces),
 'mask_before_armature':True,'local_Y_limit_m':limit,
 'meaning':'Anatomical equipment gap fixed in rest space; no action-dependent contact hiding'}

def used_world(ob,gk):
 co,tris=gk.world_mesh(ob);assert len(tris)>0,ob.name
 return co[np.unique(tris)],tris
