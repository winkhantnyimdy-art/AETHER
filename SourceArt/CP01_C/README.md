# AETHER CP01-C — Blender asset library

## Open this file

`production/AETHER_CP01_C_AssetLibrary_v002.blend`

This is the optimized, verified version. It opens on the Blender composition preview. It has **41 original source assets** and **10,892 source triangles**, organized into five collections. No Unity integration has taken place.

Use Blender's scene selector to choose:

- **AETHER_Sunset_Composition** — an illustrative island assembly using linked copies of source meshes. Not a final game scene.
- **AETHER_AssetLibrary** — reusable source objects arranged by category at their real-world relative scales. Catalog translations are intentional; local rotations and scales are identity.

The source collections are `A_TERRAIN`, `B_FOREST`, `C_NATURAL_PROPS`, `D_EXPLORATION`, and `E_ATMOSPHERIC_GEOMETRY`. `Z_PRESENTATION` contains only preview lights, camera, hidden floor boards and labels. Do not treat it as game content. All 41 source objects are marked as Blender assets and tagged by category.

## Review files

- [Composition preview](evidence/sunset_composition.png)
- [Island side validation](evidence/island_side_validation.png)
- [Terrain overview](evidence/terrain_overview.png)
- [Terrain modules](evidence/terrain_modules_overview.png)
- [Forest overview](evidence/forest_overview.png)
- [Forest small props](evidence/forest_detail_overview.png)
- [Grass and flowers close-up](evidence/forest_micro_detail.png)
- [Natural props](evidence/natural_overview.png)
- [Exploration kit](evidence/exploration_overview.png)
- [Atmospheric geometry](evidence/atmosphere_overview.png)

The PNGs are actual Blender EEVEE renders, displayed and inspected through Blender MCP.

## Inventory and findings

- [Readable inventory](asset_inventory.md)
- [Spreadsheet inventory](asset_inventory.csv)
- [Detailed inventory and mesh audit](asset_inventory.json)
- [Quality and optimization report](QUALITY_REPORT.md)
- [Saved-file verification](save_verification.json)

The quality report explicitly identifies weaker assets and deferred integration work. In particular, the waterfall is a static geometry asset, not a finished water effect; the clouds are opaque faceted silhouettes. No frame-rate claim is made.

## Authoring provenance

The `scripts/` folder records the staged Blender construction and revision code. Source code is also embedded as `SOURCE_*.py` text blocks in the final `.blend`. Meshes are fully editable; the scripts are not needed to open or edit them.

These scripts are a sequential session record, **not a one-click import tool or idempotent build command**. They use a shared `AE_BUILD` namespace and refuse some existing output paths to avoid overwrites. Do not run them blindly against a working scene. The final saved meshes, inventory and images are the deliverables.

Earlier files are deliberately retained:

- `production/AETHER_CP01_C_working_001.blend` — initial safety copy of the inspected blockout before new production.
- `production/AETHER_CP01_C_AssetLibrary_v001.blend` — pre-optimization production snapshot.
- `production/AETHER_CP01_C_AssetLibrary_v002.blend` — **current review version**.

Everything is outside Unity's `Assets/` folder to prevent unintended Unity import. No existing `.blend` was overwritten. Stop at visual review; Unity integration needs separate approval.
