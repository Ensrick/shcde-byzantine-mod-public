from pathlib import Path
H=Path(__file__).resolve().parent
t=(H/'fit_c.py').read_text();old="H.parent/'scale_actions_r94/downward_scene_receipt.json'";assert t.count(old)==1;t=t.replace(old,"H.parent/'scale_lance_r93/scene_receipt.json'").replace('Cataphract_Downward_Shield_Forearm_R105C','Cataphract_Medium_Shield_Forearm_R105C').replace('fit_c_receipt','medium_receipt');p=H/'fit_medium.py';assert not p.exists();p.write_text(t)
t=(H/'check_fit_c.py').read_text().replace('fit_c_receipt','medium_receipt').replace('current_shield_downward_r104','current_shield_lance_r103').replace('fit_c_checks','medium_checks');p=H/'check_medium.py';assert not p.exists();p.write_text(t)
t=(H/'render_action_c.py').read_text().replace('fit_c_receipt','medium_receipt').replace('current_shield_downward_r104','current_shield_lance_r103').replace('action_c','medium_action');p=H/'render_medium.py';assert not p.exists();p.write_text(t)
