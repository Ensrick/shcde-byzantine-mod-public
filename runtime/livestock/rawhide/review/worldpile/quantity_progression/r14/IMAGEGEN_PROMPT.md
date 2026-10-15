# Source image generation

`whole_hide_on_canvas_source.png` was generated with the built-in ImageGen
tool, `transparent_background=true`, using these two images as references:

1. `../r8/approved_hide.png` — approved rawhide material and frayed-edge
   reference, not the target geometry.
2. The generated native-goods reference
   `_work/rawhide-native-four-tile-method/native_visual_stages.png` — angle
   and lighting reference only. Recreate that reference with
   `../../native_four_tile_method/reconstruct_native.py` first.

Exact prompt:

> Create one isolated isometric game-sprite source of a WHOLE DEER OR COW HIDE spread completely flat, viewed from about 35 degrees above in the Stronghold Crusader Definitive Edition pre-rendered resource angle. This must read unmistakably as an animal-hide outline: broad shoulder and hindquarter lobes, four short splayed leg extensions, a narrower neck end and subtle tail notch; no head, no face, no taxidermy body. Thin irregular frayed edges. NOT a rectangle, NOT a square, NOT a folded blanket or tied bundle, no spots. Natural tawny reddish umber-brown rawhide with fine non-spotted organic texture. The hide lies over ONE slightly larger flat sheet of coarse woven muted oatmeal-grey linen canvas; the canvas perimeter and hem are clearly visible around the hide. Both are low and nearly flush to ground, with a narrow dark contact shadow between hide and canvas and immediately beneath canvas. Strong directional light from upper left, highlights on the upper-left hide surface, deeper shadows to lower right. Keep silhouette and shading readable when shrunk to 25-30 pixels wide. Transparent background, no platform, no stockpile tiles, no wood, no extra hides, no text, no glow or broad drop-shadow. Use the supplied folded-hide image ONLY as texture and color reference, not shape; use the supplied native sprites ONLY for isometric angle and lighting style.

The source PNG's SHA-256 is recorded by `preview_layered_stack.py` in its
receipt. The art has not yet received full game-scale progression approval.
