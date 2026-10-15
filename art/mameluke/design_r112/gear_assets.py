"""Freeze actual evaluated source gear with UVs/materials, no armature dependencies."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
receipt=json.loads((H/'capture_receipt.json').read_text());rows={}
for mode in ['stationary','riding']:
    z=receipt[mode+'_setup'];assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
    selected=receipt[mode+'_forward']['gear']+[z['string'],z['arrow']];objects=[];checks=[]
    for j,n in enumerate(selected):
        ob=bpy.data.objects[n];dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg)
        me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);me.transform(e.matrix_world)
        for k,slot in enumerate(ob.material_slots):
            if k<len(me.materials):me.materials[k]=slot.material
        cp=bpy.data.objects.new('R112_'+mode+'_Gear_'+str(j).zfill(2),me);bpy.context.scene.collection.objects.link(cp);cp.hide_render=False;objects.append(cp)
        # Arrow transforms remain local so original source world matrices apply.
        if j==len(selected)-1:me.transform(e.matrix_world.inverted())
        checks.append({'original':n,'derived':cp.name,'vertices':len(me.vertices),'UV_layers':list(me.uv_layers.keys()),'materials':[ma.name if ma else None for ma in me.materials]})
    path=O/(mode+'_Gear_Assets.blend');assert not path.exists();bpy.data.libraries.write(str(path),set(objects),compress=True)
    row={'scene':str(path),'sha256':sha(path),'objects':[o.name for o in objects],'checks':checks,'source':z};(H/(mode+'_gear_asset.json')).write_text(json.dumps(row,indent=2)+'\n');rows[mode]=row
    print('## source gear asset',mode,len(objects),flush=True)
