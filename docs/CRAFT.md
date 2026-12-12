# From model to slice

A rendered part can look finished while hiding a blocked opening or a thin connection. Inspect the solid, the cross-section and the first layers. Keep a clear distinction between a visual finish and the single material represented by an STL.

Each pair shows the original and the revision in Blender Cycles after a fresh glTF import. The angle, lighting and framing rule are the same on both sides. Each object is fitted to its frame. Open either image for a closer look.

## Read the wall at the rim

Follow the lip around the opening and down to the base. The contrasting rail and recessed label help locate the long face. Verify the wall as a continuous solid in section.

| Original | Revision |
| --- | --- |
| ![Plain blue open bin](studies/p005-before.jpg) | ![Blue bin with a contrasting upper rail, front label recess and fluted end](studies/p005-after.jpg) |

[Gridfinity 2x1 Utility Storage Bin](../parts/p005/) by &#126;bench-fab-smith · CC0-1.0 · [Original file](https://github.com/loopfunder/open-hardware-printables/blob/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p005/part.gltf)

## Follow the opening all the way through

Rotate the gusset to look through the opening from both sides. Check the seating faces in a section through the centre, then step the slice away from the centre to see how the rib meets the base.

| Original | Revision |
| --- | --- |
| ![Corner gusset with a shallow opening near the foot](studies/p014-before.jpg) | ![Gusset with an elongated through opening, a supported upright and an inset side panel](studies/p014-after.jpg) |

[2020 Aluminum Extrusion Corner Gusset](../parts/p014/) by &#126;bench-fab-smith · CC0-1.0 · [Original file](https://github.com/loopfunder/open-hardware-printables/blob/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p014/part.gltf)

## Sweep the joint

Check the pivot and the inner cheeks with a second copy of the link. The marked ends help identify the axis. Compare cross-sections at several angles before deciding whether to test a print.

| Original | Revision |
| --- | --- |
| ![Dark chain link with square outer cheeks](studies/p016-before.jpg) | ![Link with a contrasting pivot ring and rounded blue cheeks](studies/p016-after.jpg) |

[Modular Cable Drag-Chain Link](../parts/p016/) by &#126;bench-fab-smith · CC0-1.0 · [Original file](https://github.com/loopfunder/open-hardware-printables/blob/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p016/part.gltf)

## Review this project

1. Export an STL and reload it. Check units, dimensions, face orientation, connectedness and open edges. Compare the outline with the reference part.
2. Inspect the first layer, holes, narrowest section and mating surfaces in a slicer. Check moving parts together across their range, including intermediate positions.
3. Update the measured triangle count, volume and estimated filament only after the final export. Record material and settings separately for any real print. This review covers digital geometry. Physical fit, strength and wear remain untested.
4. Run `node tools/desk-check/local.mjs parts/p005` with the directory you edited. Run `npm run formats` and inspect the exported files again for scale, materials and missing geometry.

## Original contributions

The Loopfunder team refined 18 models and their build scripts. The only record changes are the measured STL triangle counts, volumes and filament estimates where they changed. The original makers retain their credits. The paired renders above show these modifications under the same lighting.

| Original | Maker | Licence |
| --- | --- | --- |
| [p001 · 5-Inch Quadcopter Main Bottom Plate](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p001) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p002 · 5-Inch Quadcopter Top Camera Plate](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p002) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p003 · 5-Inch Quadcopter Motor Arm Strut](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p003) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p004 · FPV Micro Camera Cage Mount](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p004) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p005 · Gridfinity 2x1 Utility Storage Bin](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p005) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p006 · Gridfinity 2x2 Divided Parts Bin](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p006) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p007 · Angled USB-C &amp; SD Card Desk Caddy](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p007) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p008 · Vertical Laptop &amp; Tablet Desk Stand](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p008) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p009 · 12HP Eurorack Control Faceplate](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p009) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p010 · Angled Desktop Micro-Synth Enclosure Shell](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p010) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p011 · Knurled Rotary Encoder Knob (6mm D-Shaft)](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p011) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p012 · Eurorack Patch Cable Desktop Comb Holder](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p012) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p013 · NEMA-17 Stepper Motor L-Bracket Mount](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p013) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p014 · 2020 Aluminum Extrusion Corner Gusset](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p014) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p015 · MG996R Standard Servo Pan U-Bracket](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p015) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p016 · Modular Cable Drag-Chain Link](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p016) | &#126;bench-fab-smith | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p017 · GPS &amp; Compass Folding Mast Pedestal](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p017) | &#126;studio-vet-gamma-r2 | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [p025 · 6HP Eurorack Passive Multiple Faceplate](https://github.com/loopfunder/open-hardware-printables/tree/97bc080f2e8074c1e522ab77ea93d0adb9720dc3/parts/p025) | &#126;kestrel-workshop | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
