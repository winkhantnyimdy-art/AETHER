# M02.3 Forest Sanctuary — reference and implementation plan

## Reference and baseline

Primary reference: `AETHER M02_ Forest Sanctuary Blueprint.png`, a 360° world sheet. Its top-down panel is the spatial guide; turntable views describe the floating silhouette; the hero establishes golden-hour hierarchy. The height labels are illustrative, not measured design dimensions.

Baseline: `Assets/AETHER/M02/Scenes/M02_Reborn.unity` (Unity 6000.4.0f1 / URP 17.4.0). The open, clean scene has 15 root objects and 288 GameObjects, including M01 player/camera and the M02 route/objective system. Work only in a new scene; retain gameplay references and shared source assets.

## Mapping and approach

- **Spawn meadow and path:** keep the working start, respawn and player references; make the main route legible with the existing path kit and avoid obstructing movement or sightlines.
- **Rope bridge:** retain and evaluate the existing bridge and collider, using framing rather than assuming the concept's disconnected arrival island can be copied safely.
- **Forest and natural props:** reuse imported pine and CP03 forest prefabs in restrained, irregular clusters, grounded to the actual island collider and clear of the traversable route.
- **Camp and lookout:** retain the existing campsite and lookout platform as distinct secondary landmarks; connect/read them from the existing paths without inventing a tower mesh.
- **Shrine:** retain the existing shrine, destination trigger and beacon; improve its visual prominence with existing ruins, crystal and lighting assets where feasible without blocking the objective.
- **Waterfalls, cliffs and floating silhouette:** reuse existing terrain/atmosphere assets; avoid adding collision to scenery. The source waterfall is a static ribbon, not the finished effect shown in the concept.
- **Lighting:** retain URP compatibility and work with scene-local lighting/settings; avoid changing shared materials, pipeline assets or package dependencies. Aim for amber sun, cooler shadow fill, peach/lavender distance and restrained emission.

## Validation gates

Check the new scene loads and retains component references and collision; capture real Unity views and compare to the concept before and after a correction pass if available. Test Play Mode, movement, jump, camera, bridge, objective and recovery separately. Mark anything unexercised BLOCKED or NOT TESTED. Do not equate editor rendering or batch compilation with playable validation; do not integrate CP05.1 or change M01 gameplay.
