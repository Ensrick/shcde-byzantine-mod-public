"""Extend the inherited appearance bank only for the heater's attachments."""
import json
import bpy
import appearance


def select(scene,*args,**kwargs):
    appearance.select(scene,*args,**kwargs)
    shield=json.loads(scene['r12_selection'])['shield']
    for name in json.loads(scene.get('r14_straps','[]')):
        bpy.data.objects[name].hide_render=shield!='heater'
