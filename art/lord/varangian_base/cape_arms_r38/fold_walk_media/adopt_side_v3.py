"""Adopt real receipted V1 PNG bytes with explicit metadata correction provenance."""
from pathlib import Path
import shutil
import sys
import copy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_common_v3 as c
import pixel_guard


def main():
    freeze = c.read_json(c.OWN/'FREEZE_V3.json')
    c.check_dependencies(); c.check_package_runtime()
    inputs = c.candidate_inputs(c.CANDIDATE)
    old = c.BANK_ROOT/'media_fold_walk_v1/review__right_side'
    original = c.read_json(old/'intent.json')
    authority = freeze['adoption_authority']
    for path, digest in authority['files'].items():
        c.require(c.sha(path)==digest, 'Original V1 authority changed: '+path)
    c.require(original['frame_numbers']==[] and original['dimensions']==[640,720]
              and original['playback_fps'] is None and original['duration_seconds'] is None,
              'Adoption is limited to this observed V1 metadata error')
    c.require(original['view']=='right_side' and original['cycles_samples']==8
              and original['still_cycles_samples']==16 and original['native_saves']==0
              and not original['diagnostic_stills'] and original['requested_still_scene_frame']==240,
              'Original actual render profile differs')
    c.require(original['camera_direction']==list(c.VIEWS['right_side']) and original['ortho_scale']==2.05
              and original['target']==[0.0,-0.03999999910593033,1.0199999809265137], 'Original camera differs')
    for key in inputs:
        c.require(original[key]==inputs[key], 'Original native/source authority differs: '+key)
    prior = c.read_json(c.OWN/'FREEZE.json')
    c.require(original['recipes']==prior['production_recipes']
              and original['dependencies']==c.check_dependencies(), 'V1 source recipes/dependencies differ')
    for name, digest in prior['production_recipes'].items():
        c.require(c.sha(c.OWN/name)==digest, 'Frozen V1 module changed: '+name)
    replay = original['replay_check']
    c.require(replay['raw_phases_checked']==121 and replay['source_actor_integer_phases_checked']==121
              and replay['fixed_triangle_integer_phases_checked']==121
              and replay['fixed_triangle_half_phases_checked']==120
              and replay['fitted_UV_coordinates_checked'] and replay['solidify_restored_after_base_sheet_inspection']
              and replay['maximum_key_coordinate_error_m']==0.0, 'Original exact actor/replay/UV proof incomplete')
    c.require(original['protected_fixed_material_slots']==113 and original['pixel_guard_policy']==pixel_guard.POLICY,
              'Original protected appearance authority differs')
    oldcheckpoint = c.read_json(old/'checkpoint.json')
    c.require(oldcheckpoint['completed_frames']==60 and len(oldcheckpoint['frames'])==60
              and oldcheckpoint['intent_sha256']==c.sha(old/'intent.json'), 'Original bank did not capture all60 actual images')
    bank = c.bank_path(c.BANK_ROOT,'media_fold_walk_v3')
    c.require(not (bank/'review__right_side').exists(), 'Adoption remains immutable')
    folder = bank/'review__right_side'; folder.mkdir(parents=True)
    (folder/'right_side_walk').mkdir(); (folder/'image_receipts').mkdir()
    intent = copy.deepcopy(original)
    intent.update(frame_numbers=list(c.FRAMES), dimensions=list(c.SIZE), playback_fps=c.FPS,
                  duration_seconds=c.SECONDS, recipes=c.recipe_hashes(),
                  adoption={'method':'Exact unchanged original PNG bytes; corrected new wrapper metadata only',
                            'source_intent':str(old/'intent.json'),'source_intent_sha256':c.sha(old/'intent.json'),
                            'source_recipe_freeze_sha256':c.sha(c.OWN/'FREEZE.json'),
                            'corrected_recipe_freeze_sha256':c.sha(c.OWN/'FREEZE_V3.json'),
                            'original_replay_proof_reused':True, 'new_native_saves':0, 'new_native_solves':0,
                            're_rendered_pixels':0})
    c.write_new_json(folder/'intent.json',intent)
    files, images, receipts, still_metadata = {}, {}, {}, {}
    rows=[('still_red', old/'right_side.png',folder/'right_side.png',240,c.STILL_SIZE,16)]
    rows += [(f'frame_{i:03d}',old/'right_side_walk'/f'{i:03d}.png',folder/'right_side_walk'/f'{i:03d}.png',frame,c.SIZE,8) for i,frame in enumerate(c.FRAMES)]
    for identifier, source, destination, frame, size, samples in rows:
        prior_path = old/'image_receipts'/(identifier+'.json')
        prior_row = c.read_json(prior_path)
        expected={'path':str(source),'intent_sha256':c.sha(old/'intent.json'),'native_frame':frame,
                  'dimensions':list(size),'samples':samples,'cape_player':1}
        c.require(prior_row['contract']==expected and prior_row['native_saves']==0,
                  'Original per-image capture contract differs: '+identifier)
        c.require(oldcheckpoint['image_records'][identifier]==c.sha(prior_path)
                  and prior_row['sha256']==c.sha(source), 'Original pixel/receipt bytes changed')
        checked=c.validate_png(source, inputs['source'],'right_side',frame,size,samples)
        checked_pixels=pixel_guard.pillow_png(source,size)
        c.require(prior_row['pixel_guard']['passed'] and prior_row['pixel_guard']['policy']==pixel_guard.POLICY,
                  'Original Blender pixel guard missing')
        c.require(checked_pixels['passed'], 'Actual PNG pixel adoption failed')
        c.require(checked=={key:prior_row[key] for key in ('sha256','dimensions','metadata')}, 'Actual PNG/source stamp differs')
        shutil.copyfile(source,destination)
        c.require(c.sha(destination)==prior_row['sha256'], 'Adopted bytes changed during copy')
        contract={'path':str(destination),'intent_sha256':c.sha(folder/'intent.json'),'native_frame':frame,
                  'dimensions':list(size),'samples':samples,'cape_player':1}
        row=dict(checked,contract=contract,pending=None,native_saves=0,pixel_guard=checked_pixels,
                 adopted_from={'path':str(source),'sha256':c.sha(source),'receipt':str(prior_path),
                               'receipt_sha256':c.sha(prior_path),'contract':prior_row['contract'],
                               'original_blender_pixel_guard':prior_row['pixel_guard'],
                               'original_intent_sha256':c.sha(old/'intent.json'),
                               'corrected_wrapper_only':True,'new_render_claimed':False})
        receipt=folder/'image_receipts'/(identifier+'.json'); c.write_new_json(receipt,row)
        receipts[identifier]=c.sha(receipt)
        if identifier=='still_red':
            images[destination.name]=row['sha256']
            still_metadata[destination.name]={'native_frame':frame,'actual_raw_simulation_frame':360,
                                             'dimensions':list(size),'samples':samples,'cape_player':1}
        else:
            files[destination.name]=row['sha256']
    record=dict(intent,frames=files,images=images,still_metadata=still_metadata,
                frame_folder='right_side_walk',image_receipts=receipts,
                cape_preview_red={'authority':'Original image contract cape_player1 and frozen source tint helper'},
                cape_preview_blue=None, preview_cleanup={'scope':'Original production renderer finally cleanup; no new Blender override here'},
                simulation_frames=list(range(360,480,2)),
                status='COMPLETE ACTUAL V1 SOURCE CAPTURES ADOPTED INTO CORRECT V2 METADATA; VISUAL REVIEW PENDING',
                scope='60 actual480x576 source240..358 PNGs unchanged. Camera/raw/frame/sample/contract/pixels independently reverified. Original exact source/actor/replay/UV/protected slot proofs explicitly reused.',
                limits='Wrapper repair and transport only; no new render, contact/appearance/loop/author approval.')
    c.validate_manifest(record,'right_side')
    c.write_new_json(folder/'render.json',record)
    print('Adopted all60 exact actual side PNG bytes', c.sha(folder/'render.json'),flush=True)


if __name__=='__main__': main()
