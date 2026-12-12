# Wardrobe fit checks

## What showed up in the first mix-and-match sweep

The most persistent visible poke-through tracked back to **garments and gear fitted independently to the same body**, not wrong slot ownership. A plate fitted just above its own thin liner shared the volume of an unrelated outer jacket. The slim Red-Lens shin plates and straps likewise intersected fuller trousers around knees and calves. This is why the original presets could look right while mixed items did not.

- **Chest Armor over Top:** Red-Lens chest plates over the Field Technician jacket on both bases and the female Casual Hoodie. Fabric appears through the plate face and seams, not just at the expected edge.
- **Legs over Bottom:** Red-Lens shin gear over Comms and Cloaked Operator trousers on both bases and male Legacy Field Fatigues trousers. The knees and calves protrude through the fronts of the guards.
- **Not automatic failures:** cuff and boot overlap, socks inside shoes, intended belt contact, and similar nested or painted layers. The audit lists potential contacts and needs depth/visible review before publishing an incompatibility.

Armor is neither hidden nor inflated by clothes. Shin/leg gear has a slightly deeper local cloth inset so a coarse trouser edge does not break through the knee or shin plate. The fitter protects adjacent uncovered fabric. The order is **posed base body → seat the armor → tuck only the overlapping fabric**. The same plate sits in the same place with or without a bulky garment. The solve starts from the authored meshes every time, so switching clothes, moving a slider, and switching back do not build up deformation. Sleeves retain skin clearance across coarse triangles at the edges of shoulder and forearm plates, not just at the triangles’ corners. Removing armor restores the garment. Open coats keep their authored cut and existing tailored variants. A local seam allowance of at most 1 cm gives the fabric room where it actually touches an outer plate; nothing scales the whole coat.

## Adding new clothing

1. Give each separate garment one stable ID and its real slot. A continuous dress/coverall reserves Top and Bottom; a removable harness, belt, glove, or knee pad does not piggyback on those slots.
2. Author a stable, close-fitting shell in **Chest Armor**, **Shoulders**, **Arms**, or **Legs**. Keep the visible metal thickness, but do not leave space for the bulkiest coat. These slots automatically register with the solver on both body bases. Use the body’s native pose and morph channels and consistent seam positions across material surfaces. Keep intentional utility relief within the design; if it needs extra clearance, an item can declare `"armor_clearance_m": 0.026` (meters).
3. Keep fitted pieces in their actual slots so the stack can infer their inner neighbors. Use a `layered_scenes` asset when a specifically tailored cut (for example, a compressed hoodie hem) looks better than shared clearance. Never hide a normal armor layer to handle cloth fit.
4. Test the pair from front, ¾, side and back before deciding. Use the actual Godot creator, include both body bases where supported, and exercise short/tall, A-pose/standing, and female bust −100/0/+100 where relevant. Check hat, shoulder, glove, and boot boundaries. Repeat with the neighboring layers active.
5. Prove equip order independence, item removal/restoration, and the complete authored preset with a regression test.

## Run the sweep

From the Godot project root after importing assets:

```sh
godot --headless --path . -s res://character/tests/wardrobe_mix_smoke.gd -- --triples --export /tmp/wardrobe-pairs.json
blender -b -t 2 --python-exit-code 1 --python character/source/audit_wardrobe_contacts.py -- /tmp/wardrobe-pairs.json /tmp/wardrobe-audit
```

Godot runs every item pair through the real inventory slot, order, and visibility rules. `--triples` additionally verifies the same logical outcomes for every legal three-item selection. Blender tests geometry contact on visible pairs that both have meshes, in three morph envelopes approximating the editor's fit review. It does not simulate shaders, render visibility, all possible complete outfits, or all slider cross-products. The Blender sweep uses source glTFs and does not include the creator’s adaptive correction. To verify the actual corrected geometry, run the adaptive fixture and export the mounted surfaces with the commands below.

Baseline: 10,384 item pair checks (9,522 legal), 285,734 legal three-item order checks, and 23,607 geometry profile checks on the 7,869 visible pairs with separate meshes after the fit exclusions. Those numbers are a snapshot of the 200-entry catalogue and will change as items are added.


```sh
godot --headless --path . -s res://character/tests/adaptive_armor_fit_smoke.gd -- --export /tmp/adaptive-fit.json
blender -b -t 2 --python-exit-code 1 --python character/source/audit_adaptive_layer_fit.py -- /tmp/adaptive-fit.json
```

The runtime works in body-local coordinates. It samples the actual posed skin, only removes excess stand-off, and limits travel by category. Material seams are solved together. Broad triangles are checked across their faces as well as at their vertices so bringing plates inward cannot easily sink a convex body region through them. Uncertain or already-penetrating faces are not forced farther inward. Once seated, the actual metal faces, not a scale multiplier or a bounding hull, define where cloth can tuck. The fixture checks source topology, UVs and morphs, bounded coat clearance and restoration, armor independence from clothing, a synthetic new plate without any catalogue tuning, and garment restoration.

### Side-first visual regression

```sh
godot --headless --path . -s res://character/tests/armor_side_fit.gd -- /tmp/armor-posed.json
python character/source/audit_armor_side_fit.py /tmp/armor-posed.json /tmp/armor-check.csv --jobs 4
```

Append `quick chest-only` after the JSON path to exercise the Flight Harness, Field Chest Rig and Segmented Chest Armor individually on matching and unrelated sleeves. The fixture checks that torso-only fit leaves posed sleeve vertices alone.

Append `catalogue` after the JSON path for the additional neutral-pose sweep of every applicable independent armor/cloth pair. The regular sweep covers both bodies, matched outfits, armor without a top or bottom, mixed jackets and trousers, standing and A-pose, and compact/neutral/broad slider settings. The audit checks both 90-degree profiles, front, three-quarter and back; use `--before OLD.json --sheet REVIEW.jpg` for a shaded before/after sheet. Archive the accepted CSV; on the next same-mode sweep pass it as `--baseline-csv accepted.csv`. The command flags newly enlarged side holes or a sizeable increase in armor overhang relative to bare skin and depth warnings by armor slot and camera group. Missing or added cases require a fresh baseline after review. Enclosed silhouette holes and depth contacts are warnings, not proof of visible clipping: confirm unusual results visually. Deep pre-existing intersections, open-edge effects, very thick layers, and individual custom coat cuts may still need a small authored correction. This is a creator fitter, not an animation-time physics simulation.
