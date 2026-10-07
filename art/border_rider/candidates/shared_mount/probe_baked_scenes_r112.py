"""R112 probe only: inventory of a baked Border Rider action scene for the cape capture.

Open one baked scene (R53 cheer, R51/R47 low thrust, R56 deaths). Writes
review/cape_baked_r112/inventory_<stem>.json: rig, frame range/fps, actions,
render-visible meshes (vertex counts, parent, animated or deformed), the object
names the cape scripts need, and the rig's spine_03 world matrix at the first
and last frames. No edits are saved.
"""
import sys,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
base=recipe.base
OUT=HERE.parents[1]/'review/cape_baked_r112'

def chest(rig):
    return [list(r) for r in rig.matrix_world@rig.pose.bones['spine_03'].matrix]

def main():
    OUT.mkdir(parents=True,exist_ok=True);scene=bpy.context.scene
    rig=bpy.data.objects[base.br.RIG];action=rig.animation_data.action if rig.animation_data else None
    start,end=scene.frame_start,scene.frame_end
    scene.frame_set(start);first=chest(rig);scene.frame_set(end);last=chest(rig);scene.frame_set(start)
    meshes=[]
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        meshes.append(dict(name=o.name,render=not o.hide_render,viewport=not o.hide_get() if o.name in bpy.context.view_layer.objects else False,
            vertices=len(o.data.vertices),parent=o.parent.name if o.parent else None,parent_bone=o.parent_bone,
            animated=bool(o.animation_data and o.animation_data.action),
            modifiers=[m.type for m in o.modifiers],shape_keys=bool(o.data.shape_keys)))
    need={n:n in bpy.data.objects for n in ('Warrior_Part_Upper','Warrior_Part_Upper_R44_Live',base.warrior.ARMS,'BR_Spear','BR_Quiver','Kenchoo_Body_CC0_Gaits_PROOF')}
    need['shield_parts']=[o.name for o in bpy.data.objects if 'VikingShiel' in o.name]
    result=dict(blend=bpy.data.filepath,sha256=base.sha(Path(bpy.data.filepath)),rig=rig.name,
        action=action.name if action else None,frame_start=start,frame_end=end,fps=scene.render.fps,
        fps_base=scene.render.fps_base,chest_first=first,chest_last=last,needed=need,
        actions=[a.name for a in bpy.data.actions],meshes=meshes)
    stem=Path(bpy.data.filepath).stem
    (OUT/f'inventory_{stem}.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R112 inventory',stem,rig.name,start,end,scene.render.fps,need,flush=True)

if __name__=='__main__':main()
