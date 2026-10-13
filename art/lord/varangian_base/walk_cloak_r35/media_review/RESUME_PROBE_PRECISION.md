# R35 inherited-frame probe precision

The first resume preserved the original stopped renders and tested an inherited
frame before accepting partial images. Exact decoded pixel equality rejected
quarter, rear-quarter and rear, without rendering or overwriting missing frames.
Right-side was pixel-exact and continued its original resume job.

Pillow independently compared actual original/probe RGBA8 arrays: quarter9,
rear-quarter8 and rear1changed channels of1,105,920; maximum difference1level
of255. Right-side0. Mean byte errors8.138020833e-6,7.233796296e-6,
9.042245370e-7 and0 respectively. Actual data is retained externally in
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/RESUME_PROBE_DIAGNOSIS.json`,
with every original frame/probe/log/native source retained. No game installation.

Fixed-seed rendering does not establish bit-exact output. Cycles/OIDN floating
quantization is a plausible explanation for these sparse1LSB differences, not a
proven cause. The frozen actor, native cloth/raw inputs, shader values, original
recipe and dependency bytes remain exactly pinned; all PNG metadata is verified.

Separate `resume_render_v2.py` accepts only max1LSB, at most64changed RGBA
channels, corresponding bounded mean, and exact alpha. It records observed max,
mean, count and threshold in its probe receipt. This is a disclosed render
precision tolerance, not geometry tolerance or image editing. Broader errors
fail before inheritance or missing-frame rendering. It also refuses to run while
the prior exact view's resume PID is present. Original recipes/first resume and
all failure evidence remain unchanged. Root authorized this bounded correction
after reviewing the measured errors.
