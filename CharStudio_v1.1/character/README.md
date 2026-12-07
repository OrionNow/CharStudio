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
