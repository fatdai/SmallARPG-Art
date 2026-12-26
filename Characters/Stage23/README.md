# C1 / Stage 3A character art sample

These are original production-candidate game models, not AI concept images. Design follows the approved visual direction: low-poly stylized medieval fantasy, deep teal tunic, copper shoulder armor, leather accessories, steel blade, green pointed-ear goblin. The source models are intentionally compact and geometric at target game-camera size; the concept image is a style reference, not a promise of photorealism or a traced mesh. The preview board shows the actual skinned source meshes and real animated poses under neutral studio light (preview exposure lifted for inspection). The runtime texture files are unchanged.

![Actual source mesh and animation overview](Preview/C1_Overview.png)

## Exported assets

| Stable ID | Contents | Triangles |
|---|---|---:|
| chr.player.adventurer01 | 1.75m adventurer, skinned body/cloth/armor, 25-bone rig | 4840 |
| chr.enemy.goblin01 | 1.24m goblin, skinned body/cloth/armor, 25-bone rig | 2620 |
| eq.weapon.iron_sword01 | Original separate sword; grip-centered pivot | 588 |
| eq.weapon.rust_cleaver01 | Original separate cleaver; grip-centered pivot | 684 |

- Shared original 512×512 BaseColor atlas, named `MAT_C1_CharacterAtlas`, UVs with per-swatch padded tiles. No marketplace or copyrighted model/texture dependency.
- Metric Blender Z-up/+Y-front source; proven MapKit01 FBX export setting `axis_forward=-Z,axis_up=Y`. Unity target Y-up/+Z front. No non-unit object scales or runtime negative-scale axis compensation. Root origin at feet.
- Each main FBX includes genuine skinned parts, named humanoid-like bone hierarchy, T-pose bind pose, `Root`, and child sockets `WeaponSocket_R`, `HeadSocket`, `BackSocket`. `WeaponSocket_R` is parented to `RightHand`. Weapon FBX origin is handle center, blade runs local Unity +Y. Mount using the intended aligned socket axis and independently verify orientation under real Unity; use a local rotation only if desired for a more down-diagonal idle blade. Weapon geometry is not welded into characters.
- For first import, use a **Generic** Avatar with Root Motion **off**, or explicitly verify a valid Humanoid Avatar before retargeting. Do not treat the bone names alone as proof of a valid Humanoid mapping. Monster and player clips are separate; no claim of cross-rig retargeting.
- 13 independently exported animation FBXs, each with matching named rig and one skin mesh to preserve explicit FBX bind pose. **Extract only the AnimationClip / reuse the baseline model Avatar**; never instantiate the animation FBX body mesh beside the real character. Actual FBX take name is `Scene`, file path identifies clip; manifest gives desired public `name` and editable Blender `sourceAction`. Original actions retained in source.
- Animation timing at 30fps, 1-based source frame range; imported frames may be shifted by Blender but durations match. In-place Root motion, Idle/Move loop closure, authored hit hints are presentation metadata, not authoritative damage timing.

## Verification and limitations

`Manifest/c1_characters.json` describes exact filenames, source, IDs, asset/texture hashes, bone/sockets, clip duration/loop and impact hint. `Manifest/c1_validation.json` records a genuine independent Blender 4.3.2 FBX reimport pass: actual triangle counts, UV bounds, metric dimensions, skin weights normalized (1–4 bones / vertex), all 25 named bones and socket hierarchy, exact source model/clip rest skeleton, real animation clip duration, root unchanged, genuine baseline skin deformation, loop closure and pose extents. For the adventurer only, Blender FBX importer infers a connected Root→Hips bone (Root tail guessed from Hips head), hiding the authentic Hips translation in the Blender evaluator. The source has Hips unconnected; verification restores only that inferred bit, asserts all rest matrices unchanged, then samples the actual imported translation curves. Unity's Transform hierarchy has no Blender connected-bone lock. The repaired Move/Death/Respawn Actions use evaluated mesh floor correction via Hips translations, never Root translation. Real Unity import/grounding/Avatar/clip and socket presentation must still pass CI S3-A before C2.

Actual preview review detected and repaired both boot-to-foot visual seams (extended shaft ring with blended Foot/LowerLeg weights) and the goblin pointed-ear attachment roots. The corrected meshes preserve the same rest rig, polygon counts, stable IDs and authored animation curves; the complete independent FBX check was rerun afterward.

No final game integration or actual GPU playtest claim. Asset selection, cast timing and hit logic remain program responsibilities. Character style is first genuine low-poly sample; inspect at game camera and improve shading/texture/pose in iterative art polish if needed.

## Source / reproducibility

Python source scripts create original geometry, skin weights, palette and Atlas, actions, FBXs, reference render, and verification. `Stage23_C1.blend` is editable source, packed atlas, and retained Actions. Source construction sets a deterministic style and metric scale. `repair_grounded_clips.py` is an optional corrective script for existing source (the final `build_characters.py` also incorporates the same grounding and shorter stride). `repair_joint_seams.py` documents the scoped visual seam correction; the final build script includes the same source topology correction. Files in `Export` and `Manifest` are the frozen delivery candidates.

```sh
blender -b -t 4 --python-exit-code 9 --python Source/Blender/build_characters.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/verify_c1.py
blender -b -t 4 --python-exit-code 9 --python Source/Blender/render_c1.py
python Source/Blender/compose_c1_preview.py
```

Asset production uses no external downloads or paid APIs.
