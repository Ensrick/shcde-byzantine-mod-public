# Byzantine Map Editor spear shield

`user_byzantine_shield_original.jpg` is the author's chosen shield and spear
image, copied unchanged from Downloads. `../tools/cutout_user_shield.py`
removes its white/grey backdrop by an exact-pixel chromatic cutout; it copies
every original RGB value inside the shield to
`user_byzantine_shield_cutout.png`. No generative redraw is used for the
shipped icon. The transparent PNG also has a copy in the author's Downloads.

`../tools/build_editor_menu_art.py` reduces that cutout to the game's **60×70
RGBA** resources in `../assets/tab_*.png`. The game displays them at 30×35, as
it does its original troop tabs. The normal state keeps the author's shield
colours. Hover tints the wood burgundy and adds a pale rim; selected makes the
wood visibly red; disabled dims the shield. The script identifies the bright
gold spear along its diagonal so the interaction tints primarily affect the
wood. The same alpha silhouette is used for all four states.

For reference, `../review/extract_native_tabs.py` reads the installed game's
`UI-MasterAtlas` Texture2D and the Script Extender's `UI-MasterAtlas.xaml`
crop coordinates. It writes the original Crusader, Arab and Bedouin tab states
under the ignored `../review/native_tabs/` folder. The native sprites are not
part of this repository. The relevant original Crusader keys are `UI-Buttons
A029` through `A032` for normal, hover, active and disabled; the Bedouin normal
reference is `A059`. Every crop is 60×70 and has transparent corners.

The cutout script is intentionally specific to the author's 960×1120 image.
After replacing that source, inspect the output and update its bounds checks
if the silhouette changes. The current cutout bounds are `(46,50,914,1038)`.
Run the cutout before the art builder, and compare the four states at actual
size with the game's native tabs before installation.
