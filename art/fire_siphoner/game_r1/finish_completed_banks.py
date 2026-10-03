"""Finish completed production blocks while the separate Blender export runs.

Each group owns its output folder. Uses the unmodified sprite finisher, with
actual geometry shadows and model-derived team masks. Does not pack partial art.
"""
import argparse, hashlib, importlib, json, sys, time
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'runtime/preview/tools'),str(ROOT/'art/hoplite/sprites')]
import finish_sprites
unit=importlib.import_module('unit_fire_siphoner_gpu_game')
aim_revision=importlib.import_module('unit_fire_siphoner_gpu_game_r2')

def run(raw,out,minutes,blocks=None):
    pending=set(blocks or unit.BLOCKS)
    assert pending and pending <= set(unit.BLOCKS)
    requested=len(pending)
    started=time.monotonic()
    hashes={str(unit.BLEND.relative_to(ROOT)).replace('\\','/'):
            hashlib.sha256(unit.BLEND.read_bytes()).hexdigest()}
    while pending:
        for block in unit.BLOCKS:
            if block not in pending: continue
            path=raw/block/'frames.json'
            if not path.exists(): continue
            try: m=json.loads(path.read_text())
            except json.JSONDecodeError: continue  # the other process is writing it
            assert len(m['frames'])==len(unit.frames(block)), block
            assert m['render']['samples']==64 and m['render']['device']=='GPU', block
            expected_module=aim_revision if block in ('private_aim_low','private_aim_high') else unit
            module_sha=hashlib.sha256(Path(expected_module.__file__).read_bytes()).hexdigest()
            for rec in m['frames']:
                assert rec['source']['unit_module']==Path(expected_module.__file__).name, block
                assert rec['source']['unit_module_sha256']==module_sha, block
                assert hashes[rec['source']['source']]==rec['source']['sha256'], block
            print('FINISH START',block,len(m['frames']),flush=True)
            clipped=finish_sprites.finish_group(SimpleNamespace(raw=raw,out=out,body_finish=False),block)
            assert not clipped, (block,clipped)
            finished=json.loads((out/block/'frames.json').read_text())
            assert all(f['team_on_shadow_only']==0 for f in finished['frames']), block
            pending.remove(block)
            print('FINISH COMPLETE',block,'remaining',len(pending),flush=True)
        if time.monotonic()-started>minutes*60:
            raise TimeoutError('Still waiting for production banks: '+','.join(sorted(pending)))
        if pending: time.sleep(2)
    print(f'ALL {requested} REQUESTED PRODUCTION BANKS FINISHED; partial output was not installed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--minutes',type=int,default=120)
    p.add_argument('--blocks',nargs='+')
    a=p.parse_args();run(a.raw,a.out,a.minutes,a.blocks)
