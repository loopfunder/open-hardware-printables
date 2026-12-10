"""4-view Cycles Gauntlet contact sheet renderer for open-hardware-printables (preset: studio_dramatic).

Frames any millimeter-to-decimeter printable part using its real bounding-box radius,
adds a dark fabrication cutting mat at Z = lo.z, and lights with scale-invariant
3-point softbox AREA lights + studio world matching tools/render_studio.py.
"""
import json
import pathlib
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if len(argv) < 2:
    raise SystemExit("Usage: blender --background --python tools/gauntlet_blender.py -- <gltf_path> <out_dir> [preset]")

GLTF_PATH = pathlib.Path(argv[0]).resolve()
OUT_DIR = pathlib.Path(argv[1]).resolve()
PRESET = argv[2] if len(argv) > 2 else "studio_dramatic"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def configure_cycles(scene, samples: int = 36, width: int = 800, height: int = 600):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs is not None:
        try:
            prefs.preferences.compute_device_type = "METAL"
            prefs.preferences.get_devices()
            has_gpu = False
            for dev in prefs.preferences.devices:
                if dev.type == "METAL":
                    dev.use = True
                    has_gpu = True
                else:
                    dev.use = False
            scene.cycles.device = "GPU" if has_gpu else "CPU"
        except Exception:
            scene.cycles.device = "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35


def build_studio_world(scene, bg_strength: float = 0.30):
    world = bpy.data.worlds.new("GauntletWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    bg.inputs["Strength"].default_value = bg_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_cutting_mat(cx: float, cy: float, z: float, size_m: float, grid_step_m: float):
    """Add a matte dark fabrication cutting mat with crisp engineering grid lines."""
    bpy.ops.mesh.primitive_plane_add(size=size_m, location=(cx, cy, z - 0.0001))
    mat_plane = bpy.context.active_object
    mat_plane.name = "CuttingMat"

    mat = bpy.data.materials.new("CuttingMatShader")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = (0.024, 0.030, 0.038, 1.0)
    brick.inputs["Color2"].default_value = (0.028, 0.034, 0.044, 1.0)
    brick.inputs["Mortar"].default_value = (0.080, 0.110, 0.145, 1.0)
    brick.inputs["Scale"].default_value = 1.0 / max(grid_step_m, 0.002)
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.1
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0

    nt.links.new(texcoord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat_plane.data.materials.append(mat)
    return mat_plane


def add_area_light(scene, name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return lo


def write_contact_sheet(paths: list[pathlib.Path], out_path: pathlib.Path):
    """Assemble 4 equal-sized views into a 2x2 JPEG contact sheet using Blender's built-in image buffer."""
    imgs = [bpy.data.images.load(str(p)) for p in paths]
    try:
        w, h = imgs[0].size[0], imgs[0].size[1]
        sheet_w, sheet_h = w * 2, h * 2
        sheet = bpy.data.images.new("GauntletContact", width=sheet_w, height=sheet_h, alpha=False)
        # Blender pixel arrays are bottom-to-top rows (y=0 is bottom row).
        # Place: top-left = imgs[0] (hero), top-right = imgs[1] (opposite),
        #        bottom-left = imgs[2] (side), bottom-right = imgs[3] (top).
        pix = [0.0] * (sheet_w * sheet_h * 4)
        placements = [(imgs[0], 0, h), (imgs[1], w, h), (imgs[2], 0, 0), (imgs[3], w, 0)]
        for img, ox, oy in placements:
            src = list(img.pixels[:])
            row_stride = w * 4
            dst_stride = sheet_w * 4
            for row in range(h):
                s0 = row * row_stride
                d0 = (oy + row) * dst_stride + ox * 4
                pix[d0 : d0 + row_stride] = src[s0 : s0 + row_stride]
        sheet.pixels.foreach_set(pix)
        sheet.filepath_raw = str(out_path)
        sheet.file_format = "JPEG"
        sheet.save()
        bpy.data.images.remove(sheet)
    finally:
        for img in imgs:
            bpy.data.images.remove(img)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
configure_cycles(scene, samples=36, width=800, height=600)
build_studio_world(scene, bg_strength=0.30)

bpy.ops.import_scene.gltf(filepath=str(GLTF_PATH))
meshes = [o for o in scene.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("ERROR: glTF contains no meshes")

lo = Vector((float("inf"),) * 3)
hi = Vector((float("-inf"),) * 3)
for o in meshes:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, p))
        hi = Vector(map(max, hi, p))

center = (lo + hi) * 0.5
extent = hi - lo
radius = max(extent.length * 0.5, 0.012)
target = Vector((center.x, center.y, lo.z + extent.z * 0.46))

# Cutting mat scaled nicely around the part
grid_step = 0.005 if radius < 0.025 else (0.01 if radius < 0.05 else 0.02)
add_cutting_mat(center.x, center.y, lo.z, size_m=max(0.6, radius * 14.0), grid_step_m=grid_step)

# Scale-invariant 3-point softbox lighting proportional to radius^2 so tiny mm parts & large enclosures render equally crisp
d = radius * 3.4
p_scale = (d / 0.35) ** 2
add_area_light(scene, "KeyLight", center + Vector((d * 0.9, -d * 1.1, d * 1.3)), target, 18.0 * p_scale, d * 0.9, (1.0, 0.97, 0.92))
add_area_light(scene, "FillLight", center + Vector((-d * 1.2, -d * 0.5, d * 0.7)), target, 7.5 * p_scale, d * 1.2, (0.86, 0.92, 1.0))
add_area_light(scene, "RimLight", center + Vector((-d * 0.3, d * 1.3, d * 0.95)), target, 12.0 * p_scale, d * 0.8, (0.95, 0.98, 1.0))

cd = bpy.data.cameras.new("GauntletCam")
cd.lens = 54.0
cd.clip_start = max(0.0005, radius * 0.02)
cd.clip_end = max(50.0, radius * 120.0)
cam = bpy.data.objects.new("GauntletCam", cd)
scene.collection.objects.link(cam)
scene.camera = cam

cam_dist = radius * 3.15
views = [
    ("hero", target + Vector((cam_dist * 0.68, -cam_dist * 0.78, cam_dist * 0.56))),
    ("opposite", target + Vector((-cam_dist * 0.68, cam_dist * 0.78, cam_dist * 0.56))),
    ("side", target + Vector((cam_dist * 1.04, 0.0, cam_dist * 0.18))),
    ("top", target + Vector((cam_dist * 0.10, -cam_dist * 0.34, cam_dist * 1.12))),
]
rendered_paths = []
for vname, loc in views:
    cam.location = loc
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    out_file = OUT_DIR / f"gauntlet-{vname}.jpg"
    scene.render.filepath = str(out_file)
    bpy.ops.render.render(write_still=True)
    rendered_paths.append(out_file)

contact_path = OUT_DIR / "gauntlet-contact.jpg"
write_contact_sheet(rendered_paths, contact_path)

print(
    "GAUNTLET_RENDER_JSON:"
    + json.dumps(
        {
            "preset": PRESET,
            "radius_m": round(radius, 5),
            "hero": str(OUT_DIR / "gauntlet-hero.jpg"),
            "contact": str(contact_path),
            "views": [str(p) for p in rendered_paths],
        }
    )
)
