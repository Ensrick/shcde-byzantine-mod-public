# Complete combat audio trace, 0.1.6

State: INSTALLED from 6049c0fd; audio 0.1.6. Receipt/DLL hashes verified;
rollback: `backups/20261004-220351-950/`. Live capture pending the next game start.
The author reports the repeated bang for any attacker/defender.
Earlier seven-clip custom dispatch evidence does not resolve that report.

Each game start creates `BepInEx/diagnostics/combat-audio/combat-<UTC>-<id>.jsonl`.
The full path appears in `BepInEx/LogOutput.log` as `FULL combat audio trace`.
The recorder forwards the original managed audio calls exactly once with their
parameters unchanged. It observes every `AudioSource.PlayOneShot(AudioClip,float)`
call, including unknown names, speech and ambient one-shots. Continuous audio
using `AudioSource.Play()` is outside this trace. No game launch/input is required
to analyze an existing recording.

The trace records:

- Every melee Pre/Post event: IDs, live global identities, native types, exact
  Byzantine identity/loadout, weapon/shield classification, AI state, target,
  swing clock, HP before/after, original skip, and eligibility/rejection reason.
- Each qualifying shield chance outcome, duplicate swing, selected clip, queue
  overflow, muted/unready state, stale/dead target, camera/render cull and full pool.
- Managed native sound bank/explicit variant, all SFX requests, volume/pan,
  force/unstoppable flags, free channels and current SFX/master settings.
- Every final Unity one-shot: linked request, actual clip/object ID, short-clip
  float32 PCM fingerprint where readable, source ID/volume/pitch/mute, one-shot
  volume, frame, monotonic timestamp, DSP time, clip duration, repeat run, time
  since that clip last played and nominal overlaps from duration.
- Custom shield origin contains the exact melee Pre event, attacker/defender
  global IDs and swing clock. Expected versus final custom clip is checked.
- Five-second summaries and totals for every actual clip, plus malformed/failed
  diagnostic events and explicit writer losses.

Native bank -> SFX request -> final clip association is exact on the managed
thread. Native queued sound playback has already lost unit IDs; this recorder
does **not** infer a native attacker/defender solely from temporal proximity.
Overlap counts are nominal temporal overlaps, not proof that the native channel
remained playing or that audio reached the speakers. Clip hashes are float32
readback hashes, distinct from the packs' PCM16 hashes; catalog rows also give
sample rate and channels. Clips over two seconds or unreadable clips report
`not-read-back`. A name alone does not establish waveform identity.

The disk writer is a background thread with a nonblocking 32,768-record queue
and a 500,000-event session limit. It flushes at least once per second when
active and drains on normal application quit, with a two-second shutdown wait.
Overflow/write failure is reported in the main log. A forced process exit may
leave a partial tail or omit `trace_end`; analysis must retain that limitation.
Diagnostic initialization errors appear in the main log and `hooks_armed`
identifies a complete installation. Sound routing is unchanged by this update.

Analyze a trace without playing audio:

```powershell
python runtime/combat-audio/analyze_combat_trace.py <trace.jsonl> --out <report.json>
```

The report lists all clips by count, bank IDs, waveform fingerprints, repeat
runs, overlaps, matchups/rejections, shield decisions, missing/multiple final
calls, direct finals without an SFX request, custom clip substitutions and losses.
It does not turn an unattributed native sound into a confirmed unit association.

Offline validation covers valid JSON under non-English locale, Unicode and
escaping, 8,000 concurrent producer events with unique IDs and shutdown flush,
event-limit loss reporting, repeat/overlap expiry, installed managed bank method
signatures, and analysis of unknown native clips, custom origins, multiple/missing
final calls, substitutions and dropped records. In-game capture remains pending.
