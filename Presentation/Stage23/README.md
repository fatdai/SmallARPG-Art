# SmallARPG · Stage 2/3 presentation media
Original display/feedback assets for the approved warm copper, aged leather and
teal low-poly dark-fantasy style. This is a standalone art package; a real Unity
importer/play test remains necessary.

- `Export/Icons`: 11 centered 256×256 RGBA sprites. Six equipment icons
  (two weapons, two armors, two accessories), Q/E skills, gold, experience, and
  health potion. Original ImageGen sheet preserved under Source; cut by the
  fixed 4×3 grid, cropped, padded, and cleaned based on the supplied alpha
  to remove the low-opacity grid/presentation haze. No file is a UI mockup.
- `Export/VFX`: four 256×256 neutral-white RGB, transparent alpha masks:
  impact flash, slash arc, whirl swirl, and analytically circular centered boss
  warning. Tint in Unity. Circle centerline is 78% of texture width:
  scale the floor-plane square to `2 * authoritative gameplay radius / 0.78`.
  Do not derive actual combat/damage geometry from the art.
- `Export/Audio`: nine individually generated original, non-musical sound
  effects. 16-bit PCM WAV mono 44.1 kHz; approximately 0.17–0.88 seconds,
  controlled peaks, fades and no clipping. No recordings, samples, music or
  third-party assets. Used in-memory noise synthesis and physical transient
  approximation because the Sound generation tool was unavailable. Set spatial
  blend, mixer routing, voice limits and volumes at playback; do not loop.
- `Manifest/presentation.json`: stable IDs, paths, SHA256 hashes and suggested
  import settings. Skill/pickup IDs and audio IDs are artwork identifiers;
  the game programmer should map to gameplay IDs, not change gameplay data.
- `Manifest/validation.json`: local pixel format/alpha/bounds and PCM checks.
- `Source/build_presentation.py`: deterministic source for extraction, effects,
  audio, verification, and preview; Pillow, NumPy, SciPy. Original icon source
  is `Source/IconAtlas_Original.png`. Reproduce using `python Source/build_presentation.py`.
- `Preview/Presentation_Review.png`: actual exported sprites on dark preview
  plates; plates are not embedded into runtime icons.

## Provenance
All icon artwork is original generated for this project in the approved general
art direction (reference: project-owned concept 04-items-and-skills.png, no
external work). Procedural VFX masks and non-musical audio synthesis are
original project-owned source. No downloaded assets, proprietary presets,
external models or commercial music. Source PNG, generation/extraction script,
and stable manifest are retained so future changes can be traced.
