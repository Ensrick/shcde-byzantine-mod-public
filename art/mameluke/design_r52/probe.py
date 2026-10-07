"""Read-only R51j trim attachment inventory, no new simulation."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;OLD=H.parent/'design_r51'
OUT=Path('D:/CodexArt/shcde-mameluke-design/design_r52');OUT.mkdir(parents=True,exist_ok=True)
src=OLD/'render.py';code=src.read_text().split('# ---- R51h: identify and rig')[0]
marker="if 'outdir' in ARGS: OUT = W / ARGS['outdir']"
assert code.count(marker)==1
code=code.replace(marker,marker+f"\nOUT=Path({str(OUT)!r}); OUT.mkdir(parents=True,exist_ok=True); RECEIPT=Path({str(H/'setup_receipt.json')!r})")
sys.argv=['render.py','--','cache=r51j','skip_checks=1','modes=none']
g={'__file__':str(src),'__name__':'__main__'};exec(compile(code,str(src),'exec'),g)
g['state'](True);g['m']['pose'](0.,'riding',upper_t=g['UPPER_T']);g['set_barding'](0)
nm='Cataphract_R12_Leather_Tail_Parting_Edges';ob=g['by'][nm]
mods=[(x,x.show_viewport) for x in ob.modifiers if x.type=='SOLIDIFY']
for x,_ in mods:x.show_viewport=False
bpy.context.view_layer.update();e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
ref=np.array([list(e.matrix_world@v.co) for v in me.vertices]);tri=np.array([list(p.vertices) for p in me.loop_triangles]);e.to_mesh_clear()
for x,v in mods:x.show_viewport=v
cap=g['capture'];r7=g['garments'][g['ARMOR'][1]];r7.data.calc_loop_triangles();r7t=np.array([list(p.vertices) for p in r7.data.loop_triangles])
arrays={'trim_ref':ref,'trim_tris':tri,'r7_tris':r7t,'loop_R7':g['loop'][g['ARMOR'][1]],'r7_original':cap['cloth_'+g['ARMOR'][1]],'body':cap['collider_Horse']}
np.savez_compressed(OUT/'attachment_inputs.npz',**arrays)
import rigid_partition as rp
summary={'native_trim_material':[s.material.name for s in ob.material_slots],'arrays':{k:list(v.shape) for k,v in arrays.items()},'nearest_reference':{}}
for name,p in [('original',arrays['r7_original'][0]),('r51j',arrays['loop_R7'][0])]:
    ti,bw,q,d=rp.closest_on_triangles(ref,p,r7t);N=rp.vertex_normals(p,r7t);nn=(bw[:,:,None]*N[r7t[ti]]).sum(1);nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    off=((ref-q)*nn).sum(1)
    summary['nearest_reference'][name]={'distance_mm_quantiles':(np.quantile(d,[0,.5,.9,1])*1000).tolist(),'normal_offset_mm_range':(off[[off.argmin(),off.argmax()]]*1000).tolist(),'negative_offsets':int((off<0).sum())}
(H/'attachment_probe.json').write_text(json.dumps(summary,indent=2)+'\n')
print('## R52 attachment probe',json.dumps(summary),flush=True)
