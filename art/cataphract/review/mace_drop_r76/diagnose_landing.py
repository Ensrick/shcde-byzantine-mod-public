from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
code=(H/'render.py').read_text().split('for key,arrow,prefix,full_views in ')[0]
exec(compile(code,str(H/'render.py'),'exec'))
cam,cameras=open_preview('almond_kite/chevrons_white',True)
frame(153)
o=bpy.data.objects['Cataphract_Mace'];v,t=gk.world_mesh(o)
print('MACE_FLAGS',o.hide_render,o.hide_get(),[(c.name,c.hide_render,c.hide_viewport) for c in o.users_collection],flush=True)
print('MACE_BOUNDS',v.min(0).tolist(),v.max(0).tolist(),flush=True)
out=[]
center=((v.min(0)+v.max(0))/2).tolist()
for name,direction in [('top',(-.3,.3,-1)),('opposite',(0,-1,-.5)),('side',(-1,0,-.4))]:
 gk.aim_camera(cam,center,direction,1.2)
 dest=H/(name+'_landing_diagnostic.png');gk.render_png(cam,dest,(640,640));out.append({'path':str(dest.relative_to(R)).replace('\\','/'),'sha256':sha(dest)})
print('DIAGNOSTIC_DONE',flush=True)
(H/'landing_diagnostic.json').write_text(json.dumps({'scene_sha256':sha(DEST),'frame':153,'mace_bounds':[v.min(0).tolist(),v.max(0).tolist()],'mace_render_visible':not o.hide_render and not o.hide_get(),'images':out,'scope':'Close cameras only; original scene geometry/materials unchanged. Not a production camera.'},indent=2)+'\n')
