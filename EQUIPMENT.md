# Equipment inventory prototype

Open the root Godot project and select **Inventory** in the header. Choose **Outfits** or an equipment slot in the left category list. The middle pane contains **Current** and **Legacy** tile grids. The right pane is the live, orbitable model. In a graphical session, item thumbnails are lazily rendered and cached using the same fitted model with the item selected; no third-party images are used.

On the female base, choose **Outfits → Legacy → Laboratory** or **Casual Hoodie** to equip a complete look. Switching presets clears unrelated gear from the previous outfit. **Nothing** is available for both bases and restores only the default underwear, without changing body or appearance.

### Laboratory

| Item | Slot |
| --- | --- |
| Lab glasses | Eyewear |
| Open lab coat | Coat |
| Belted sheath dress | Top + Bottom |
| Fingerless gloves | Hands |
| Sheer tights | Socks |
| Court shoes | Shoes |

### Casual Hoodie

| Item | Slot |
| --- | --- |
| Casual hoodie | Top |
| Casual shorts | Bottom |
| White ankle socks | Socks |
| Canvas sneakers | Shoes |
| Blue-striped bra | Underwear Top (hidden under the hoodie) |
| Blue-striped panties | Underwear Bottom |

### Additional Legacy outfits

| Outfit | Slot assignments |
| --- | --- |
| Mechanic | Coveralls with built-in gloves (Top + Bottom + Hands); work boots (Shoes) |
| Field Fatigues | Field jacket (Top), cargo trousers (Bottom), fingerless gloves (Hands), combat boots (Shoes) |
| Parade Officer | Peaked cap (Hat), belted tunic with skirt (Top + Bottom + Waist), compression shorts (Underwear Bottom), thigh-highs (Socks), parade boots (Shoes) |

### Cloaked Operator (Current)

Switch to either base and open **Inventory → Outfits → Current**. This new outfit uses nine independently fitted models: V-visor Helmet, Cloak, Chest Armor, Top, Bottom, Waist, Legs, Hands and Shoes. The charcoal field shirt and slate trousers can be worn without their rig, belt or cloak. Thigh pouches and kneepads share one Legs piece; the boot model is separate. Base underwear is unchanged and hidden by opaque clothing.

The closed helmet temporarily hides hair, eyewear, hats, face and ear accessories, without changing their selection. No automatic replacement of the original body, face, or hair assets is involved. Both bases use the original female outfit design and the same rebuilt V-visor helmet. Their index streams, UV layout, and materials match; positions and morphs are fitted for each body. The design-parity smoke test checks all nine pieces to prevent the two versions from drifting again. The fitting sources are checked in under `character/source/`; generated turnaround reference images remain separate from the project.

### Comms Operator (Current)

Available on both bases with matching design, texture, and slot assignments. The antenna headset uses **Ears** and leaves the selected hair visible. The plate harness (**Chest Armor**) is separate from the rolled-sleeve shirt (**Top**). Cargo trousers (**Bottom**), the utility belt (**Waist**), and the right-thigh pouch and knee plates (**Legs**) are separate. This preset shares the existing fingerless gloves and cuffed boots with Cloaked Operator, without adding duplicate inventory entries.

### Field Technician (Current)

The female and male fits share the same padded burgundy-yoke jacket, charcoal trousers with the left-thigh accent, large thigh pouches and gray knee plates, and black rectangular glasses. The fitted crew-neck tee is selectable under **Underwear Top**, and the jacket's open collar allows that specific tee to remain visible. Glasses are **Eyewear** and leave the selected hair visible. The belt, gloves, and boots reuse their existing equipment items.

### Five faction outfits (Current)

All five are available on both bases. Each has one shared design and material set, with the shape and morphs fitted to the respective body.

| Outfit | Signature pieces |
| --- | --- |
| Dress Uniform | Garrison cap, gray shirt and tie, fitted burgundy-trim jacket, knee skirt and opaque hosiery (female), straight trousers and dark socks (male), and short ankle boots |
| Flight Crew | Flight jacket and trousers, independent segmented collar, chest harness, shoulder plates, and leg gear |
| Red-Lens Armor | Closed helmet, segmented chest armor, independent shoulder and arm guards, slim undersuit, and shin and thigh armor |
| Armored Pilot | Slim red-piped flight suit, compact chest plate, shoulder plates, and paired thigh and knee gear |
| Beret Officer | Beret, asymmetric shoulder cape, split-hem field tunic, narrow striped trousers, chest plate, and thigh gear |

Common boots, gloves, and square-buckle belts reuse the existing inventory IDs where they match. The flight collar is independent of the helmet slot, and the officer hats keep hair visible. Outfit references are delivered separately from the project.

### Coat coverage

The lab coat covers Top and Bottom. The lab dress already has a compatible fit. Casual Hoodie and Casual Shorts automatically use fitted under-coat variants, keeping their original silhouettes when the coat comes off. A new item in a covered slot remains equipped but is hidden until it has an approved fit. The rule does not affect socks or shoes.

For additional outer items, declare `covers_slots` and a visibility `priority`. Supply a fitted scene in the underlayer's `layered_scenes` for the specific outer item, or list the underlayer in the outer item's `keeps_visible` only if its existing mesh is already fitted. The variant replaces the legacy render channel while the outer item is on.

### Default clipping hierarchy

Outerwear resolves ahead of armor and accessories, then clothing, then base layers. Opaque **Top** and **Bottom** pieces hide their matching underwear by default, without unequipping it. Remove the opaque item to reveal the original selection again. Set `reveals_items` for a specifically fitted compatible underlayer, or `reveals_slots` when a garment intentionally leaves the entire base slot exposed. The hierarchy alone does not erase partially exposed layers: shoes do not hide socks, and the open coat displays approved underlayers normally. The documented coat coverage rule still handles unfitted tops and bottoms.

### Slot behavior

- **Occupied by** means one garment uses multiple slots. Both rows show the same equipped item's details. Replacing any occupied slot names the displaced garment and all its slots.
- **Hidden by** means the item remains equipped and comes back when the blocking piece is removed. The lab dress hides the underlying sports bra and boyshorts while fitted.
- Five Legacy outfits and the base underwear are mapped; Cloaked Operator, Comms Operator, and Field Technician are in the Current tab. Other legacy items and presets are retained in the archive.

## Mapping the wardrobe

`character/studio/equipment.gd` is the catalog and occupancy model. Add a Legacy mapping by archived ID (`legacy/body/old_channel/index`), or add a Current item with a stable ID, name, body and ordered `slots` array. The first slot is the primary row. For example, a dress can be `["top", "bottom"]`; that example is exercised by tests, not assigned to a production asset.

Use the existing legacy render channels only when the piece is compatible with them. For multiple pieces that need the same old render channel but should layer together (for example, a coat and chest armor), use independent fitted scenes in body-local space with the morph channels supplied by `attach_outfit()`. Use `hides` for explicit slot visibility exclusions, `hide_items` for specific item exclusions, and a higher `priority` for the item that should remain visible. By default, pieces in different slots do not displace one another.

Shape JSON files preserve stable equipped IDs. Older shape files keep their appearance and sliders but open with only base underwear in this branch, rather than reactivating old clothing channels. Other callers of the shared body scripts keep their existing behavior.

Run the inventory regression check:

```sh
godot --headless --path . --script res://character/tests/equipment_inventory_smoke.gd
```
