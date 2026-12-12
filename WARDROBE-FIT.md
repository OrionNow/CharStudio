# Wardrobe fit checks

## What showed up in the first mix-and-match sweep

The most persistent visible poke-through tracked back to **garments and gear fitted independently to the same body**, not wrong slot ownership. A plate fitted just above its own thin liner shared the volume of an unrelated outer jacket. The slim Red-Lens shin plates and straps likewise intersected fuller trousers around knees and calves. This is why the original presets could look right while mixed items did not.

- **Chest Armor over Top:** Red-Lens chest plates over the Field Technician jacket on both bases and the female Casual Hoodie. Fabric appears through the plate face and seams, not just at the expected edge.
- **Legs over Bottom:** Red-Lens shin gear over Comms and Cloaked Operator trousers on both bases and male Legacy Field Fatigues trousers. The knees and calves protrude through the fronts of the guards.
- **Not automatic failures:** cuff and boot overlap, socks inside shoes, intended belt contact, and similar nested or painted layers. The audit lists potential contacts and needs depth/visible review before publishing an incompatibility.

The confirmed pairs now leave the armor **equipped but not drawn** with a **No fit** label and the blocking item named. Removing the underlying garment restores the armor. The original Red-Lens undersuit and equipment still render together. An authored layered mesh for a pair takes precedence over the exclusion.

## Adding new clothing

1. Give each separate garment one stable ID and its real slot. A continuous dress/coverall reserves Top and Bottom; a removable harness, belt, glove, or knee pad does not piggyback on those slots.
2. Fit rigid parts over an actual garment envelope, not an offset from bare skin. Check chest depth/sleeve bulk, waist bands, calf/knee area, and ankle clearance. Match the underlying garment's named pose and morph channels.
3. Pair a bulky outer piece with the exact fitted underlayer using `layered_scenes`, or record a verified compatible existing fit in the outer coat's `keeps_visible`. For a verified bad pair without a dedicated variant, use `fit_excludes` on the outer piece. Do not declare incompatibility just because contact triage reported an intersection.
4. Test the pair from front, ¾, side and back before deciding. Use the actual Godot creator, include both body bases where supported, and exercise short/tall, A-pose/standing, and female bust −100/0/+100 where relevant. Check hat, shoulder, glove, and boot boundaries. Repeat with the neighboring layers active.
5. Prove equip order independence, item removal/restoration, and the complete authored preset with a regression test.

## Run the sweep

From the Godot project root after importing assets:

```sh
godot --headless --path . -s res://character/tests/wardrobe_mix_smoke.gd -- --triples --export /tmp/wardrobe-pairs.json
blender -b -t 2 --python-exit-code 1 --python character/source/audit_wardrobe_contacts.py -- /tmp/wardrobe-pairs.json /tmp/wardrobe-audit
```

Godot runs every item pair through the real inventory slot, order, and visibility rules. `--triples` additionally verifies the same logical outcomes for every legal three-item selection. Blender tests geometry contact on visible pairs that both have meshes, in three morph envelopes approximating the editor's fit review. It does not simulate shaders, render visibility, all possible complete outfits, or all slider cross-products. Review the CSV for candidates, confirm actual visible defects, and only then apply a fit variant or explicit block.

Baseline: 10,384 item pair checks (9,522 legal), 285,734 legal three-item order checks, and 23,607 geometry profile checks on the 7,869 visible pairs with separate meshes after the fit exclusions. Those numbers are a snapshot of the 200-entry catalogue and will change as items are added.
