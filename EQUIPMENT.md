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

### Slot behavior

- **Occupied by** means one garment uses multiple slots. Both rows show the same equipped item's details. Replacing any occupied slot names the displaced garment and all its slots.
- **Hidden by** means the item remains equipped and comes back when the blocking piece is removed. The lab dress hides the underlying sports bra and boyshorts while fitted.
- Only Laboratory, Casual Hoodie, and the base underwear are mapped. Other legacy items and presets are retained in the archive. The Current catalog is intentionally empty.

## Mapping the wardrobe

`character/studio/equipment.gd` is the catalog and occupancy model. Add a Legacy mapping by archived ID (`legacy/body/old_channel/index`), or add a Current item with a stable ID, name, body and ordered `slots` array. The first slot is the primary row. For example, a dress can be `["top", "bottom"]`; that example is exercised by tests, not assigned to a production asset.

Use the existing legacy render channels only when the piece is compatible with them. For multiple pieces that need the same old render channel but should layer together (for example, a coat and chest armor), use independent fitted scenes in body-local space with the morph channels supplied by `attach_outfit()`. Use `hides` for explicit slot visibility exclusions, `hide_items` for specific item exclusions, and a higher `priority` for the item that should remain visible. By default, pieces in different slots do not displace one another.

Shape JSON files preserve stable equipped IDs. Older shape files keep their appearance and sliders but open with only base underwear in this branch, rather than reactivating old clothing channels. Other callers of the shared body scripts keep their existing behavior.

Run the inventory regression check:

```sh
godot --headless --path . --script res://character/tests/equipment_inventory_smoke.gd
```
