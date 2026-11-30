# M02.3 Forest Sanctuary — implementation and validation

## Status

**Incomplete first pass; not approved against the reference and not validated as a complete playable route.** The new scene is `Assets/AETHER/M02/Scenes/M02_ForestSanctuary.unity`. The approved visual reference is `AETHER M02_ Forest Sanctuary Blueprint.png` in the project root. The mapping plan is `Documentation/M02_3_ForestSanctuary_Plan.md`.

The scene reuses existing M02 forest, pine, fern, wildflower, path, rope-bridge, camp, lookout and shrine prefabs. A scene-specific sky material is `Assets/AETHER/M02/Materials/Scene/M02_ForestSanctuary Sky.mat`. The initial path root is disabled in the new scene, not deleted; a new path layout and forest dressing were added. The bridge was lowered and two obstacles moved; a central ledge was disabled in the new scene. Shared prefab and original sky material assets were not edited for this pass.

## Visual review

Actual 1280 × 720 Unity Editor camera renders are in `Logs/M02.3/Review/` (before correction) and `Logs/M02.3/Final/` (after correction). They are temporary-camera renders, **not** Play Mode Game-view screenshots. `09_top_down_camera.png` is an orthographic camera render, not a saved Scene-view screenshot. A Scene-view multi-angle preview was inspected but not saved as a deliverable.

A review/correction pass addressed the central obstruction, bridge height and sky material. The scene still differs substantially from the approved concept: it lacks the traversable separate arrival island, a gorge-spanning bridge, waterfall effects, the blue-crystal shrine emphasis, richer tree canopy and a convincing peach/lavender sunset. The island is relatively flat and the lower horizon is dark violet. The trail/landmark sequence is not established as a complete loop. The existing HUD still calls the scene Sunset Isle and instructs players to follow gold markers. These are open defects, not visual sign-off.

Final camera captures: `01_spawn_vista.png`, `02_bridge_approach.png`, `03_forest_trail.png`, `04_explorer_camp.png`, `05_lookout.png`, `06_shrine_approach.png`, `07_gorge_no_waterfall.png`, `08_elevated_overview.png`, `09_top_down_camera.png`.

## Validation results

| Check | Result | Evidence / scope |
|---|---|---|
| Editor compilation and scene load | PASS | Scene opened and Play Mode started in Unity 6000.4.0f1. This is not a player build. |
| Scene structure | PASS | After Play Mode: 16 roots, 369 GameObjects including inactive, zero missing scripts, null material slots or missing/internal-error shader references. Selected player, input, camera and route references assigned. |
| Spawn and ground | PASS | Spawned at approximately (2, -4.32, 12), grounded. |
| Forward movement | PASS | Synthetic W input moved from (2, -4.32, 12) to (2, -4.19, 3.47) over 2 seconds; grounded at end. |
| Run and jump | PASS | Synthetic W + Shift + Space probe rose from y=-4.32 to a sampled maximum y=-2.62; sampled peak horizontal speed 7.00 m/s; grounded at end. |
| Bridge approach crossing | PASS, limited | After runtime-only reposition to (0.5, -4.20, 11.8), synthetic W moved to (0.5, -4.26, 0.33) in 2.7 seconds, grounded at end. Terrain lies underneath: this does not prove the bridge collider supports a crossing over a gap, nor continuously prove grounded state. |
| Shrine objective | PASS, limited | Runtime-only teleport into the destination followed by normal updates set `ReachedDestination=true` while grounded. Full on-foot reachability was not tested. |
| Fall recovery | PASS, limited | Runtime-only teleport below the reset height returned the player to spawn, grounded, and cleared the destination flag. An actual fall from the island edge was not tested. |
| Runtime exceptions | PASS, limited | No Console errors or warnings were reported for the observed probe window. Unity AI ModelSelector emitted informational `NoSubscription` messages; these are unrelated to the tested gameplay and are not asserted to be gameplay errors. |
| Full route, path width, landmark access, discoveries | NOT TESTED | No continuous human playthrough or complete traversal performed. |
| Bridge collider support over a gap | NOT TESTED | The bridge overlaps island ground. |
| Orbit, camera occlusion and character visibility | NOT TESTED | Not exercised through a representative traversal. |
| Target performance | NOT TESTED | No representative player-build profiler measurement. |
| Concept visual match | FAIL | See visual-review gaps above. |
| Standalone top-down Scene-view capture | BLOCKED | Only an orthographic camera render and an unsaved multi-angle Scene-view preview were obtained. |

## Next pass

1. Establish a safe, tested route and meaningful bridge/gorge layout before additional dressing; walk it end to end and validate collider support, camera visibility, discoveries and recovery.
2. Obtain or create approved Unity-ready waterfall, silhouette and shrine treatments without changing shared source assets; strengthen the golden-hour palette and forest density against the reference.
3. Correct scene-local HUD/wayfinding mismatch without altering the shared M01 behavior, then recapture real Game-view and Scene-view evidence.
4. Profile a representative player build on target hardware and verify any build scene configuration separately.

No M03 or CP05.1 integration was performed. No commits or pushes were made. Project files and untracked assets already existed in the working tree before this pass; consult git status rather than treating the whole untracked `Assets/AETHER/` tree as newly created by M02.3.
