"""Bounded offline import/clock/refusal checks; never imports a real Blender API."""
import argparse
import ast
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import types
from unittest.mock import patch

OWN = Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
import adapter as a


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--receipt',type=Path,required=True)
    args = p.parse_args()
    c = a.c; results = []; old = a.UNIT/'inspection/caped_media_r40'
    frozen = {str(path):c.sha(path) for path in old.glob('*.py')}
    def record(name): results.append(name)
    for name in a.CODE:
        text = (OWN/name).read_text(encoding='utf-8'); compile(text,str(OWN/name),'exec'); ast.parse(text)
        c.require('C:/Users/' not in text and 'C:\\Users\\' not in text, 'Personal source path literal')
    record('six production sources compile/AST/portable path check')
    def forbidden(*args,**kwargs): raise RuntimeError('Forbidden native/media process during offline check')
    modules = {}
    with patch.object(subprocess,'Popen',forbidden), patch.object(subprocess,'run',forbidden):
        for name in ('run_capture','prepare_bank','package_capture','package_overview'):
            modules[name] = a.load('_r41_offline_'+name,OWN/(name+'.py'))
        record('four offline entrypoints import without child process')
        fake_bpy = types.ModuleType('bpy'); fake_math = types.ModuleType('mathutils'); fake_math.Vector = object
        fake_extra = types.ModuleType('bpy_extras'); fake_extra.__path__ = []
        fake_object = types.ModuleType('bpy_extras.object_utils'); fake_object.world_to_camera_view = forbidden
        with patch.dict(sys.modules,{'bpy':fake_bpy,'mathutils':fake_math,'bpy_extras':fake_extra,'bpy_extras.object_utils':fake_object}):
            renderer = a.load('_r41_offline_renderer',OWN/'render_eevee.py')
        c.require(renderer.m.initialize_render_guards is renderer.initialize and renderer.m.guard_render_state is renderer.guard,
                  'Original renderer adapter wiring failed')
        record('renderer symbolic startup and original hook wiring; no native Blender claim')
        for name,module in modules.items():
            function = module.p.main if name == 'package_capture' else module.main
            with patch.object(sys,'argv',[name,'--help']),contextlib.redirect_stdout(io.StringIO()):
                try: function()
                except SystemExit as error: c.require(error.code == 0, 'Help failed:'+name)
                else: raise RuntimeError('Expected parser help exit:'+name)
        record('four CLI help routes exit0 without capture/package')
    for end,frames,unique in ((282,171,142),(285,173,144),(300,180,151)):
        action = dict(frame_start=0,frame_end=end,fps=60,loop=False)
        rows = a.frame_plan(action)
        c.require(len(rows) == frames and len(set(row['scene_frame'] for row in rows)) == unique,
                  'Retimed manifest frame derivation failed')
        base = dict(c.read(a.BASE/'SPEC.json'),frames=rows,source_action_range=[0,end],duration_seconds=len(rows)/30)
        c.validate_spec(base)
        c.require(len([r for r in rows if r.get('is_final_hold')]) == 30 and rows[-1]['scene_frame'] == end,
                  'Complete endpoint hold missing')
    record('actual282/retimed285/retimed300 clock positive cases; unchanged30Hz and30endpoint frames')
    for action in (dict(frame_start=0,frame_end=282,fps=30,loop=False),
                   dict(frame_start=0,frame_end=282,fps=60,loop=True),
                   dict(frame_start=0,frame_end=1801,fps=60,loop=False)):
        try: a.frame_plan(action)
        except RuntimeError: pass
        else: raise RuntimeError('Invalid/unbounded manifest accepted')
    record('wrong source rate/loop/unbounded clock refused')
    text = a.completion_text(); compile(text,str(a.OLD/'run_rest.py'),'exec')
    c.require('==len(phases)' in text and 'inspection' not in text.lower(), 'Wrong completion adapter')
    record('exact original completion anchors and transformed source compile')
    action = dict(frame_start=0,frame_end=282,fps=60,loop=False,action_id='greeting_r41',actor_sha256='actor')
    build = dict(candidate_sha256='candidate',source_sha256='actor',action=action,raw_sha256='raw',selected=[120,402],native_samples=403)
    audit = dict(candidate_sha256='candidate',source_sha256='actor',action=action,
                 status='PASS: actual saved scoped geometry; pixels/author pending',
                 raw_replay_half_and_integer_samples=565,actual_saved_integer_contact_frames=283,
                 actual_self_frames=283,total_body_crossings=0,total_nonadjacent_self_crossings=0)
    spec = dict(source_action=action,cape_build_authority='build',cape_audit_authority='audit',
                scene=dict(sha256='candidate'),cape_object='Lord_R39_Native_Cape_greeting_r41',
                cape_raw_path='raw',cape_authorities={'raw':'raw'})
    with patch.object(c,'read',lambda path:build if path == 'build' else audit):
        a.source_authorities(spec)
        for field,value in (('raw_replay_half_and_integer_samples',571),('total_body_crossings',1),
                            ('total_nonadjacent_self_crossings',1),('candidate_sha256','wrong')):
            original = audit[field]; audit[field] = value
            try: a.source_authorities(spec)
            except RuntimeError: pass
            else: raise RuntimeError('Bad current-source audit accepted:'+field)
            finally: audit[field] = original
    record('source/audit fixture accepts283/565 and refuses inherited571/wrong actor/body+self crossing')
    actor_action = dict(action,actor_scene='actor_scene')
    preserved = {key:True for key in ('original_meshes_uv_weights','original_materials','original_action_data',
        'rig_rest_constraints_bindings','original_fists','neutral_wrists_and_native_limits','approved_paired_carry_endpoints')}
    active = {name:dict(name=name+'_action',slot=name+'_slot') for name in ('body','arms','rig3','rig4')}
    actor = dict(schema='lord_r41_greeting_actor/1',status='COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING',
        source=dict(path='model',sha256=a.MODEL_SOURCE_SHA),candidate=dict(path='actor_scene',sha256='actor'),
        action=actor_action,clock=dict(frame_start=0,frame_end=282,fps=60,fps_base=1),preservation=preserved,
        checks=dict(actual_keyed_half_samples=565,range=[0,282],step=.5,saved_reopen=True,
            source_fidelity_failures=0,dense_temporal_failures=0,keyed_temporal_failures=0,critical_violations=0),
        active_actions=active,authorities={'critical':'criticalsha'})
    phases = dict(source_sha256='actor',frames=list(range(283)),hashes=['hash']*283,
                  visible=['object'+str(i) for i in range(41)],rigs=list(active))
    actor_spec = dict(greeting_actor_authority='proof',actor_authorities={'proof':'proofsha','critical':'criticalsha'},
        actor_phases_authority='phases',source_action=actor_action,
        expected_actions={n:x['name'] for n,x in active.items()},expected_action_slots={n:x['slot'] for n,x in active.items()})
    with patch.object(c,'read',lambda path:actor if path == 'proof' else phases),patch.object(c,'sha',
        lambda path:{'proof':'proofsha','critical':'criticalsha','model':a.MODEL_SOURCE_SHA,'actor_scene':'actor'}[path]):
        a.actor_result(actor_spec)
        for section,key,value in ((actor['candidate'],'sha256','other'),(actor['source'],'sha256','other'),
            (actor['checks'],'actual_keyed_half_samples',571),(actor['checks'],'saved_reopen',False),
            (actor['checks'],'critical_violations',1),(actor['preservation'],'original_fists',False),
            (actor['preservation'],'approved_paired_carry_endpoints',False),
            (actor_spec['expected_action_slots'],'arms','wrong')):
            original = section[key]; section[key] = value
            try: a.actor_result(actor_spec)
            except RuntimeError: pass
            else: raise RuntimeError('Wrong current actor lineage/preservation accepted:'+key)
            finally: section[key] = original
    record('actual actor schema fixture: candidate/model/565/reopen/violations/fists/paired endpoints/native slots refusals')
    for path,digest in frozen.items(): c.require(c.sha(path) == digest, 'Frozen R40 source changed')
    record('all frozen R40 media sources remain byte-identical')
    args.receipt.parent.mkdir(parents=True,exist_ok=True)
    c.write_new(args.receipt,dict(status='PASS OFFLINE ONLY; actual actor+cloth authority/freeze/native/pixels pending',
        checks=results,source_sha256={str(OWN/name):c.sha(OWN/name) for name in (*a.CODE,'test_offline.py')},
        immutable_R40_sha256=frozen,native_launches=0,media_encodes=0,source_saves=0))
    print(json.dumps(dict(receipt=str(args.receipt),sha256=c.sha(args.receipt),checks=len(results)),indent=2))


if __name__ == '__main__': main()
