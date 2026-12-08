# Character creator

Open `res://character/studio/creator.tscn` in the mech game and press **F6** to run the creator. To use the body in another scene, instance `res://character/female_body.tscn`. The character stands 168 cm tall by default. Left-drag to orbit, right-drag to pan and scroll to zoom. **Center** restores the framing.

### Body controls

Select **Male base** in the creator header for the 175 cm male model (160–190 cm). The Clothing tab offers **Boxer briefs**, **Service uniform**, **Field fatigues** and **Parade officer**. The parade set includes a peaked cap, gold-trimmed tunic, full-length trousers and dress boots. Uniform pieces can also be equipped individually. To instance the male body directly, use `res://character/male_body.tscn`. Run `python character/source/male_model.py` from the project root to rebuild its assets.

| Slider | Default | Initial range |
| --- | ---: | ---: |
| Bust | 0 | −100 to +100 |
| Resting drop | 100% | 0–200% |
| Upper torso width | 0 | −100 to +100 |
| Shoulder width | 0 | −50 to +50 |
| Arm thickness | 0 | −50 to +25 |
| Waist | 0 | −50 to +100 |
| Butt | 0 | −100 to +50 |
| Hips | 0 | −75 to +50 |
| Thighs | 0 | −25 to +50 |
| Height | 168 cm | 150–175 cm |
| Leg-to-torso ratio | 0 | −25 to +25 |
| Motion strength | 300% | 0–1000% |

Set **Min** and **Max** under a slider to change its range. Clear either box to restore its initial value. **Gap** sets the maximum distance between linked sliders. The edited slider leads and its partner follows when they reach the gap. All gaps start empty. Available pairs are hips and thighs, bust and upper torso, and upper torso and waist. Editing Gap on upper torso sets both of its links. Clear a gap to unlink that pair.

Resting drop has a size-dependent floor. Each positive bust point adds 1.25 percentage points to the floor. At +100 bust the minimum drop is 125%. **Save shape** stores appearance, pose, physics and slider limits in JSON.

### Integration and asset editing

Use `get_profile()` and `apply_profile(dictionary)` on the body instance to save and restore a character. Use `set_parameter(key, value)` for individual changes. Signed body controls use fractions of 100 points, height uses centimetres, and physics uses multipliers (3.0 represents 300%). For fitted clothing, call `attach_outfit(node)` with meshes containing the corresponding body blend shapes. The glTF mesh lists the target names.

The 512×512 atlas, region mask and generated glTF live in `assets/`. Run `python character/source/make_body.py` from the repository root to rebuild the body, both hairstyles and textures using Python's standard library.

To check scene loading, slider links and saved-profile compatibility, import the project once, then run `godot --headless --path . -s res://character/tests/slider_smoke.gd`.


### V9 clothing

The Clothing tab has an Under and Over slot for Head, Top, Bottom, Feet and Hands. Try jacket outfit equips the fitted tee, open jacket, boyshorts, thigh-highs and ankle boots. Each populated slot can be changed independently. Shape JSON includes selections. Earlier saves use the sports bra and boyshorts.

The body shader combines skin and under-layer textures in the shared UV layout. The jacket and boots are separate glTF meshes with named morphs bound through the body outfit API. Regenerate the texture atlases with `python character/source/make_body.py` and the garment geometry with `python character/source/garments.py`.

### Approved head transplant

This edition uses the original body, waist and Bust behavior, poses, clothing and slider ranges. The replacement head and neck are welded above the shoulders and the crown stays at the original 168 cm default height. The four hairstyles, cap and visor follow the replacement head. The Face tab offers the updated eyes and three independent brow shapes; brows follow hair color. Auto hair color is blonde on all styles, including the twintails. Selecting another style does not change an explicit color choice.

The head and hair have separate texture files so the original body and clothing artwork remains untouched. To regenerate the geometry from local copies of the supplied original and the Silhouette Refinement donor, see `character/source/transplant_head.py`. For verification, see `character/source/check_head_transplant.py` and the two `transplant_*_smoke.gd` tests.

This revision retains the restored head dimensions, wider neck, and improved face artwork. The female Face tab has **Original** and **Lower chin**. Saves using the retired face-shape ID 2 open with Original, while keeping all other settings. The original 168 cm crown and body sliders are unchanged. The face keeps the original project's 512×512 texture resolution, with clearer painted edges and skin colors matched to the original body. `head_registration.py` contains the geometry registration; `finish_transplant_face_texture.py` contains the optional head-only texture finishing pass.

### 1.2 WIP arm update
The female Arm thickness control now uses the former -50 fit at 0. Negative
values still slim the arms and positive values thicken them. Older female
shape files convert their saved arm thickness on load; the male scale is
unchanged. Standing idle has its front-view bend closer to the elbow, while
the A-pose and wrists stay put. Waist shapes are the original 1.2 WIP
shapes, including on fitted clothing.

### 1.2 WIP female headgear fit
The pilot visor aligns with the eyes and wraps around the temples. The peaked
officer cap is fitted to the current skull and its brim clears the forehead.
Both use local, reversible hair fits and follow the stature slider. The head,
unadorned hair, and male headgear are unchanged.

### Cap bangs and default pose
All four hairstyles retain their fringe under the cap. Hair 1's cap fit
covers the scalp above the ears. Hair geometry without the cap is unchanged.
Standing Idle is the female startup and reset pose. Saved poses are preserved.

### Retro face and hair
The female creator has three drawn eyes (Rounded, Tapered, Half-lidded),
three brows (Soft Arch, Straight, Angular Arch), and three mouths (Neutral,
Soft Smile, Slightly Open). They layer independently. Iris colors still tint
the iris, and brow color follows hair. New files store the face option version
and the mouth choice; older files use a neutral mouth and the closest new
eye and brow equivalents. Jaw choices and male options remain unchanged.

The female face, option atlases, and all four hair textures are 256×256,
sampled without smoothing. The textures follow the approved face mockups
and use the existing UVs and cap/visor fits. Hair ties and clips are not dyed.
To regenerate the textures, use the preceding Cap Fit Polish ZIP's
`character/assets` as source and the approved feature comparison PNGs
for `build_retro_face.py`; `build_retro_hair.py` uses the preceding asset
folder and the Hair/Face Rendition reference.

### Expanded female face options
Moe, Rectangular, Angular, and Winged (reference 4) join the three existing eyes.
Innocent, Determined, and Short join the three existing brows. Makeup offers
None, Soft Liner, or Rose Shadow. Light Blush and Freckles can each be toggled
and layered independently. Older presets keep their eye/brow/mouth choices
and default to no add-on cosmetics. Build the additional 256px atlas with
`build_expanded_face.py` and the four ordered reference images.

The original female body, skin, underlayer and clothing texture bindings are
restored. Female face and hair remain at 256×256.

### Winged defaults
The female creator starts and resets to Winged eyes, Innocent brows, and
Lower chin. Existing shape files keep explicit saved selections. Moe,
Rectangular and Angular retain separate eye contours and use pigments from
the Winged master, so a given iris swatch uses the same palette. Hair 1's
original low ponytail and all headgear fits are unchanged.

### Bright Oval and Layered Shag
Bright Oval adds taller irises, paired highlights and short outer lashes
using the Winged palette. Layered Shag adds a shoulder-length cut with
tapered layers, cheek flicks, split bangs and a crown tuft. Both use the
existing color swatches. Previous choices, defaults and clothing are intact.

### Fuller Layered Shag
The crown behind the ears and the rear layers have more depth, with a
fuller fall at the nape. The bangs, tuft, eyes, and cap-band fit stay in place.

### Layered Shag side coverage
The new beveled locks cover the exposed temples and ears from the side.
They join the cheek and rear layers without moving the existing front bangs.

### Chin stays fixed when changing Height
The chin and face move rigidly with the head at every stature. Lower chin
and Original remain independently selectable; neck and torso deformation
still work as before. The fix is reproducible with `lock_chin_to_height.py`.

### Rear layers, Bright Oval, and slider refinement
Layered Shag's rear locks start lower and sit closer to the head. The
front fringe and the side coverage around the ears are unchanged.
Bright Oval now has a Winged-style iris gradient and lashes, with both
pupils shifted 1.5 texture pixels toward the center.

The Bust slider changes depth at 75% of the former rate; width, vertical
shape, spring behavior, and the slider range are unchanged. Butt fullness
rounds the seat without pushing the deepest point backward; adjacent
clothing follows both sliders.
