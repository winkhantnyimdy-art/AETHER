# AETHER CP01-C — Quality and optimization report

## Status

**Complete as an editable Blender asset library for visual review. Not integrated into Unity and not claimed game-ready.**

Final file: `production/AETHER_CP01_C_AssetLibrary_v002.blend`.

Built and inspected through the connected Blender MCP in Blender **5.2.3 LTS**. Unity was queried read-only: **6000.0.23f1**, URP manifest version **17.0.3**, AMD Radeon(TM) **860M Graphics**. `Assets/Scenes/SampleScene.unity` still has three root objects and `dirty=False` at the end.

## Measured library

| Collection | Source assets | Triangles |
|---|---:|---:|
| A_TERRAIN | 10 | 2,192 |
| B_FOREST | 9 | 3,084 |
| C_NATURAL_PROPS | 8 | 828 |
| D_EXPLORATION | 9 | 2,244 |
| E_ATMOSPHERIC_GEOMETRY | 5 | 2,544 |
| **Total** | **41** | **10,892** |

- 6,068 source mesh vertices; 22 shared source materials.
- 126 material slots summed across the 41 source objects. This is **not** a measured Unity draw-call count.
- No source subdivision or other live modifiers. No source image-texture nodes.
- All 41 source objects are marked as Blender assets, with category tags and origin metadata.
- Catalog scene: 41 source meshes plus 4 hidden presentation-floor meshes, 26 hidden label objects, 1 camera and 2 lights: **74 objects**.
- Separate composition scene: 41 linked mesh instances, 1 camera and 2 lights: **44 objects**. The repeated assets total **15,978 triangles** in that preview.
- Presentation objects and repeated instances are excluded from the source inventory totals.

### Important sizes

- Main island: **45.000 × 34.496 × 20.607 m**, including the raised rear rocks and hanging underside; **1,034 triangles**. The height is the entire silhouette, not just the cliff band.
- Tall pine: approximately 9.21 m high, 826 triangles.
- Wide pine: approximately 6.06 m wide and 7.11 m high, 672 triangles.
- Young pine: approximately 4.91 m high, 518 triangles.
- Bridge: approximately 6.36 m overall length, 2.78 m overall width; nominal 6 m span and 2.4 m plank deck; 708 triangles.
- Grass clump: 44 triangles. Wildflower cluster: 204 triangles.

Exact names, dimensions, material names, origin conventions, vertices and triangle counts are in `asset_inventory.csv` and `asset_inventory.json`.

## Geometry / placement checks

All 41 source meshes passed the automated structural audit:

- Zero non-manifold edges, zero loose vertices and zero zero-area faces at the audit threshold of 1e-9 square metres.
- Source rotation is zero and source scale is one on all axes.
- Ground-contact assets have local minimum Z approximately zero (tolerance 0.0001 m).
- Floating islands use the nominal plateau datum as their placement origin; the waterfall uses its top lip; the suspended-rock cluster uses its anchor. These deliberate exceptions are recorded individually.
- Mesh material indices are valid and material slots are populated.
- Normals were recalculated and surfaces are intentionally flat shaded.
- Source translations arrange the catalog; they are not baked into the reusable geometry.

**Limits of those checks:** many assets contain several intersecting closed shells, such as timber joints, foliage tiers, rock ribs and cloud puffs. They are not Boolean-unified solids. The audit does not prove absence of self-intersections, provide a collision mesh, validate traversal or establish lightmap suitability. Terrain modules are overlap-dressed pieces, not a seamless edge-snapping terrain system.

## Actual visual review

The saved PNGs in `evidence/` were displayed and inspected through Blender MCP, not inferred from object existence.

1. `terrain_overview.png` — all ten terrain sources; broad asymmetrical island and separate modules.
2. `terrain_modules_overview.png` — closer view of cliffs, ledges, grass sections, spire and small floating island.
3. `island_side_validation.png` — cliff bands, fracture ribs and hanging underside.
4. `forest_overview.png` — all nine forest sources at real-world relative scale.
5. `forest_detail_overview.png` — lower forest-prop row.
6. `forest_micro_detail.png` — grass and optimized wildflowers close enough to inspect.
7. `natural_overview.png` — all eight natural-prop sources.
8. `exploration_overview.png` — all nine exploration sources.
9. `atmosphere_overview.png` — both clouds, distant island, waterfall and suspended rocks.
10. `sunset_composition.png` — linked-data island assembly for scale, palette and composition review.

### Revisions made after viewing evidence

- Replaced the rejected rectangular box stack with an irregular closed radial island shell, stepped cliff bands and offset rear features.
- Reduced distracting color spokes on grassy island caps.
- Added vertical fracture ribs and pointed lower ends to break continuous horizontal shelf bands.
- Corrected pine crown spacing and a protruding trunk tip.
- Rebuilt rock-like clouds into softly faceted overlapping puffs.
- Made the moss surface patch visible rather than leaving mostly buried tiny patches.
- Corrected cropped module/background-object framing and improved shadow-side illumination.
- Simplified wildflowers from **1,124 to 204 triangles** (about 82% fewer) and ground debris from **236 to 88**.
- Reduced the distant island from **12 to 6 material slots**, retaining its 884-triangle mesh.

## Quality limits / weaker assets

All requested asset types are represented; none is missing. The following are deliberate limitations or priorities for a later, separately approved pass:

- **Waterfall:** the weakest hero-view asset. It is static, opaque ribbon geometry, not convincing animated water. There is no foam, spray, water shader or fluid simulation. Suitable as a source shape for a later effects pass, not a finished close-up waterfall.
- **Clouds:** intentionally chunky, opaque, low-poly silhouettes. Appropriate for distant stylized dressing; not soft volumetric clouds and not recommended for close camera fly-throughs.
- **Main island:** the broad upper area is intentionally spare and the cliff rim remains strongly graphic. It is a reusable base rather than a finished, richly dressed landscape. The example assembly is not a validated walkable level or final cinematic shot.
- **Grass / flowers / debris:** low-cost solid geometry, without wind or LOD transitions. The 204-triangle flowers are more angular than the earlier version and should not be scattered without density/culling limits.
- **Wooden structures:** readable modular kit pieces, but no collision, interaction, destruction, ladder traversal or tested bridge connection system exists.

## Radeon 860M considerations

The mesh library is small, uses flat opaque materials, and avoids texture memory, alpha-card foliage, subdivision and simulation. These choices are favorable for an integrated GPU, but **no FPS, GPU frame time, memory or Unity draw-call benchmark was performed**. No fixed VRAM capacity or frame-rate guarantee is inferred from the GPU name.

Future scene performance will depend on visible instance count, shadows, resolution, material/submesh count and rendering configuration. Material slots remain a meaningful integration concern despite the low triangle count. A palette atlas or vertex-color material, instancing, distance culling, shadow limits and selected LODs are potential future work—not implemented or verified here.

## Outside this checkpoint

No Unity import/export, scene changes, packages, paid assets, external downloads, AI asset generation, gameplay or commits were performed. UV/lightmap unwraps, collision proxies, LODs, wind, animation and Unity URP material conversion are not included.

## Preservation and saved-file evidence

- The original `CP01_B_SunsetIsland.blend` was checked before and after by SHA-256 and is unchanged:
  `06627f7e433daba3f9d2892cf32f2357217b809bc1a481eb77b6757e3d57aeb6`
- No pre-existing `.blend` was overwritten. The production v001 and v002 saves are separate files. `AETHER_CP01_C_working_001.blend` is the initial safety copy, not the completed library.
- Final v002 is **334,368 bytes**, SHA-256:
  `0ddc67122cbea7eec2d9f0634f64764c21bc58ffbc0d17f0788a1011425efcc1`
- Blender's library reader successfully inspected a temporary byte-identical copy of the saved v002 file and found all 41 source-object names and both scenes. The temporary copy was removed afterward.
- Final live Blender inspection reports v002 as the current file and `dirty=False`.
- Git reported no tracked-file changes; new work is confined to `SourceArt/CP01_C/`. The pre-existing blockout and manifest backup remain untracked and untouched.

### Tool failures, transparently recorded

1. A dynamic color-management enum query returned no enumerated items and raised `StopIteration` after terrain creation. The existing **AgX** transform was retained and preview setup resumed without re-creating assets.
2. Blender rejected loading the currently open file as a library (`Cannot load from the current blend file`). The check was changed to a temporary byte-identical copy, and the final v002 read-back verification succeeded.

## Approval gate

The library is ready for **visual review**. No Unity integration should begin until the island silhouette, asset style and stated limitations have been accepted.
