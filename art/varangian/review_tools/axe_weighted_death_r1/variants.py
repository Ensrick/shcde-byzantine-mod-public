"""Complete source blood effect group; growth and transform curves retained."""
import bpy
NAMES=['Overnight melee blood pool']+[f'Overnight melee drop {i}' for i in range(4)]
def configure():
 objects=[bpy.data.objects[n] for n in NAMES]
 assert all(o.type=='MESH' and len(o.data.vertices)>0 for o in objects)
 return objects
def apply(objects,variant):
 assert variant in ['disease','melee']
 for obj in objects:obj.hide_render=variant=='disease'
 bpy.context.view_layer.update();assert all(o.hide_render==(variant=='disease') for o in objects)
