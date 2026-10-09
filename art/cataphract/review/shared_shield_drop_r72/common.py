"""One approved R71 shield carrier action; appearance swaps only."""
from pathlib import Path
import hashlib,json,sys

H=Path(__file__).resolve().parent
R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shared_shield_drop_r72')
OLD=R/'art/cataphract/review/shield_collision_r71'
SOURCE=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shield_collision_r71/Cataphract_Teardrop_Shield_Death_R71_Preview.blend')
EXPECTED='27b8c57d02423cb7eacf0c7ff4c99252464ed11696b7dc7addfd8dee620c9cf3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(OLD),str(R/'art/tools')]

def set_frame(f):
    import bpy
    bpy.context.scene.frame_set(int(f),subframe=f-int(f))
    bpy.context.view_layer.update()

def select_variant(variants,key):
    for item in variants:
        for name in item['parts']:
            import bpy
            o=bpy.data.objects[name]
            o.hide_render=item['key']!=key
            o.hide_set(item['key']!=key)
