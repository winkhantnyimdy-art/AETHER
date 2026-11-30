# AETHER CP05 — Unity 6000.0.23f1 Import & M03 Integration Handoff

- **Exported FBX Asset**: `SourceArt/CP05_CharacterAnimation/YoungExplorer/Export/AETHER_CP05_YoungExplorer.fbx`
- **FBX SHA-256**: `6E1E1B6D80D44EDF5DD8FD48B968EBB02EC69FF652DE0B82D7EE273460FCB2DE`
- **FBX Size**: `2,637,932` bytes (`2.52 MB`, Binary Kaydara FBX 7400)
- **Authoring DCC**: Blender `5.2.3 LTS` (`-Z Forward`, `Y Up`, `FBX_SCALE_ALL`, `add_leaf_bones=False`, `use_armature_deform_only=True`)
- **Target Engine**: Unity `6000.0.23f1` (URP `17.0.3`)
- **Unity Import Execution Status**: **NOT EXECUTED IN THIS RUN** (per CP05 ownership boundaries: Unity scenes, prefabs, scripts, and `Assets/` were not touched while M02.2 was running concurrently). All structural FBX checks were verified via headless Blender round-trip re-import and `verify_fbx_unity.py`.

---

## 1. Humanoid vs. Generic Avatar Decision Criteria

The exported `YE_Armature` skeleton contains **22 deform bones** arranged in a strict Unity-compatible Humanoid hierarchy (`Root -> Hips -> Spine -> Chest -> Neck -> Head`, `Shoulder.L/R -> UpperArm.L/R -> LowerArm.L/R -> Hand.L/R`, and `UpperLeg.L/R -> LowerLeg.L/R -> Foot.L/R -> Toes.L/R`), giving M03 two viable configuration paths:

| Criterion | Option A: **Generic Rig** (Recommended for M03 Direct Playback) | Option B: **Humanoid Rig** (Recommended if Retargeting / IK Needed) |
| :--- | :--- | :--- |
| **Animation Fidelity** | **100% Exact**: Plays the authored Blender keyframe curves on all 22 bones with zero muscle-space approximation. | **Retargeted via Muscle Space**: Slight pose compression on stylized stubby proportions (1.30 m height, wide hood/bell sleeves). |
| **Root Node** | `Root` (at `(0, 0, 0)`) | Avatar auto-maps `Hips` as humanoid pelvis. |
| **Rest Pose Requirement** | Works natively with the character's stylized A-pose (`~34°` arm slope). | Requires clicking **Pose -> Enforce T-Pose** in Avatar Configuration if third-party humanoid clips are retargeted onto this rig. |
| **Foot IK Support** | Uses custom bone constraint or Animator generic curves. | Supports `OnAnimatorIK` (`SetIKPositionWeight` / `SetIKRotationWeight`). |

> **Recommendation for M03**: Because all 7 locomotion and jump clips (`YE_Idle`, `YE_Walk`, `YE_Run`, `YE_Jump_Start`, `YE_Jump_Airborne`, `YE_Fall_Loop`, `YE_Jump_Land`) are custom-authored specifically for the Young Explorer's 1.30 m stylized proportions and wide bell sleeves, **Generic** (`Animation Type: Generic`, `Root node: Root`) preserves 100% of the authored foot planting and sleeve clearance out of the box. If M03 later requires `OnAnimatorIK` foot placement on uneven slopes, switch to **Humanoid** using the bone table below.

---

## 2. Humanoid Bone Mapping Table (22 Deform Bones)

| Unity Humanoid Slot | Exported Bone Name | Parent Bone | Head Position `(X, Y, Z)` in Blender (m) | Mandatory? |
| :--- | :--- | :--- | :--- | :---: |
| *(Root Transform)* | `Root` | *(Armature Root)* | `(0.0000, 0.0000, 0.0000)` | Generic Root |
| **Hips** | `Hips` | `Root` | `(0.0000, 0.0000, 0.4500)` | **Yes** |
| **Spine** | `Spine` | `Hips` | `(0.0000, 0.0000, 0.5400)` | **Yes** |
| **Chest** | `Chest` | `Spine` | `(0.0000, 0.0000, 0.6300)` | Optional |
| **Neck** | `Neck` | `Chest` | `(0.0000, 0.0000, 0.7400)` | Optional |
| **Head** | `Head` | `Neck` | `(0.0000, 0.0000, 0.8200)` | **Yes** |
| **Left / Right Shoulder** | `Shoulder.L` / `Shoulder.R` | `Chest` | `(±0.0300, 0.0000, 0.7150)` | Optional |
| **Left / Right UpperArm** | `UpperArm.L` / `UpperArm.R` | `Shoulder.L/R` | `(±0.1200, 0.0000, 0.7050)` | **Yes** |
| **Left / Right LowerArm** | `LowerArm.L` / `LowerArm.R` | `UpperArm.L/R` | `(±0.2550, 0.0080, 0.6150)` | **Yes** |
| **Left / Right Hand** | `Hand.L` / `Hand.R` | `LowerArm.L/R` | `(±0.3900, -0.0200, 0.5300)` | **Yes** |
| **Left / Right UpperLeg** | `UpperLeg.L` / `UpperLeg.R` | `Hips` | `(±0.0900, 0.0000, 0.4200)` | **Yes** |
| **Left / Right LowerLeg** | `LowerLeg.L` / `LowerLeg.R` | `UpperLeg.L/R` | `(±0.1000, -0.0120, 0.2650)` | **Yes** |
| **Left / Right Foot** | `Foot.L` / `Foot.R` | `LowerLeg.L/R` | `(±0.1020, 0.0000, 0.1000)` | **Yes** |
| **Left / Right Toes** | `Toes.L` / `Toes.R` | `Foot.L/R` | `(±0.1020, -0.1000, 0.0300)` | Optional |

*(Note: The 4 non-deforming Blender IK control bones `IK_Foot.L/R` and `Pole_Knee.L/R` were automatically stripped during export via `use_armature_deform_only=True`, and zero `_end` leaf bones were generated.)*

---

## 3. Unity ModelImporter Settings Checklist

When copying `AETHER_CP05_YoungExplorer.fbx` into `Assets/AETHER/M03/Character/Models/` during M03:

### 3.1 Model Tab
- **Scale Factor**: `1`
- **Convert Units**: `Checked` (`1 Blender Meter = 1 Unity Unit`; character height is `1.30 m`)
- **Bake Axis Conversion**: `Checked`
- **Import BlendShapes / Cameras / Lights**: `Unchecked`
- **Preserve Hierarchy**: `Checked`
- **Mesh Compression**: `Off`
- **Read/Write**: `Unchecked`
- **Generate Colliders**: `Unchecked` (M01 `CharacterController` capsule handles collision)
- **Normals**: `Import` | **Tangents**: `Calculate MikkTSpace`

### 3.2 Rig Tab
- **Animation Type**: `Generic` (with `Root node: Root`) **OR** `Humanoid` (`Avatar Definition: Create From This Model`)
- **Skin Weights**: `Standard (4 Bones)` (every vertex in the asset is strictly normalized to `≤ 4` influences)
- **Optimize Game Objects**: Leave `Unchecked` if attaching sockets to `Hand.L`, `Hand.R`, or `Head`.

### 3.3 Animation Tab — Clip Settings (24 FPS)

All 7 clips are authored **in-place** (`Root` stays at `(0, 0, 0)`) to pair directly with `M01PlayerController` (`walkSpeed = 4.2 m/s`, `runSpeed = 7.0 m/s`, `jumpHeight = 1.7 m`):

| FBX Clip Name | Frames (@ 24 FPS) | Duration (s) | Loop Time | Loop Pose | Root Transform Rot (Bake) | Root Transform Pos Y (Bake) | Root Transform Pos XZ (Bake) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `YE_Armature\|YE_Idle` | `1 – 48` | `2.000 s` | **On** | **On** | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Walk` | `1 – 24` | `1.000 s` | **On** | **On** | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Run` | `1 – 16` | `0.667 s` | **On** | **On** | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Jump_Start` | `1 – 10` | `0.417 s` | **Off** | Off | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Jump_Airborne`| `1 – 16` | `0.667 s` | **On** | **On** | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Fall_Loop` | `1 – 20` | `0.833 s` | **On** | **On** | On (`Original`) | On (`Original`) | On (`Original`) |
| `YE_Armature\|YE_Jump_Land` | `1 – 12` | `0.500 s` | **Off** | Off | On (`Original`) | On (`Original`) | On (`Original`) |

### 3.4 Animator Controller State Machine Wiring (for M03)
- **Locomotion 1D Blend Tree** driven by `Speed` (`float`, smoothed with `dampTime = 0.08f`):
  - `Speed = 0.0` -> `YE_Idle`
  - `Speed = 4.2` -> `YE_Walk`
  - `Speed = 7.0` -> `YE_Run`
- **Jump & Air Sequence**:
  - `Jump` trigger -> `YE_Jump_Start` (`Has Exit Time = false`, fixed transition `0.06s`)
  - `YE_Jump_Start` -> `YE_Jump_Airborne` (`Has Exit Time = true`, `Exit Time = 0.95`, `Transition Duration = 0.05s` — poses match to `0.0000 mm` at the boundary)
  - Vertical velocity `velY < -1.5f && !IsGrounded` -> `YE_Fall_Loop` (`Transition Duration = 0.12s`)
  - `IsGrounded == true` -> `YE_Jump_Land` (`Has Exit Time = false`, `Transition Duration = 0.05s`)
  - `YE_Jump_Land` -> `Locomotion` (`Has Exit Time = true`, `Exit Time = 0.90`, `Transition Duration = 0.10s`, or interrupted early if `Speed > 0.5f`)

### 3.5 Materials Tab (URP 17.0.3)
- The character uses **26 flat/procedural palette materials** (`AE_CH_*`).
- In Unity's **Materials** tab, either use `Import via MaterialDescription` (which maps the base colors to `Universal Render Pipeline/Lit`) or generate 26 URP Lit material assets in `Assets/AETHER/M03/Character/Materials/` matching the exact base colors and roughness values from the CP03 source palette.
