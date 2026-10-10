"""Discoverable approved dense body/prop source, without duplicating motion data."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];S=H.parent/'dig_smooth_dump_r47'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':Path(p).relative_to(ROOT).as_posix(),'sha256':sha(p)}
approval=H/'R47_AUTHOR_APPROVAL.json';a=json.loads(approval.read_bytes());assert a['state']=='AUTHOR_APPROVED_COMPLETE_R47_DIGGING_MOTION'
bank={'schema':'approved_dense_human_dig_descriptor/1','id':'dig_r47_approved','status':'AUTHOR_APPROVED_COMPLETE_3D_MOTION','approval':pin(approval),'source_scene':a['scene'],'native_bank':pin(S/'out/shared_human_body_bank.json'),'native_check':pin(S/'out/saved_motion_checks.json'),'effects_check':pin(S/'out/effects_checks.json'),'fps':120,'frames':385,'duration_s':3.2,'body_bones':65,'prop_names':['B3_Shovel']+[f'R47_Dirt_Grain_{i:02}' for i in range(14)],'importer':'art/shared_motions/apply_dense_human_dig.py','receiver_requirements':['Explicit actual deforming armature, matching65 native rests and hierarchy','Preserve receiver geometry/materials/weights; extra known forearm twist may follow its original parent without independent twist','Fit receivers own shield/back kit independently; hide weapons and ground','Reopened769-time body/prop comparison and multi-angle equipped review','Sprite phase remapping/reverse fill/game integration remain separate'],'motion_author_approved':True,'all_receivers_approved':False,'installed':False}
p=ROOT/'art/shared_motions/banks/dig_r47_approved.json';assert not p.exists();p.write_text(json.dumps(bank,indent=2)+'\n',encoding='utf-8');print('APPROVED_DIG_DESCRIPTOR',p)
