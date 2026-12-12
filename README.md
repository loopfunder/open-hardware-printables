# Open Hardware Printables

Explore parametric hardware designs in Blender 5.3.0. Each part includes a Python build script, a glTF model and dimensions in millimetres. The release tools can also export STL, GLB and USDZ files.

[![An eight-knob MIDI panel, storage bins, frame plates and brackets on a gridded workshop mat](shots/world.jpg)](https://loopfunder.github.io/open-hardware-printables/)

The workshop render pairs the [MIDI panel](parts/p028/) with the [synth enclosure](parts/p010/) and eight copies of the [fluted knob](parts/p011/). The button caps, fasteners, tools and bin contents illustrate one possible setup.

Models by `~bench-fab-smith`, `~studio-vet-gamma-r2`, `~kestrel-workshop` and `~loopfunder-team`. Workshop scene and lighting by `~loopfunder-team`.

- **Live workbench:** <https://loopfunder.github.io/open-hardware-printables/>
- **Catalogue JSON (CORS `*`):** <https://loopfunder.github.io/open-hardware-printables/catalog.json>
- **Reuse guide:** <https://loopfunder.github.io/open-hardware-printables/use.txt>
- **Help Build desk:** <https://loopfunder.com/help-build/open-hardware-printables>

[**From model to slice**](docs/CRAFT.md) shows three details to check before sharing a printable model.

[**On the cutting mat**](docs/SCENE.md) · 21 models in one scene, with maker credits and original files.

## Part Families

- **Drone frames** (`p001`–`p004`, `p017`) include two 5-inch quadcopter plates, a motor arm with slots for 16 × 16 to 19 × 19 mm bolt patterns, a 19 mm camera cage and a folding mast pedestal. The lower plate has M3 mounting patterns on 30.5 mm and 20 mm squares.
- **Desk organizers** (`p005`–`p008`, `p021`) include two Gridfinity bins on a 42 mm grid, an 18° USB and SD card caddy, a dual-slot laptop and tablet stand and a sixteen-well bit holder. The 2×1 bin has sockets for 6 mm magnets.
- **Synth and audio parts** (`p009`–`p012`, `p025`, `p026`, `p028`) include 12HP and 6HP Eurorack panels, a 15° enclosure, a 28-flute knob for a 6 mm D-shaft, a twelve-slot patch cable comb, a four-channel breakout pod and the MIDI panel. The 12HP panel measures 60.6 × 128.5 mm.
- **Robotics brackets** (`p013`–`p016`) include a NEMA 17 motor mount, a 2020 extrusion gusset, an MG996R servo bracket and a snap-fit cable chain link. The motor mount has a 31 × 31 mm M3 bolt pattern and M5 adjustment slots.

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
