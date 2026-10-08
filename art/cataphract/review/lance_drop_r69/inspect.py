from pathlib import Path
import bpy,json,numpy as np,hashlib
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'))
o=bpy.data.objects['Cataphract_Lance'];s=bpy.context.scene
p=np.array([v.co[:] for v in o.data.vertices]);rows=[]
for f in [1,12,13,14,15,20,30,40,60,100,153]:
 s.frame_set(f);bpy.context.view_layer.update()
 rows.append({'f':f,'matrix':np.array(o.matrix_world).tolist(),'scale':o.matrix_world.to_scale()[:],'butt':(o.matrix_world@__import__('mathutils').Vector((0,0,0)))[:],'tip':(o.matrix_world@__import__('mathutils').Vector((0,0,3.3)))[:]})
r={'bounds':[p.min(0).tolist(),p.max(0).tolist()],'mean':p.mean(0).tolist(),'parent':str(o.parent),'parent_type':o.parent_type,'modifiers':[(m.name,m.type) for m in o.modifiers],'constraints':[(m.name,m.type) for m in o.constraints],'action':str(o.animation_data.action) if o.animation_data else None,'curves':[(c.data_path,c.array_index,len(c.keyframe_points)) for c in o.animation_data.action.fcurves] if o.animation_data and o.animation_data.action else [],'rows':rows,'gravity':s.gravity[:]}
(H/'inspection.json').write_text(json.dumps(r,indent=2));print('## lance inspection',json.dumps(r),flush=True)
