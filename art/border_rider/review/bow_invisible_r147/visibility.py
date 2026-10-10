"""Author rule: carried lance/support invisible in every bow-state scene."""
BOW_ACTIONS=frozenset(('bow_riding','relaxed','selected')+
                     tuple(f'{family}_aim_{i}' for family in ('standing','moving') for i in range(8)))
VISIBILITY_PATHS=frozenset(('hide_render','visible_camera','hide_viewport'))

def gear(scene):
    return [o for o in scene.objects if o.type in ('MESH','CURVE') and
            ('spear' in o.name.lower() or 'lance' in o.name.lower() or o.name.startswith('R146_'))]

def apply(scene,action):
    if action not in BOW_ACTIONS:return []
    targets=gear(scene)
    if not targets:raise RuntimeError('No lance/support geometry identified in bow state: '+action)
    records=[]
    for o in targets:
        before={'name':o.name,'hide_render':bool(o.hide_render),'visible_camera':bool(o.visible_camera)}
        data=o.animation_data
        if data:
            # Retain original animation data blocks; alter visibility channels only
            # on a private object-action copy. Shape-key clocks are untouched.
            for track in data.nla_tracks:
                for strip in track.strips:
                    if strip.action and any(f.data_path in VISIBILITY_PATHS for f in strip.action.fcurves):
                        raise RuntimeError('Unreviewed NLA visibility controller: '+o.name)
            for f in list(data.drivers):
                if f.data_path in VISIBILITY_PATHS:o.driver_remove(f.data_path)
            if data.action and any(f.data_path in VISIBILITY_PATHS for f in data.action.fcurves):
                data.action.use_fake_user=True
                data.action=data.action.copy();data.action.name='R147_Hidden_Gear_'+o.name
                for f in list(data.action.fcurves):
                    if f.data_path in VISIBILITY_PATHS:data.action.fcurves.remove(f)
        o.hide_render=True;o.visible_camera=False;o.hide_viewport=True
        o['R147_bow_hidden']=True
        records.append(before)
    return records

def verify(scene,action):
    if action not in BOW_ACTIONS:return []
    targets=gear(scene)
    if not targets:raise RuntimeError('Empty bow visibility check: '+action)
    for o in targets:
        if not o.hide_render or o.visible_camera or not o.hide_viewport:
            raise RuntimeError('Lance/support reappeared: '+action+' / '+o.name)
    return [o.name for o in targets]
