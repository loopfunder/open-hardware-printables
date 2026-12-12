# Open Hardware Printables

Parametric 3D-printable open hardware parts built deterministically in Blender 5.3.0 with watertight binary `.stl`, `.glb`, `.gltf`, and `.usdz` exports.

- **Live workbench:** <https://loopfunder.github.io/open-hardware-printables/>
- **Catalogue JSON (CORS `*`):** <https://loopfunder.github.io/open-hardware-printables/catalog.json>
- **Reuse guide:** <https://loopfunder.github.io/open-hardware-printables/use.txt>
- **Help Build desk:** <https://loopfunder.com/help-build/open-hardware-printables>

[**From model to slice**](docs/CRAFT.md) shows three details to check before sharing a printable model.

## Part Families

1. **Parametric Drone Frames (`p001`–`p004`):** 5-inch quadcopter main bottom plate (`30.5×30.5` & `20×20` M3 FC stacks), top camera plate, `16×16` M3 motor arm strut, and 19 mm FPV micro camera cage mount.
2. **Modular Desk Organizers (`p005`–`p008`):** Gridfinity-compatible `2×1` utility bin and `2×2` divided parts bin (42 mm pitch + 6 mm magnet sockets), angled 18° USB-C/SD card desk caddy, and dual-slot vertical laptop/tablet stand.
3. **Synth & Audio Cases (`p009`–`p012`):** Doepfer 3U 12HP Eurorack control faceplate (`60.6×128.5` mm), 15° angled desktop micro-synth enclosure shell with rear I/O ports, 28-flute knurled 6 mm D-shaft rotary encoder knob, and 12-slot Eurorack patch cable comb holder.
4. **Robotics Brackets (`p013`–`p016`):** NEMA-17 stepper motor L-bracket mount (`31×31` mm M3 pattern + M5 slots), 2020 aluminum extrusion corner gusset with T-slot alignment keys, MG996R standard servo pan U-bracket, and modular snap-fit cable drag-chain link.

## Verification & Local Build

Each `parts/<id>/` bundle contains only `build.py`, `part.gltf` and `part.json`, up to 8 MiB combined. Define `build_part()` at the top level of the script (64 KiB maximum). The Blender runner calls only `build_part()`, even though the static check also recognizes `build()`. Use a single-line title of 3–100 characters, `"licence": "CC0-1.0"` and `"attested_original": true` in the metadata. Keep STL and other exports outside the slot.

```bash
# Static safety + bundle check
node tools/desk-check/local.mjs parts/p001

# Rebuild part.gltf deterministically in Blender 5.3.0
blender -b --factory-startup -noaudio --python tools/build_part.py -- parts/p001 --out /tmp/p001.gltf

# Export & verify watertight binary STL in millimetres (non_manifold_edges == 0)
blender -b --factory-startup -noaudio --python tools/remix/export_stl.py -- parts/p001/part.gltf /tmp/p001.stl

# Build all formats (GLB, USDZ, watertight STL) + release archive
npm run formats
npm run release
```

## Licence

- **3D parts, STL/GLB/USDZ/glTF exports, and `build.py` CAD scripts:** `CC0-1.0` public domain (`LICENSE-ASSETS`).
- **Repository tooling and site code:** `Apache-2.0` (`LICENSE`).
