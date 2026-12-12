# CharStudio

A low-poly, PSX-style character creator. Open the root [`project.godot`](project.godot) in Godot 4.7. See the [1.1.7 changelog](1.1.7%20Changes.md) for release notes.

## Customization in 1.1.7

### Body and appearance

| Category | Male | Female |
| --- | ---: | ---: |
| Body proportion sliders | 10 | 12 |
| Body build presets | 3 | — |
| Poses | 2 | 2 |
| Hairstyles | 7 + bald | 10 + bald |
| Hair and brow colors | 8 | 8 |
| Skin tones | 8 | 8 |
| Eye colors | 8 | 8 |
| Face shapes | 2 | 2 |
| Eye shapes | 8 | 8 |
| Brow shapes | 8 | 6 |
| Mouth shapes | — | 3 |
| Facial hair | 2 + clean-shaven | — |
| Makeup | — | 2 + none |
| Light blush | — | On/off |
| Freckles | — | On/off |

A dash means the editor does not expose a customization control for that body. The male build presets are Lean, Standard, and Powerful. Both bodies support an A-pose and standing idle.

### Wardrobe

| Category | Male | Female |
| --- | ---: | ---: |
| Headwear — base layer | 1 | 2 |
| Headwear — outer layer | 2 | 3 |
| Upper body — base layer | 2 | 6 |
| Upper body — outer layer | 5 | 12 |
| Lower body — base layer | 1 | 4 |
| Lower body — outer layer | 5 | 9 |
| Footwear — base layer | 0 | 4 |
| Footwear — outer layer | 5 | 13 |
| Handwear — base layer | 1 | 1 |
| Handwear — outer layer | 0 | 0 |
| **Selectable wardrobe entries** | **22** | **54** |
| Named outfit presets | 6 | 13 |

Wardrobe counts are per slot and exclude “None” and disabled entries. A piece listed in two slots counts once in each slot. Presets combine existing pieces and are not included in the wardrobe totals.

Standing Idle blinks on both bases using the Mech Game eyelid effect. A-pose and equipment thumbnails stay still.

## Equipment prototype branch

See [Equipment inventory](EQUIPMENT.md) for the paper-doll inventory and mapping workflow. The counts above describe the retained legacy catalog; base underwear and five Legacy outfits are mapped and selectable on this branch: Laboratory, Casual Hoodie, Mechanic, Field Fatigues and Parade Officer. **Cloaked Operator**, **Comms Operator**, and **Field Technician** are available under Current on both bases.

The Current tab also includes **Dress Uniform**, **Flight Crew**, **Red-Lens Armor**, **Armored Pilot**, and **Beret Officer**, each available on both bases.
