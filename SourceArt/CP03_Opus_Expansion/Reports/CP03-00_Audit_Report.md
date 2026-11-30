# AETHER CP03-00: Project inspection audit

Date: 2026-11-10 | Status: **PASS**

## Project
- Unity project root: `AETHER` (Assets, Packages, ProjectSettings, Library). Unity scenes and settings were **read-only** and not opened or changed.
- Blender: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`, version **5.2.3 LTS**. Background (`-b --factory-startup`) render test **PASS** (`cp03_00_render_test.png`, EEVEE). Registered engine: `BLENDER_EEVEE`.

## Existing assets (duplicates to avoid)
- `CP01_B_SunsetIsland.blend` (root).
- CP01-C library `SourceArt/CP01_C/production/AETHER_CP01_C_AssetLibrary_v002.blend`: 41 assets, 10,892 tris, 22 materials. Faceted low-poly style.
  Assets with names close to CP03: `AE_FOR_FallenLog` (straight 3.7 m log), `AE_FOR_Wildflower` (single flower), `AE_NAT_RootFormation` (flat 0.67 m roots), `AE_EXP_Signpost` (2-arm post), `AE_EXP_WoodenBridge_6m` (rigid plank bridge), `AE_EXP_LookoutPlatform` (3.6 m deck), `AE_EXP_Lantern` (hanging lantern).
  CP03 versions will use **different names and designs**: a moss-covered hollow broken log, a patch of mixed flowers, a tall arching root cluster, a multi-arm signpost with a lantern hook, a slack rope bridge, a lookout on stilts with a roof and ladder, and stone ruin lanterns.
- CP02-A `AETHER_CP02_A_YoungExplorer_Silhouette_v001.blend`: silhouette blockout, 17.6k base tris. Known weaknesses: smooth helmet-like hood, mitten hands, plain tunic hem, simple rectangular boots, no symbols or charms, and only one strap with a pouch.

## References
- `Young_Explorer_Reference.jpg` (authoritative): near-frontal walking pose.
- `Aether Young Explorer Reference Sheet.png`: 6-view turnaround, 1.30 m height, palette (ivory, sand beige, brown leather, cream, deep plum, teal, rose pink, warm gray), and the component breakdown.

## Baseline protection
`baseline_hashes.json` contains SHA-256 hashes for 141 files: CP01_C, CP02_Character (including references), ProjectSettings, Packages, Assets, and CP01_B_SunsetIsland.blend. We check these hashes again at every checkpoint.

## Output
Isolated output: `SourceArt/CP03_Opus_Expansion/{Reports,Character,Forest,Exploration,Ruins,Review,Scripts}`. All files are new and versioned (`_v001`).

## Critical checks
| Check | Result |
|---|---|
| Blender available and renders headless | PASS |
| References readable | PASS |
| CP01/CP02 inventory read | PASS |
| Baseline hashes recorded | PASS |
| Isolated output created (did not exist before) | PASS |
