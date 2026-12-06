"""4-view Cycles Gauntlet contact sheet renderer for open-hardware-printables (preset: studio_dramatic)."""
import json, math, pathlib, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("Usage: blender --background --python tools/gauntlet_blender.py -- <gltf_path> <out_dir> [preset]")

GLTF_PATH = pathlib.Path(argv[0]).resolve()
OUT_DIR = pathlib.Path(argv[1]).resolve()
PRESET = argv[2] if len(argv) > 2 else "studio_dramatic"
OUT_DIR.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(GLTF_PATH))
meshes = [o for o in scene.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("ERROR: glTF contains no meshes")

xs, ys, zs = [], [], []
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
minz, maxz = min(zs), max(zs)
cz = minz + (maxz - minz) * 0.46
span = max(max(xs) - min(xs), max(ys) - min(ys), maxz - minz, 0.1)

scene.render.engine = "CYCLES"
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - High Contrast"
except Exception:
    pass
scene.view_settings.exposure = -0.35 if PRESET == "studio_dramatic" else -1.5

world = bpy.data.worlds.new("GauntletWorld")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.045, 0.052, 0.062, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22

cd = bpy.data.cameras.new("GauntletCam")
cd.lens = 58.0
cd.clip_start = max(0.002, span * 0.01)
cam = bpy.data.objects.new("GauntletCam", cd)
scene.collection.objects.link(cam)
scene.camera = cam

dist = span * 1.95
views = [
    ("hero", (cx + dist * 0.68, cy - dist * 0.78, cz + dist * 0.44)),
    ("opposite", (cx - dist * 0.68, cy + dist * 0.78, cz + dist * 0.44)),
    ("side", (cx + dist * 1.05, cy, cz + dist * 0.12)),
    ("top", (cx + dist * 0.08, cy - dist * 0.32, cz + dist * 1.15)),
]
for vname, loc in views:
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector((cx, cy, cz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT_DIR / f"gauntlet-{vname}.jpg")
    bpy.ops.render.render(write_still=True)

print("GAUNTLET_RENDER_JSON:" + json.dumps({"preset": PRESET, "hero": str(OUT_DIR / "gauntlet-hero.jpg")}))
