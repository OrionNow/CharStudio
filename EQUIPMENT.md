# Equipment inventory prototype

Open the root Godot project and select **Inventory** in the header. The character stays in the center: drag to orbit, use the view buttons, or scroll over the model to zoom. Select a labeled slot to browse its **Current** and **Legacy** items.

| Left rail | Right rail |
| --- | --- |
| Helmet | Coat |
| Hat | Top |
| Eyewear | Bottom |
| Face | Hands |
| Ears | Arms |
| Back | Legs |
| Cloak | Shoes |
| Shoulders | Socks |
| Chest Armor | Underwear Top |
| Waist | Underwear Bottom |

- **Occupied by** means one garment uses multiple slots. Both rows open the same equipped item's details. Replacing any occupied slot names the displaced garment and all of its slots before it removes anything.
- **Hidden by** means the item remains equipped and comes back when the blocking piece is removed. Hiding is defined per item, not automatically for every helmet or coat.
- Female defaults: Sports bra + Boyshorts. Male default: Boxer briefs. These are the only accessible Legacy pieces until mapping. All other legacy items and presets are retained as source assets and archive definitions, with no new slot assignments. The Current catalog is intentionally empty.

## Mapping the wardrobe

`character/studio/equipment.gd` is the catalog and occupancy model. Add a Legacy mapping by archived ID (`legacy/body/old_channel/index`), or add a Current item with a stable ID, name, body and ordered `slots` array. The first slot is the primary row. For example, a dress can be `["top", "bottom"]`; that example is exercised by tests, not assigned to a production asset.

Use the existing legacy render channels only when the piece is compatible with them. For multiple pieces that need the same old render channel but should layer together (for example, a coat and chest armor), use independent fitted scenes in body-local space with the morph channels supplied by `attach_outfit()`. Use `hides` for explicit slot visibility exclusions, `hide_items` for specific item exclusions, and a higher `priority` for the item that should remain visible. By default, pieces in different slots do not displace one another.

Shape JSON files preserve stable equipped IDs. Older shape files keep their appearance and sliders but open with only base underwear in this branch, rather than reactivating old clothing channels. Other callers of the shared body scripts keep their existing behavior.

Run the inventory regression check:

```sh
godot --headless --path . --script res://character/tests/equipment_inventory_smoke.gd
```
