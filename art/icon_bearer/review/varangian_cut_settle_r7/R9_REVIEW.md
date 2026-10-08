# R9: uniform ninefold clock still has a late cloak

The actual equipped geometry gate reproduced the problem. At the nominal
recovered body frame535, the cape differs from its initial rest by46.21 mm RMS
and202.23 mm maximum and still moves at568.02 mm/s RMS on the intended fast
clock. At the diagnostic original hold frame610 it is26.10/94.58 mm and93.51
mm/s. Neither a later hold nor a changed threshold can establish timely recovery.
The saved source, native caches and rejected_r9_settle_audit.json are retained.
No export, runtime change, game launch or installation occurred.

## Reinspection and next hypothesis

The pristine R4 body has a fully returned stored key at121.75. The previously
used analytic donor end121.6667 falls just before that stored key: a small
remaining lower-arm basis difference exists there. This is a trim precision
issue, not an explanation for the large cape lag. Always verify the actual
saved equipped pose before naming a phase boundary. At121.75 the complete
native body basis matches entry within7.16e-7, and the independently animated
clasp/fastening world matrices within1.20e-7.

R10 keeps the entire accepted path and intended phase timing. It gives the
last6.75 original recovery frames48x native simulation time; earlier motion is
9x slower. All rig channels and three independent fastening actions use one
monotonic clock. Mapped bone, clasp, sword and standard matrices compare with
zero difference at181 original quarter-frame poses. A longer initial rest
also reduces initialization drift. Native Cotton, gravity, air12 and noiseless
steady wind are unchanged. No cape output blending, filtering or forced return.

This is a physical-time hypothesis until the new complete bake and the same
unchanged cape gate pass. The fast preview must invert the piecewise clock
into original phase time, preserving the1.225-second active motion without
including the later diagnostic hold. A uniform9x playback multiplier would
incorrectly extend recovery; it is forbidden for this piecewise bake.
