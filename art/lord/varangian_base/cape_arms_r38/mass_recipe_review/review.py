"""Independent read-only R38 mass derivation/dependency parity review.

Parses source text/AST and hashes frozen evidence. Never executes production
builders/runners, Blender, a solver, process control, native or runtime writes.
"""
import argparse
import ast
import datetime
import difflib
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent
CASE=OWN.parent
ROOT=Path("C:/CodexArtBackups/lord-varangian/cape_arms_r38")
EXPECTED_BASE="0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c"
EXPECTED_NEW="68f4d472a1602ef68a1c9767c94179f7ecd44ff57f750d5e66e4620e914e90fd"

def sha(path):
    with Path(path).open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

parser=argparse.ArgumentParser()
parser.add_argument("--stage",choices=["during","after"],required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args();assert not args.output.exists()
basepath=CASE/"build_pattern_native_v2.py";newpath=CASE/"build_pattern_mass_trial.py"
assert sha(basepath)==EXPECTED_BASE and sha(newpath)==EXPECTED_NEW
base=basepath.read_text();new=newpath.read_text()
replacements=[
    ("cs.quality=16; cs.mass=2.6825/n; cs.air_damping=1554/n",
     "assert 1 < freeze['mass_scale'] <= 32\n    cs.quality=16; cs.mass=freeze['mass_scale']*2.6825/n; cs.air_damping=1554/n"),
    ("'vertices':n,'pins':pins.tolist(),'warmup':warmup",
     "'vertices':n,'mass_scale':freeze['mass_scale'],'mass_units_note':'Solver parameter only; not a calibrated wool mass.','pins':pins.tolist(),'warmup':warmup")]
normalized=new
for original,changed in replacements:
    assert normalized.count(changed)==1 and base.count(original)==1
    normalized=normalized.replace(changed,original)
assert normalized==base,"Change outside authorized mass/guard/metadata replacement"
assert ast.dump(ast.parse(normalized),include_attributes=False)==ast.dump(ast.parse(base),include_attributes=False)
basefreeze=json.loads((CASE/"PATTERN_NATIVE_FREEZE_V2.json").read_text())
freeze=json.loads((CASE/"MASS4_V1_FREEZE.json").read_text())
dispatchfreeze=ROOT/"dispatch_mass4_v1/FREEZE.json"
assert sha(dispatchfreeze)==sha(CASE/"MASS4_V1_FREEZE.json")
for key in ("source","source_sha256","input","input_sha256","input_gate","input_gate_sha256",
            "warmup","final_step","colliders"):
    assert freeze[key]==basefreeze[key],("Frozen semantic input changed",key)
assert freeze["mass_scale"]==4.0
assert freeze["source_sha256"]=="33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04"
assert freeze["input_sha256"]=="cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a"
for key,hashkey in (("source","source_sha256"),("input","input_sha256"),("input_gate","input_gate_sha256")):
    assert sha(freeze[key])==freeze[hashkey]
dependency_reads=[]
for path,digest in freeze["dependencies"].items():
    actual=sha(path);assert actual==digest,("Current frozen dependency drift",path)
    dependency_reads.append({"path":path,"expected_sha256":digest,"actual_sha256":actual,"matches":True})
missing=[]
for path,digest in basefreeze["dependencies"].items():
    if path==str(basepath):continue
    if path not in freeze["dependencies"]:
        actual=sha(path);assert actual==digest,("Omitted baseline evidence has drifted",path)
        missing.append({"path":path,"baseline_frozen_sha256":digest,"actual_sha256":actual,
            "matches_now":True,"omitted_from_mass_dispatch_dependencies":True})
assert len(missing)==3 and all("arm_diagnosis" in row["path"] for row in missing)
setup=json.loads((ROOT/"pattern_mass4_v1/setup.json").read_text())
base_setup=json.loads((ROOT/"pattern_v5_native_v2/setup.json").read_text())
profile_changes={}
for key,value in base_setup["profile"].items():
    actual=setup["profile"][key]
    if key=="mass":assert actual==4*value;profile_changes[key]=[value,actual]
    else:assert actual==value,("Actual recorded control changed",key)
for key in ("source_sha256","input_sha256","vertices","pins","warmup","final_step","binding_clock",
            "wind","rest","colliders"):
    assert setup[key]==base_setup[key],("Actual recorded nonmass setup changed",key)
assert setup["freeze_sha256"]==sha(dispatchfreeze)
started=json.loads((ROOT/"dispatch_mass4_v1/STARTED.json").read_text())
assert started["pid"]==55736 and started["freeze_sha256"]==sha(dispatchfreeze)
assert "--factory-startup" in started["command"] and "-b" in started["command"]
assert str(newpath) in started["command"] and str(dispatchfreeze) in started["command"]
completed_path=ROOT/"dispatch_mass4_v1/COMPLETED.json"
completion=json.loads(completed_path.read_text()) if completed_path.exists() else None
if args.stage=="after":assert completion is not None,"After-stage requires real COMPLETED receipt"
derivation=json.loads((CASE/"MASS_TRIAL_DERIVATION.json").read_text())
assert derivation["base_sha256"]==EXPECTED_BASE and derivation["new_sha256"]==EXPECTED_NEW
assert derivation["synthetic_motion_or_closure"] is False
records=[CASE/"prepare_mass_trial.py",CASE/"run_mass_trial.py",CASE/"MASS_TRIAL_DERIVATION.json",
    CASE/"MASS4_V1_FREEZE.json",CASE/"PATTERN_NATIVE_FREEZE_V2.json",basepath,newpath,
    ROOT/"dispatch_mass4_v1/STARTED.json"]
record_hashes={str(p):sha(p) for p in records}
result={"status":"PASS_NATIVE_MASS_ONLY_SEMANTICS; BASELINE_EVIDENCE_DEPENDENCY_OMISSION_EXPLICIT",
    "stage":args.stage,"collection_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "reviewer":"Independent read-only cape_weight_diagnosis_r37 subagent",
    "review_recipe_sha256":sha(__file__),"record_hashes":record_hashes,
    "base_recipe_sha256":EXPECTED_BASE,"new_recipe_sha256":EXPECTED_NEW,
    "text_normalization_exact":True,"normalized_AST_exact":True,
    "authorized_native_changes":["cs.mass multiplied by freeze.mass_scale","new1<mass_scale<=32 guard",
        "setup mass_scale and uncalibrated-material note only"],
    "unified_native_diff":"\n".join(difflib.unified_diff(base.splitlines(),new.splitlines(),
        fromfile="FrozenV2",tofile="MassTrial",n=2)),
    "preserved_native_semantics":["Exact sourceArmV2 and V5 input/gate hashes","Original8targets/rest/UV/planar-pattern checks",
        "Originalsource/clocks/120staticwarmup and600bound","Wind2/noise0/flow0 and sameeffector weights",
        "Air1554/n and originalstructural/bending damping/stiffness","Actual34equippedcolliders/margins/self settings",
        "Fixed orientednative connectivity andstep/pin guards","Unfilteredraw/samecycle selection/no syntheticclosure",
        "Source/hash reread and exact fullactor/static protection onreopen","Sameactualreplay/UV/fixedtri/2mmSolidify/save checks"],
    "old_grid_assumptions":{"hardcoded4380_or3256_absent":all(s not in new for s in ("4380","3256")),
        "n_dynamic_from_actual_input":True,"constant1554_role":"Intentional nominaldrag reference in cs.air_damping=1554/n, not topology assertion"},
    "actual_recorded_profile_mass_change":profile_changes,
    "actual_setup_nonmass_fields_exact":True,"native_dependency_reads":dependency_reads,
    "baseline_omitted_evidence_guards":missing,
    "runner_parity_caveat":"BaselineV2 froze3arm fit audit/coverage/witness receipts; mass runner omitted them. This supplemental read verifies actual hashes now, not a retrospective claim those guards existed indispatch. Source/input hashes and physical semantics remain exact.",
    "future_runner_observation":"run_mass_trial captures currentlypresent dependency hashes without verifying reconstructedderivation againstbase. Thisindependentreview proves actual dispatched derivation; a future runner should gate that parity and copy baseline evidence dependency map.",
    "job_started":started,"job_completion":completion,
    "coverage_limit":"Source text/AST, frozen manifest and actual setup evidence only. No solver execution, numericclothmotion/contact/pixel/author acceptance or fullsaved audit is certified.",
    "native_or_source_writes":0,"Blender_or_solver_jobs_launched":0,"process_control_actions":0,
    "read_hashes_after":{str(p):sha(p) for p in records}}
assert result["read_hashes_after"]==record_hashes
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"output":str(args.output),"sha256":sha(args.output),"status":result["status"],
    "stage":args.stage,"mass_changes":profile_changes,"omitted_evidence_count":len(missing)},indent=2))
