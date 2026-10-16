from pathlib import Path
import sys,json,hashlib
import bpy
H=Path(__file__).resolve().parent;recipe=H/'native_replay.py';rows=json.loads((H/'CURRENT_REVIEW.json').read_text())['native_setups'];checks=[]
for row in rows:
    for weapon in ['saber','lance']:
        sys.argv=['blender','--',row['scene'],'55',weapon];scope={'__file__':str(recipe),'__name__':'__main__'};exec(compile(recipe.read_text(),str(recipe),'exec'),scope)
        x=scope['x'];assert x['new_lance'].hide_render==(weapon=='saber');assert all(o.hide_render==(weapon=='saber') for o in x['support']);assert x['old_lance'].hide_render
        checks.append({'style':row['style'],'mode':row['mode'],'weapon':weapon,'native':row['scene'],'sha256':row['sha256'],'checks':scope['check'],'conditional_lance_and_support_visibility':True})
(H/'native_replay_validation.json').write_text(json.dumps({'recipe_sha256':hashlib.sha256(recipe.read_bytes()).hexdigest(),'checked_cases':8,'actual_saved_native_replay':checks,'scope':'Source phase55 and both loadouts on each selected native setup; full46-phase checks are separate native receipts. No saves or game.'},indent=2)+'\n');print('## selected native replay validated8 cases',flush=True)
