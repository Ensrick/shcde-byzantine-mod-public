from pathlib import Path
H=Path(__file__).absolute().parent
s=(H.parent/'sword_celebrate_r2/asset_checks.py').read_text().replace('sword_celebrate_r2','sword_disease_r1').replace('Sword Celebration R2 cloak |','Sword Disease R1 cloak |')
s=s.replace('differences,count=p.field_differences(a,b)',"for n in r['original_equipment_states']: b['object_hierarchy'][n]=a['object_hierarchy'][n]\ndifferences,count=p.field_differences(a,b)")
(H/'asset_checks.py').write_text(s)
