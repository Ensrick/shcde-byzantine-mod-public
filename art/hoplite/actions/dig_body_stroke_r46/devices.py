import bpy,json
p=bpy.context.preferences.addons['cycles'].preferences
for backend in ('OPTIX','CUDA'):
 try:
  p.compute_device_type=backend;p.get_devices()
  print('DEVICES',backend,json.dumps([{'name':x.name,'type':x.type} for x in p.devices]),flush=True)
 except Exception as e:print('DEVICE_UNAVAILABLE',backend,str(e),flush=True)
