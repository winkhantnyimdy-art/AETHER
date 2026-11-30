# AETHER — M01 completion report

**Date:** 2026-11-10 · **Unity:** 6000.0.23f1 (URP 17.0.3, Input System 1.11.1) · **Scene:** `Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity`

M01 delivers the first playable foundation: third-person camera-relative movement (walk/run), jumping with gravity and grounded recovery, a damped orbit camera with zoom and collision handling, a test island with a marked golden route from start pad to beacon, and a controls/status overlay. Scope is a primitive blockout — CP01/CP02/CP03 art is not referenced.

All gameplay results below were produced by driving the live editor in Play Mode through the real Input System (temporary synthetic keyboard/mouse devices queued through public Input System APIs, native devices disabled during each run and re-enabled afterwards). No result is inferred from code alone.

## What was built

| File | Role |
| --- | --- |
| `Assets/AETHER/M01/Runtime/M01Input.cs` | Private runtime clone of the existing `Player` action map (Keyboard&Mouse mask only), cursor capture/Escape handling, R reset, wheel zoom. Project-wide actions are never modified. |
| `Assets/AETHER/M01/Runtime/M01PlayerController.cs` | CharacterController movement: 4.2/7 m/s walk/run, 30/38 m/s² ground accel/decel, 16 m/s² air accel, 1.7 m jump, −24 m/s² gravity, coyote 0.10 s, jump buffer 0.12 s, substepped `Move`, step offset disabled airborne, fall reset below y = −12. |
| `Assets/AETHER/M01/Runtime/M01OrbitCamera.cs` | LateUpdate follow, damped yaw/pitch (−20°…70°), 2.5–9 m wheel zoom, sphere-swept obstruction: immediate inward retraction, damped outward recovery, near-plane-aware probe radius, focus-lag sweep. No shake. |
| `Assets/AETHER/M01/Runtime/M01Route.cs` | Destination bounds check (no Rigidbody needed) and the on-screen objective/controls/telemetry overlay. |
| `Assets/AETHER/M01/Editor/M01SceneBuilder.cs` | One-time authoring utility. Refuses to overwrite an existing scene or material; does not touch build settings. |
| `Assets/AETHER/M01/README.md` | How to play, controls, configured metrics, scope and layer notes. |

Evidence: `Logs/M01/` (gitignored, local) — `preservation-before/after.json`, `baseline-compile.log`, `create-scene.log`, `interactive-editor.log`, `play-observations.log`, screenshots `01`–`05`.

## Validation actually performed

**Compilation** — Two headless `Unity.com -batchmode` runs (baseline compile, then scene creation) completed with no C# errors. The live editor recompiled the final script state cleanly; the Unity console reported **0 errors** after the last reload. (The project-wide GUID checker still reports the same 3 pre-existing missing-script references that existed before M01 — see caveats.)

**Locomotion (controlled runs, spawn → +Z):**

| Check | Result |
| --- | --- |
| Walk 1.0 s | end z −2.842 from −7.000; maxSpeed exactly **4.200**; stopped at 0.000 |
| Run 1.0 s | maxSpeed exactly **7.000**; clean stop |
| Diagonal | ended (2.949, −4.051) from (0, −7) — input normalized, no faster diagonal |
| Space held 1.2 s | exactly **1 takeoff** (buffer works, no double jump); apex y 1.780 from 0.080 = **1.7 m rise**; landed grounded |

**Golden route (full traversal, no teleports):** 4 jumps, 4 landings on the logged platform tops (0.735 → 1.435 → 2.135 → 2.835), destination reached in **6.28 s**, overlay confirmed "Destination reached!", screenshot `03-route-complete.png`. A first attempt was interrupted by an editor focus change and timed out on platform 1; it is retained in the log and **not** counted as a pass.

**Camera and collisions (13 live phases; every phase also sampled a 0.25 m sphere at the camera position — 0 overlaps in all 13):**

| Check | Observed |
| --- | --- |
| Mouse orbit | 750 px delta → yaw 89.99° (0.12°/px), pitch damped to 22° |
| Camera-relative movement | after 90° orbit, held W moved +X to (1.225, −7.000) |
| Wheel zoom | 120 notch → requested 6.084→4.644; −240 → 7.524 (smoothed, per-frame damping confirmed) |
| Solid wall | blocked at x 9.315 against the corridor outer wall (predicted 9.35 with radius) |
| Wall slide | W+D pressed into wall: x held at 9.325, slid along −Z to −1.457 |
| Camera obstruction | corridor retracted actual distance **7.524 → 1.741** |
| Camera recovery | back in open ground: recovered to **7.524/7.524**, no residual pull-in |
| Ceiling contact | jump under 2.55 m ceiling capped apex rise to **0.68 m** (vs 1.7 m open) |
| Fall recovery | placed below y −12 → auto-respawned grounded at start |
| R reset | moved from (3, −7) back to spawn (0, −7), route state cleared |
| Pitch clamps | ±10 000 px deltas clamped exactly to **−20°** / **70°** |

Screenshot `04-camera-collision.png` shows the retracted-corridor state; `05-meadow-after-fix.png` is the post-fix render from the main camera.

## Issues found and fixed during M01

1. **Coplanar z-fighting** — the island rock top and meadow top were both y = 0, producing visible flicker. Rock lowered to center y = −1.5 (top −0.2) in the builder **and** in the saved scene (edited in Play-Mode-free Edit Mode, scene saved); post-fix render is clean.
2. **`OpenAndPlay` guard** — it now opens the M01 scene itself and refuses to enter Play Mode if the active scene is not the M01 scene (previously a canceled save dialog could play whatever scene was open).

## Not performed / out of scope

- No standalone build; no gamepad/touch support (bindings are deliberately masked to Keyboard&Mouse).
- No low/high frame-rate soak, subjective feel tuning across machines, or exhaustive adversarial collision/camera sweep; wheel zoom was exercised mid-range but not held at the 2.5/9 m clamp ends (pitch clamps were).
- No persistent automated test suite; validation drivers were transient editor commands, with results logged to `play-observations.log`.

## Environment caveats (pre-existing or external — not M01 defects)

- `check_unity_project.py` reports 3 **pre-existing** missing-script GUIDs in `Assets/Settings/DefaultVolumeProfile.asset` (×2) and `Assets/Settings/Mobile_Renderer.asset` (×1). Untouched; M01 adds zero checker errors or warnings.
- Preservation audit: all 154 baseline files verified unchanged **except 10 CP03 files under `SourceArt/`** that changed concurrently from outside M01 (CP03 work in progress). M01 wrote nothing under `SourceArt/`; SampleScene, the input-actions asset, packages, project settings and the root `.blend` are hash-identical.
- Unity Version Control (Plastic) metadata `.plastic/plastic.changes` / `.plastic.wktree` changed when the editor opened; not reverted.
- `ProjectSettings/SceneTemplateSettings.json` was generated by Unity during scene creation and has been removed to restore the pre-session ProjectSettings (Unity regenerates it if needed).
- The editor log contains unrelated Unity AI service (`NoSubscription`) and licensing-client noise; M01 gameplay code produced no console errors.

## Constraint compliance

SampleScene preserved · CP/Blender assets untouched · no package installs · no build-settings or unrelated project-settings changes · no commits made · **M01 only — M02 has not been started.**
