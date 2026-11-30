# AETHER CP02-A — Protagonist silhouette blockout

## Open this file

`production/AETHER_CP02_A_YoungExplorer_Silhouette_v001.blend`

This is the delivered CP02-A review version. The two `working_*` files are retained intermediate iterations, not the review target.

## Review first

- [Reference comparison](Review/AETHER_CP02_A_Reference_Comparison.png)
- [Front, back, left, right and three-quarter contact sheet](Review/AETHER_CP02_A_Silhouette_ContactSheet.png)
- Individual 1000 × 1200 renders: `Review/01_Front.png` through `Review/06_ReferenceAngle.png`.
- Files named `preview_*` or `refined_*` are earlier iteration evidence, not the final review renders.

The actual source JPG was inspected before modeling and again alongside the blockout renders. Comparison prompted corrections to scarf overlap, curved/asymmetric hems and the amount of teal on the boots. This is an approximate form study, not a pixel-aligned reconstruction or a finished costume. The source pose and the neutral blockout pose differ. Side and back forms are conservative interpretations because no corresponding reference views were supplied.

## Editable scene

- Blender 5.2.3 LTS; a single isolated character review scene.
- Provisional height: **1.300 m**, soles on Z=0.
- Dimensions: approximately **0.744 × 0.401 × 1.300 m**.
- Front: -Y. Character left: +X.
- 56 separate editable character mesh objects under `AE_CH_YoungExplorer_CP02_A_ROOT`.
- Named collections for hood, face/eyes, scarf, tunic/sleeves, leather/pouch, trousers/hands and boots.
- Separate viewport-reference and review-stage collections; stage objects are not character content.
- Six named review cameras; file opens with the reference-angle camera active.
- The original reference is packed byte-for-byte into the Blender file in a hidden, non-rendering reference collection.
- Temporary solid-color materials. No material image textures, rig or animation.
- 17,600 base-mesh triangles; 51,684 evaluated triangles with editable smoothing/bevel modifiers. This is not an optimized game-ready mesh or an FPS claim.

## Deliberate blockout limits

Hands are mitten-like placeholders. Hood and scarf folds are broad simplified volumes. Leather and pouch forms are simplified. Pink symbols, hanging charms, stitching, fine wrinkles, detailed fingers, final topology, UVs, textures, rigging and animation have not been added. No Unity export/import was performed.

## Preservation and verification

`preservation_before.json` fingerprints 113 pre-existing files across the reference, CP01 source work, Assets, Packages and ProjectSettings. `preservation_after.json` records the final comparison. `saved_file_verification.json` records a successful fresh-process read-back of the delivered Blender file, the packed reference hash and review image hashes. `blockout_manifest.json` records character measurements and file provenance.

Saved Blender SHA-256:
`c31c74abf60b5da2b98fece75d6fddc15f129e18c09daed60adec34ea74341c1`

Reference SHA-256:
`3ece80afca5b92fd8126ebf848db26ae97e43b16aa7f0b6720fb18286e4068cc`

All work was performed in separate background Blender processes. The user's open Blender session was not used to build or save this character. No packages were installed or commits created. The `scripts/` folder is provenance; scripts refuse to overwrite their outputs and are not an idempotent rebuild command.

## Approval gate

**STOP: awaiting the user's visual approval of CP02-A.** No detailed modeling or subsequent character checkpoint is authorized automatically.
