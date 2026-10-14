"""Narrow single-view adapter around the frozen, tested EEVEE capture helpers."""
import ast
import hashlib
import importlib.util
from pathlib import Path
import sys

OWN=Path(__file__).resolve().parent
UNIT=OWN.parents[2]
OLD=UNIT/'signature_memory/rest_eevee_motion_v1'
ROOT=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/reviews/head_motion_review/media')
sys.path.insert(0,str(OLD))
import common_eevee as c

def load(name,path,text=None):
    module=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path))
    sys.modules[name]=module
    if text is None:module.__spec__.loader.exec_module(module)
    else:exec(compile(text,str(path),'exec'),module.__dict__)
    return module

RAW_VERIFY=c.verify_bank
c.ROOT=ROOT

def verify_bank(name):
    bank,spec,freeze=RAW_VERIFY(name)
    view=spec['capture_view']
    c.require(view in c.DEFAULT_VIEWS and spec['views']==c.DEFAULT_VIEWS,'Exact original three-view framing required')
    projected=dict(spec,views={view:spec['views'][view]})
    return bank,projected,freeze

c.verify_bank=verify_bank

def completed(bank,spec,freeze_sha,grant):
    # Reuse every original completion guard; change only declared source/action/domain.
    text=(OLD/'run_rest.py').read_text()
    text=text.replace("result['expected_output_frames_per_view']==90", "result['expected_output_frames_per_view']==len(spec['frames'])")
    text=text.replace('==90','==144').replace("'source_phases':90","'source_phases':144")
    text=text.replace('len(times)==270','len(times)==144').replace("'images':270,'views':3","'images':144,'views':1")
    text=text.replace("'complete_source_seconds':3.","'complete_source_seconds':4.75")
    text=text.replace("len(intent['source_context']['actions'])==189","'Lord_R39_Inspection_Slow_Scan_R1' in intent['source_context']['actions']")
    text=text.replace('Lord_R39_Current_Arms_Approved_Rest_Body_60Hz','Lord_R39_Inspection_Slow_Scan_R1')
    module=load('_scan_original_completion',OLD/'run_rest.py',text)
    return module.completed(bank,spec,freeze_sha,grant)

def actor_result(spec):
    path=Path(spec['actor_result_authority'])
    result=c.read(path)
    c.require(c.sha(path)==spec['actor_authorities'][str(path)],'Frozen saved actor result changed')
    c.require(result['candidate_sha256']==spec['scene']['sha256'] and result['action']=='Lord_R39_Inspection_Slow_Scan_R1'
              and result['motion_samples']==571 and result['frames']==[0,285] and result['fps']==60,'Wrong actual completed scan')
    return result
