"""Only R39 overhead240..420 observations; validity is not process eligibility."""
from pathlib import Path
import common_eevee as c

STATUS='VALID REOPENED ACTUAL OVERHEAD PHASE; RESOURCE/WHOLE-ACTION ELIGIBILITY SEPARATE'


def source_domain(pre,matrices,verified,hashes):
    c.require(verified['source_sha256']==pre['source_sha256']==matrices['source_sha256'] and
              verified['plan_sha256']==pre['plan_sha256']==matrices['plan_sha256'] and
              verified['prekey_sha256']==hashes['prekey'] and verified['surface_sha256']==hashes['surfaces'] and
              verified['matrix_sha256']==hashes['matrices'],'Complete G45 source domain is not byte-bound')
    c.require(verified['samples']==pre['samples']==len(pre['rows'])==len(matrices['rows'])==181 and
              verified['surfaces']==len(pre['actual_surface_map'])==30 and not verified['critical_contacts'] and
              verified['quality_RED_count']==len(pre['violations']),'Incomplete/false original physical source domain')
    for index,(row,pose) in enumerate(zip(pre['rows'],matrices['rows'])):
        c.require(row['frame']==pose['frame']==240+index and row['source_phase']==pose['source_phase']==index*.5,
                  'Ordered original half-phase domain missing')
        c.require(row['source_body_error']<2e-6 and row['arm_world_error']<3e-6 and
                  row['grasp_position_mm']<.02 and row['grasp_axis_deg']<.02 and pose['raw_finger_basis_error']<1e-7,
                  'Original body/raw fist/grasp hard facts failed')
        c.require(row['neutral_wrist_guard']['status']=='PASS R26 source arm/rig/fist guard' and
                  set(row['wrist_to_actual_shaft_m'])==set(row['hand_to_actual_butt_m'])==set(row['actual_palm_shaft_rays'])=={'l','r'} and
                  min(row['wrist_to_actual_shaft_m'].values())>.090 and min(row['hand_to_actual_butt_m'].values())>.025 and
                  all(v['hits']>=40 and .002<v['median_radius_m']<.035 for v in row['actual_palm_shaft_rays'].values()),
                  'Original actual shaft/wrist/hand facts incomplete or failed')
    return True


def compare_expected(raw,expected):
    fingerprint=raw.get('actor_and_rig_fingerprint')
    c.require(raw.get('fingerprint_error') is None and isinstance(fingerprint,str) and len(fingerprint)==64 and
              all(letter in '0123456789abcdef' for letter in fingerprint),'Actual fingerprint callback failed; OBSERVED only')
    c.require(raw.get('guard_error') is None and raw['r26']['status']=='PASS R26 source arm/rig/fist guard' and raw['r28']['status']=='PASS sealed source clavicle hinges', 'Actual source fist/wrist/limit guard refused')
    for key,value in expected.items():c.require(raw[key]==value,'Reopened exact source phase differs '+key)


def valid_observation(path,binding,expected):
    value=c.read(path)
    c.require(value['status']==STATUS and value['binding']==binding and value['frame'] in range(240,421), 'Wrong phase validity/binding')
    observed=Path(value['observation'])
    c.require(observed.resolve().parent==path.resolve().parent.parent/'observed' and c.sha(observed)==value['observation_sha256'], 'Changed/outside observed phase')
    raw=c.read(observed)
    c.require(raw['binding']==binding and raw['frame']==value['frame'] and raw['source_phase']==(value['frame']-240)*.5,
              'Observed native phase identity differs')
    c.require(value['checks']['exact_geometry_pose'] is True and value['checks']['full38_geometry'] is True and
              value['checks']['r26']['status']=='PASS R26 source arm/rig/fist guard' and
              value['checks']['r28']['status']=='PASS sealed source clavicle hinges', 'Actual geometry/anatomy checks missing')
    c.require(set(raw['meshes'])==set(binding['physical38']) and len(raw['meshes'])==38 and
              len(raw['arm_pose'])==len(raw['arm_raw_basis'])==73 and len(raw['body_pose'])==83 and len(raw['finger_angles'])==40,
              'Incomplete physical/raw/evaluated pose observations')
    c.require(value['actor_and_rig_fingerprint']==raw['actor_and_rig_fingerprint'] and len(value['actor_and_rig_fingerprint'])==64,
              'Actual native actor fingerprint differs')
    c.require(value['resource_qualified'] is False and value['checks']['r26']==raw['r26'] and value['checks']['r28']==raw['r28'],
              'Individual phase must not claim process eligibility or different actual guards')
    compare_expected(raw,expected)
    return value


def complete_domain(folder,binding,expected):
    files=sorted((folder/'valid').glob('*.json'))
    c.require({p.name for p in files}=={f'{frame}.json' for frame in range(240,421)}, 'Exact181 valid phase files required')
    c.require([row['frame'] for row in expected]==list(range(240,421)), 'Wrong expected source domain')
    rows=[valid_observation(folder/'valid'/f'{frame}.json',binding,expected[frame-240]) for frame in range(240,421)]
    c.require([row['frame'] for row in rows]==list(range(240,421)), 'Full ordered saved phase domain missing')
    return rows
