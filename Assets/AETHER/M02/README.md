# AETHER M02 — Sunset Isle

Work-in-progress milestone scene: `Scenes/M02_SunsetIsle.unity`.

## Play

Open the scene in Unity **6000.0.23f1**, press Play, and click the Game view.

- **WASD**: camera-relative walk; **Shift**: run; **Space**: jump.
- **Mouse**: orbit; **wheel**: zoom; **Escape**: release cursor; click to resume.
- **R**: return to the start and reset the destination objective.
- Follow gold trail markers across the rope bridge to the shrine courtyard.
- Teal trails lead to the explorer camp, woodland lookout and western gorge.
- The player remains the M01 placeholder. The unrigged Young Explorer is not imported.

M02 references the existing M01 input, character controller and orbit camera without changing them. Discoveries persist during the current play session, including after R; there is no save system.

## Authoring

The one-time builder is `Aether.M02.Editor.M02SceneBuilder.BuildEverything` (batch entry point). It builds the M02-only materials and prefabs, then creates the scene. Scene creation refuses an existing scene. Do not delete or regenerate an authored scene to tune it; make scoped edits in the editor.

The Blender export script is `Tools/M02/export_assets.py`. It opens approved source files read-only, copies evaluated meshes in memory, normalizes their pivots, exports FBX, and never saves a source `.blend`. `Tools/M02/make_unity_manifest.py` converts export metadata to JsonUtility-compatible data. Scene placements raycast the imported **island collider only**, avoiding accidental placement on roofs, branches or previously placed props.

Generated asset folders are isolated under M02. Materials use URP Lit; CP03 procedural Mix colors are represented by flat midpoint colors rather than baked textures. Terrain and load-bearing architectural colliders preserve walkable openings and surfaces; vegetation uses trunk proxies or no collision. Distant scenery is not playable.

## Live observation driver

`Aether.M02.Editor.M02PlayDriver.RunSession` launches the M02 scene in the interactive editor. It is **opt-in** and inactive during normal play. It reads command batches from `Logs/M02/inbox/*.json` and records `Logs/M02/play-observations.log`, screenshots and scene audits.

Commands use a `commands` array. Supported operations: `focus`, `wait`, `hold`, `goto`, `look`, `zoom`, `sample`, `screenshot`, `audit`, `respawn`, `teleport`, `switchM01`, `switchM02`, `exit`. `goto` steers through synthetic keyboard events and the real gameplay actions; it never modifies the player transform. `teleport` is explicitly logged as an isolated probe and is not evidence of route traversal. Native keyboard/mouse devices are restored on exit or reload. Focus interruptions are recorded through the gameplay-active flag rather than bypassed.

Validation status and any remaining limitations belong in `Documentation/M02_COMPLETION.md`, once the live checks have finished. No standalone build or M03 work is implied.
