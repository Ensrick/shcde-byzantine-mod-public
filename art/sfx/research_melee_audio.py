"""Read-only audio feasibility audit; writes numeric metadata, never patches game files."""
import hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];RSP=REPO.parent/'ranger-sprite-prototype'
DLL=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')
EXPECTED='fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(DLL)==EXPECTED,'Installed native binary differs from the researched build'
managed=RSP/'vendor/runtime-research/Serpens66/_inspect/AssemblyCSharp/SFXManager.cs'
text=managed.read_text();table=text.split('stronghold_main_list =',1)[1].split('\n\t};',1)[0]
rows=[re.findall(r'"([^\"]*)"',line) for line in table.splitlines() if '{ "' in line]
ids=[120,155,156,157,246,247,248,249]
assert len(rows)==329
banks={str(i):[x for x in rows[i] if x!='Null'] for i in ids}
assert sum(len(x) for x in banks.values())==64
hit=RSP/'runtime-research/native-decomp-196d30.txt';death=RSP/'runtime-research/native-decomp-199110.txt'
assert all(f'0x{i:x}' in hit.read_text() for i in ids)
assert all(f'0x{i:x}' in death.read_text() for i in ids),'Fatal paths also use hurt banks'
source=REPO.parent/'shcde-script-extender/src/SHCDESE.BepInEx'
report={
 'scope':'Read-only research requested by author on 2026-10-01; no sound filter, prototype DLL, config or installation changed.',
 'binary':{'path':str(DLL),'sha256':EXPECTED,'matches_existing_native_research':True},
 'sources':[{'path':str(p),'sha256':sha(p)} for p in [managed,hit,death,source/'ManagedHooks/MyAudioManager_Hooks.cs',source/'EventAPI/Units/UnitTakeDamageByMeleeEventArgs.cs',REPO/'runtime/preview/src/SpearImpactAudioRuntime.cs']],
 'nonfatal_target_hit_rva':'0x196D30','damage_and_death_rva':'0x199110',
 'hurt_banks':banks,'hurt_clips':64,'female_hurt_bank':{'id':219,'variants':[x for x in rows[219] if x!='Null']},'existing_armor_impact_bank':{'id':96,'variants':[x for x in rows[96] if x!='Null']},
 'findings':[
  'Shared target-hit routine; no Pikeman-specific random probability found in it. Attack cadence/contact beats can differ by attacker.',
  'Target-hit routine skips zero ID, health below 11 percent, and a flagged state; branches for siege targets and female vocal bank 219. No explicit 25-percent trial. The armorhit bank 96 exists in the managed table but is not selected by this routine.',
  'SFXManager throttleSFX covers cow/inn/dancing bear/maypole sounds, not these hurt banks. MyAudioManager has a shared 20-channel pool, not a dedicated per-victim hurt cooldown.',
  'Some fatal melee paths use the same hurt sound banks. Blanket clip-name filtering is not sufficient to preserve every fatal reaction.',
  'OnUnitTakeMeleeDamage has Pre/Post, attacker/defender IDs and damage; native Post observation can measure actual HP loss. The Pre Damage value can request table lookup rather than be final damage.',
  'Managed playSound/playSFX exposes ID or clip plus volume/pan but no unit identities. Matchup routing needs captured native context before the Unity audio queue loses IDs.',
  'Existing spear effects observe contact counters in the Pre melee event, add an extra cue and do not suppress hurt/death sounds. This observer is not general proof of one audible event per actual HP-losing strike.'
 ],
 'proposal_not_implemented':{'pain_probability':0.25,'target':'eligible nonfatal melee contact beats','feedback':'short material/weapon impact on each audible strike; occasional hurt vocal layer','fatal':'keep fatal reaction distinct and unfiltered','mix':'per-unit vocal cooldown, crowded-fight budget, variants without immediate repeats','routing':'attacker weapon + defender shield/haft/armor; exact mod appearance when applicable; stock fallback','integration':'one contact-sound owner avoids doubling the current spear thud','gameplay':'no HP/damage/block/miss/cadence changes; cosmetic only'},
 'unverified':['live callback/queue ordering and association of native hit cue to damage outcome','coverage of every unit/weapon and other damage sources','actual apparent rate per duel and crowd','subjective volume/timing/material authenticity','hook compatibility with installed extender and other mods'],
 'starter_sfx_proposal':{'duration_seconds':[0.2,0.5],'variants_per_family':[6,10],'families':['steel blade against wooden polearm haft','weapon against wooden shield','weapon against metal armor','muffled strike through cloth or leather'],'example_prompt':'One isolated steel sword strike against a hardwood spear shaft, a sharp wooden knock with a brief metallic scrape, dry close recording, no voices, no music, no repeated blows.','notes':'One complete transient per clip, quick onset, short natural decay. WAV masters; downmix and loudness-match for runtime. Contact sounds are cosmetic and do not imply damage was blocked.'},
 'public_primary_sources':['https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/sound-api.html','https://rawra-stronghold-crusader.gitlab.io/shcde-script-extender/docs/guides/lua-reference.html#onunittakemeleedamage','https://elevenlabs.io/docs/overview/capabilities/sound-effects']
}
out=HERE/'melee_audio_research.json';out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'native_hash_matches':True,'hurt_bank_ids':ids,'hurt_clip_count':64,'female_bank_variants':len(report['female_hurt_bank']['variants']),'available_armor_impact_variants':len(report['existing_armor_impact_bank']['variants']),'fatal_paths_share_hurt_banks':True,'report':str(out)}))
