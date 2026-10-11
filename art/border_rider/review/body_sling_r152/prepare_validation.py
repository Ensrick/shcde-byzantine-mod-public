from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'validate.py').read_text()
changes={"import probe,inspect_fitting as read,geometry_reader as geo,body_frame,propagate as preserve,body_sling":"import probe,inspect_fitting as read,geometry_reader as geo,body_frame,propagate as preserve,body_sling_fitted as body_sling", "out=O/'saved_audit.json'":"out=O/('saved_audit_'+ACTION+'_final.json')", "O/'fitting_manifest.json'":"O/'fitting_manifest_final.json'", "for row in bank['sources']:":"for row in bank['sources']:\n  if row['id']!=ACTION:continue", "reshape(-1,4,3)":"reshape(-1,6,3)", "centers[8:-8]":"centers[32:613]", " and wrap_gap<.03":"", "## R152 AUDIT":"## R152 FINAL AUDIT", "## R152 RESULT":"## R152 FINAL RESULT", "r152-native-quarter-audit/1":"r152-native-quarter-audit/2"}
for old,new in changes.items():
 assert old in code,old
 code=code.replace(old,new)
(O/'validate_final.py').write_text(code)
for name,action in [('forward','standing_aim_0'),('rear','standing_aim_4')]:
 (O/('validate_'+name+'_final.py')).write_text("from pathlib import Path\nACTION="+repr(action)+"\nexec(compile((Path(__file__).resolve().parent/'validate_final.py').read_text(),str(Path(__file__).resolve().parent/'validate_final.py'),'exec'))\n")
