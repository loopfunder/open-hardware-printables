# Rebuild Open Hardware Printables in Blender

Extract the whole ZIP and work from its top folder. Use Blender 5.3.0 for the examples. Review Python source before running it. The commands use local files and write previews to separate paths. Choose an unused output name if you have run a command before.

The shared runner resolves the CAD library and the nested material folders. The example exports a glTF preview of the laptop stand. Keep the original print files and specifications with any printed model.

## Build p008

```sh
blender -b --factory-startup --disable-autoexec --offline-mode --threads 2 \
  --python-exit-code 1 -P tools/build_part.py -- parts/p008 --out p008-preview.gltf
```

The [source inventory](tools/blender-sources.json) lists the shared inputs. Keep the original metadata and the maker credits in CREDITS.txt and catalog.json. Preserve the licence and identify your changes when sharing a modified model.
