# AETHER — M01 playable foundation

## Play

1. Open this project with **Unity 6000.0.23f1** (the version in ProjectVersion.txt).
2. Open `Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity`, or use **AETHER > M01 > Open playable island**.
3. Enter Play Mode and click inside the Game view. Use Fit/Free Aspect if the editor's fixed-resolution Game view crops the overlay.
4. Follow the gold stones, jump across the three raised platforms, and land beside the cyan beacon. The overlay confirms arrival.

| Control | Action |
| --- | --- |
| WASD / arrow keys | Camera-relative movement |
| Left Shift | Hold to run |
| Space | Jump (press once per jump) |
| Mouse | Orbit camera |
| Mouse wheel | Adjust follow distance |
| R | Reset player, camera and route completion |
| Escape | Release mouse; movement input is suspended, but gravity continues |
| Click Game view | Recapture controls |

Falling below the island resets the player automatically. Losing application focus releases the mouse; returning does not silently recapture it.

## Scope

This is a primitive blockout, not an art integration milestone. CP01, CP02 and CP03 assets are not loaded or referenced. SampleScene, the original input-actions asset, package versions, render-pipeline assets and build settings are not edited. No additional packages are required. The scene is intentionally **not** added to the build list.

- `Runtime/M01Input.cs`: private runtime clone of the existing Player map, keyboard/mouse bindings, cursor ownership and scene-local reset/zoom actions.
- `Runtime/M01PlayerController.cs`: CharacterController movement, acceleration, deceleration, smooth facing, buffered jump, coyote time, gravity, grounding, ceiling collision and recovery.
- `Runtime/M01OrbitCamera.cs`: late follow, damped orbit/pivot, pitch limits, zoom and sphere-swept collision. Collision retracts immediately and recovers smoothly. No camera shake.
- `Runtime/M01Route.cs`: destination bounds check and controls/status overlay.
- `Editor/M01SceneBuilder.cs`: one-time authoring utility. Refuses to overwrite an existing scene or generated material. It is not a runtime level generator.

## Configured movement and level metrics

- Walk: **4.2 m/s**; run: **7 m/s**.
- Jump height: **1.7 m**; gravity: **−24 m/s²**; ideal level-ground airtime: approximately **0.75 s**.
- Jump buffer: **0.12 s**; coyote window: **0.10 s**.
- Controller: **1.8 m** high, **0.35 m** radius, **0.30 m** step, **50°** slope limit.
- Platforms: **4 × 3 m**, **0.7 m** successive rises, **1 m** edge-to-edge gaps.
- Destination terrace: **2.8 m** above the meadow.
- Camera: **6 m** default, **2.5–9 m** user zoom. Obstructions can retract closer than the minimum zoom distance.

These are configured values, not a substitute for recorded play observations. See `Documentation/M01_COMPLETION.md` at the project root for actual validation and limitations.

The player uses the built-in **Ignore Raycast** layer. World solids use Default. Ground and camera queries ignore triggers and the player; the project layer configuration and collision matrix are unchanged. The destination checks bounds explicitly, so no Rigidbody is needed on the kinematic CharacterController.

The right-hand corridor and low ceiling are for camera/wall/head-contact checks. The left-hand low block is a safe jump practice area. R restarts the route; this milestone has no save system or persistence.

**Stop after M01. M02 is not included.**
