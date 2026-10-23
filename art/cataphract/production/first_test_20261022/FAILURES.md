# First-test producer failure evidence

Pilot1: stopped before rendering or any native save. Blender's library loader
mutated the Python list assigned to data_to.objects in place, replacing string
names with loaded Object references. The next lookup consequently used an Object
as a string dictionary key. Exact recipe/logs are retained under the owned
`_work/cataphract-first-test-20261022/failures/pilot1` source checkpoint.
Copy the requested name list into the loader, preserving the name/relative-frame
map. Rerun the same one-phase native pilot under a fresh tag. No pose, attachment
calibration, source asset or installed game changed to accommodate this failure.

Pilot2: stopped at snapshot material binding before any PNG. Mesh-data material
slots are not the rendered object slots when a source uses OBJECT overrides.
Use actual object material slots consistently for both the material inventory and
snapshot assignment, as the exercised R115 producer does. Exact old renderer and
unique pilot2 logs are retained; do not weaken the missing-material failure.

Lance arrow fall: sourceframe35/facing2 exceeds the384px standing canvas
(xmax394.73). The bounds gate stopped before cropped output could enter a
complete manifest. Expand only death canvases to512px, moving the ground pivot
64px on each axis, retaining57.37pixels/metre. The approved pose/drop is not
moved or shrunk. The packer uses actual image dimensions. Failed raw/log/script
remain until the corrected action is verified; then remove reproducible full
frames while retaining logs, source recipe and measurements.
