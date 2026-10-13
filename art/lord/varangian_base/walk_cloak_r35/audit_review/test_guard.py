"""Bounded refusal tests built from the real frozen R34 state, no Blender."""
import copy
import json
from pathlib import Path
from guard import protect_state, protect_motion, protect_extra

REPO = Path(__file__).resolve().parents[5]
SOURCE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/source/state.json')
NAMES = {'object': 'Lord_R35_Native_Cape_Replay',
         'mesh': 'Lord_R35_Native_Cape_Replay_Mesh',
         'key': 'Lord_R35_Native_Cape_Replay_Key',
         'action': 'Lord_R35_Native_Cape_Replay_Action'}


def refused(fn, value, label):
    try:
        fn(value)
    except AssertionError:
        return label
    raise AssertionError(('Damaging change accepted', label))


def main():
    source = json.loads(SOURCE.read_text())
    candidate = copy.deepcopy(source)
    rows = [(('signature', 'meshes'), NAMES['object']),
            (('signature', 'bindings'), NAMES['object']),
            (('signature', 'actions'), NAMES['action']),
            (('modifiers',), NAMES['object']), (('slots',), NAMES['object']),
            (('attributes',), NAMES['mesh']),
            (('supplement', 'surface_layout'), NAMES['mesh']),
            (('supplement', 'shape_key_state'), NAMES['mesh'])]
    for path, name in rows:
        part = candidate
        for p in path:
            part = part[p]
        part[name] = {'proposed': 'new row'}
    prescribed = protect_state(source, candidate, NAMES)['added_rows']
    protect_state(source, candidate, NAMES, prescribed)
    rejected = []
    for field, name, member in [
        ('meshes', 'Male_Peasant_Legs', 'co'),
        ('meshes', 'Lord_R32_Elbow_Underlay_l', 'weights'),
        ('bindings', 'Lord_Mace', 'parent_bone'),
        ('meshes', 'Broad shoulder drape and clasp fronts', 'shape_keys'),
        ('materials', next(iter(source['signature']['materials'])), None),
    ]:
        trial = copy.deepcopy(candidate)
        if member:
            trial['signature'][field][name][member] = 'DAMAGING MUTATION'
        else:
            trial['signature'][field][name] = 'DAMAGING MUTATION'
        rejected.append(refused(lambda t: protect_state(source, t, NAMES, prescribed),
                                trial, '/'.join(filter(None, [field, name, member]))))
    for field in ['slots', 'modifiers']:
        trial = copy.deepcopy(candidate); trial[field][NAMES['object']] = 'DAMAGED NEW REPLAY'
        rejected.append(refused(lambda t: protect_state(source, t, NAMES, prescribed), trial, field))
    trial = copy.deepcopy(candidate); trial['signature']['meshes']['Undeclared second cape'] = {}
    rejected.append(refused(lambda t: protect_state(source, t, NAMES, prescribed), trial, 'second cape'))
    motion = json.loads((REPO/'art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json').read_text())
    protect_motion(motion, motion)
    trial = copy.deepcopy(motion); trial['phase_sha256'][41] = 'CHANGED AT 260.5'
    rejected.append(refused(lambda t: protect_motion(motion, t), trial, 'actor half-phase260.5'))
    trial = copy.deepcopy(motion); trial['assignment_phase_sha256'] = 'CHANGED MATERIALS'
    rejected.append(refused(lambda t: protect_motion(motion, t), trial, 'actor assignments'))
    old_extra = {'inventory': {k: ['old'] for k in ['objects','meshes','shape_keys','actions','sounds']},
                 'objects': {'old': {'type':'EMPTY'}}, 'animation': {'Object:old':None},
                 'actions': {'old':{}}, 'node_groups': {},
                 'scenes': {'old': {'objects':['old'], 'fps':60}},
                 'collections': {'SCENE_ROOT:old': {'objects':['old'], 'children':[]}}}
    good_extra = copy.deepcopy(old_extra)
    for kind,name in [('objects',NAMES['object']),('meshes',NAMES['mesh']),('shape_keys',NAMES['key']),('actions',NAMES['action'])]:
        good_extra['inventory'][kind].append(name)
    good_extra['objects'][NAMES['object']] = {'type':'MESH', 'data':NAMES['mesh'], 'shape_keys':NAMES['key']}
    good_extra['animation']['Object:'+NAMES['object']] = None
    good_extra['animation']['Mesh:'+NAMES['mesh']] = None
    good_extra['animation']['Key:'+NAMES['key']] = {'action':NAMES['action'], 'nla':[], 'drivers':[]}
    good_extra['actions'][NAMES['action']] = {}
    good_extra['scenes']['old']['objects'].append(NAMES['object'])
    good_extra['collections']['SCENE_ROOT:old']['objects'].append(NAMES['object'])
    protect_extra(old_extra, good_extra, NAMES)
    for label,edit in [
        ('new wrong protected mesh',lambda t:t['objects'][NAMES['object']].update(data='old')),
        ('new unbound Key action',lambda t:t['animation'].__setitem__('Key:'+NAMES['key'],None)),
        ('new object clock',lambda t:t['animation'].__setitem__('Object:'+NAMES['object'],{'action':'old'})),
        ('undeclared sound ID',lambda t:t['inventory']['sounds'].append('new')),
        ('old empty changed',lambda t:t['objects']['old'].update(type='MESH')),
        ('old action metadata changed',lambda t:t['actions'].__setitem__('old',{'mute':True})),
        ('old scene clock changed',lambda t:t['scenes']['old'].update(fps=30)),
    ]:
        trial = copy.deepcopy(good_extra); edit(trial)
        rejected.append(refused(lambda t:protect_extra(old_extra,t,NAMES),trial,label))
    print(json.dumps({'status': 'PASS', 'negative_probes': rejected,
                      'scope': 'Pure guard refusal; not native or animation-quality acceptance'}, indent=2))


if __name__ == '__main__':
    main()
