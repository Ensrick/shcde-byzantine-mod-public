import bpy,json
for name in ['Byzantine_Quilted_Cuirass','Shared_Humanoid_Rectangular_Buckle','Male_Peasant_Body']:
 o=bpy.data.objects[name]
 print(name,'materials',[(m.name if m else None) for m in o.data.materials], 'matrix',list(map(list,o.matrix_basis)), 'vertices',len(o.data.vertices),'faces',len(o.data.polygons))
 if 'Buckle' in name:print('RINGS',[ [tuple(v.co) for v in o.data.vertices[a:a+5]] for a in [0,20,40,60,80]])
 if 'Cuirass' in name:
  print('slots',[(i,mat.name,[(n.name,tuple(n.inputs['Base Color'].default_value),n.inputs['Roughness'].default_value) for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED']) for i,mat in enumerate(o.data.materials)])
