import bpy,json
o=bpy.data.objects['IB_Helmet10_plume'];basis=o.shape_key_add(name='Basis');keyid=o.data.shape_keys;keyid.use_relative=False
for i in range(1,4):
 keyid.eval_time=i*10.;key=o.shape_key_add(name=str(i));print('ABS KEY',i,key.frame,keyid.eval_time,'readonly',key.bl_rna.properties['frame'].is_readonly,flush=True)
 try:key.frame=i*10.;print('SET FRAME WORKED',flush=True)
 except Exception as e:print('READONLY FRAME',str(e),flush=True)
