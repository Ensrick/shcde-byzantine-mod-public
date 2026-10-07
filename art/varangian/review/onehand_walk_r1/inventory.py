"""Read-only inventory of an approved one-handed rest scene: objects, rig controls, actions, cloth."""
import bpy,sys,json
path=sys.argv[sys.argv.index('--')+1];out=sys.argv[sys.argv.index('--')+2]
bpy.ops.wm.open_mainfile(filepath=path);sc=bpy.context.scene
objs=[]
for o in bpy.data.objects:
 ad=o.animation_data
 objs.append(dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,hide_render=o.hide_render,hide_viewport=o.hide_viewport,in_scene=o.name in sc.objects,action=ad.action.name if ad and ad.action else None,drivers=len(ad.drivers) if ad else 0,modifiers=[(m.type,m.name) for m in getattr(o,'modifiers',[])],constraints=[(c.type,c.name,getattr(getattr(c,'target',None),'name',None),getattr(c,'subtarget',None)) for c in o.constraints],shape_keys=[k.name for k in o.data.shape_keys.key_blocks] if o.type=='MESH' and o.data.shape_keys else [],collections=[c.name for c in o.users_collection]))
rigs={}
for o in bpy.data.objects:
 if o.type!='ARMATURE':continue
 bones=[]
 for p in o.pose.bones:
  bones.append(dict(name=p.name,parent=p.parent.name if p.parent else None,mode=p.rotation_mode,deform=o.data.bones[p.name].use_deform,constraints=[(c.type,c.name,getattr(getattr(c,'target',None),'name',None),getattr(c,'subtarget',None),getattr(c,'influence',None)) for c in p.constraints],lock_rot=list(p.lock_rotation)))
 rigs[o.name]=bones
acts=[dict(name=a.name,users=a.users,fake=a.use_fake_user,range=list(a.frame_range),fcurves=len(a.fcurves)) for a in bpy.data.actions]
json.dump(dict(scene=path,frame_range=[sc.frame_start,sc.frame_end],fps=sc.render.fps,engine=sc.render.engine,camera=sc.camera.name if sc.camera else None,objects=objs,rigs=rigs,actions=acts),open(out,'w'),indent=1)
print('INVENTORY_DONE',len(objs),flush=True)
