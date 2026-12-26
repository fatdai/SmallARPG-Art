# C2 / Stage 3B — enemies and visible player armor

Original actual low-poly 3D production candidates following the approved stylized fantasy concept: hooded ivory skull and torn ochre cloth; heavy faceted granite guardian with bronze/gold rims and teal core; enlarged crowned elite with distinct shoulder spikes and independently visible phase-two rune geometry. All previews are actual Blender skinned meshes/Action poses, not concept image substitutions. Preview exposure is lifted for inspection; runtime texture files are unchanged.

![Actual meshes, boss phase 2 and C1 armor previews](Preview/C2_Overview.png)

## Models and clips

| Stable ID | Asset | Height / triangle count |
|---|---|---:|
| chr.enemy.undead01 | Hooded skeletal sentinel | 1.85m / 2,620 |
| chr.enemy.stone_guardian01 | Granite guardian | 2.05m / 3,480 |
| chr.boss.stone_guardian_elite01 | Crowned elite guardian | 2.50m / 4,020 |
| eq.armor.leather01 | Separate C1 player-compatible skinned leather torso overlay | 632 |
| eq.armor.bronze01 | Separate C1 player-compatible skinned bronze torso + right shoulder overlay | 844 |

- Original 512×512 shared atlas, MAT_C2_CharacterAtlas, padded UV swatches; no external asset dependencies.
- FBX 7.4, metric root at feet, intended Unity +Z forward and Y-up, same axis conversion as successfully imported C1. Named 25-bone Generic skeleton, separate WeaponSocket_R / HeadSocket / BackSocket under the same parent bones. Do not apply negative root scale.
- Each ordinary enemy has 5 clips Idle / Move / Attack / Hit / Death. Boss has same 5 and Telegraph / HeavyAttack / PhaseChange. All 18 real FBXs contain rig + one genuine bind skin; import only AnimationClip, not duplicate body. Actual FBX take = Scene; source Action name in sourceAction. No Root Motion. Authoritative combat/phase timing stays in gameplay code, impact hints in manifest are presentation only.
- Every C2 clip uses actual posed mesh minimum-floor evaluation and changes only Hips translation to keep the mesh grounded. Rig Root stays unchanged. Stone enemies intentionally have wider visual silhouettes (measured Idle/Move widths 1.541m guardian, 1.762m boss), so gameplay collision/footprint must remain data-driven, not inferred from mesh bounds.
- Boss phase-2 mesh `Boss_PhaseRunes` is independently skinned and separate from normal runes; default visible state at runtime should be **false**, true only when authoritative phase 2 entered. The mesh/material is decorative, not gameplay logic. Current turquoise rune shader uses atlas colors; emissive rendering can be set on the program-side phase material if desired.

## Player armor contract

Armor FBX is a standalone **overlay skin**, with complete reference rig only to retain bind pose. It must not spawn an extra animator, root, or avatar. Import the skinned mesh then remap rootBone / each bones[] entry by exact bone name onto the actual C1 hero rig. Root local translation and rotation zero, scale one. Both armor bind skeletons were independently compared against the actual pinned C1 adventurer baseline FBX and all 25 rest bone matrices matched **exactly** in Blender reimport. Actual preview renders mounted each overlay against the pinned C1 hero and real C1 Idle action. Keep original C1 body/tunic/armor; disable the previous overlay when equipping the other in exclusive slot Armor. C3 icon lookup IDs are the same equipment IDs. Accessories and undead spear are separate equipment pack; no duplicate generation here.

## Validation and provenance

`Manifest/c2_characters.json`: exact IDs, file/model and clip SHA256, texture SHA256, ordered bone names, sockets, root, parts, bounds, armor binding and phase fields. `Manifest/c2_validation.json` independently reimports the actual **5 assets + 18 clips** in Blender 4.3.2. PASS: correct rest dimensions/counts, explicit triangles, UVs/material, 1–4 normalized skin influences, exact model-v-clip bone rest data, genuine imported action deforms baseline skin, actual take/duration/loop closure, unchanged Root, posed ground contact (observed max floor error <0.000001m across sample frames), expected visual width/depth, socket axis alignment, independent phase mesh, and exact pinned C1 armor bone-rest match.

This is not a claim that C2 Unity CI already passed. Unity Generic Avatar / collection of clips / sockets / overlays / phase visibility / game-collision and real-play presentation must be verified by the formal program-side import and PlayMode gates. The original C1 actual Unity success establishes the protocol, not C2 acceptance.

All model geometry, materials, texture generation, animation actions, source code and scene renders are original project work. Standalone editable `Source/Blender/Stage23_C2.blend` contains packed texture and kept Actions. Actual linked C1 baseline used for overlay verification/render comes from the pinned Stage23 export; no C1 files modified.

## Reproduction

```sh
blender -b -t 4 --python-exit-code 9 --python Source/Blender/build_c2.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/verify_c2.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/render_c2.py
python Source/Blender/compose_c2_preview.py
```

Requires Blender 4.3.2, Python/Pillow for the compact rendered board, and the local sibling Stage23 (C1) pinned baseline and Idle FBX for overlay comparison. No paid APIs or external downloads.
