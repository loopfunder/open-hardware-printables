"""Render crisp Cycles JPEG thumbnails (thumbs/p001.jpg..p016.jpg) and hero bench shots (shots/cover.jpg, shots/world.jpg, shots/world-mobile.jpg).

Run with:
    /opt/homebrew/bin/blender -b --factory-startup -noaudio --python tools/render_studio.py
"""
import math
import pathlib
import sys

import bpy
from mathutils import Vector

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS_DIR = REPO_ROOT / "parts"
THUMBS_DIR = REPO_ROOT / "thumbs"
SHOTS_DIR = REPO_ROOT / "shots"

THUMBS_DIR.mkdir(parents=True, exist_ok=True)
SHOTS_DIR.mkdir(parents=True, exist_ok=True)


def configure_cycles(samples: int = 40, width: int = 640, height: int = 480):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    # Try Metal GPU on macOS Apple Silicon for fast crisp renders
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

    # Calibrated AgX tone mapping (never blown-out white!)
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35


def build_studio_world(bg_strength: float = 0.32):
    world = bpy.data.worlds.new("FabStudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    bg.inputs["Strength"].default_value = bg_strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_cutting_mat(size_m: float = 1.6, grid_step_m: float = 0.02):
    """Add a matte dark fabrication cutting mat with crisp 20 mm engineering grid lines at Z = 0."""
    bpy.ops.mesh.primitive_plane_add(size=size_m, location=(0.0, 0.0, -0.0001))
    mat_plane = bpy.context.active_object
    mat_plane.name = "CuttingMat"

    mat = bpy.data.materials.new("CuttingMatShader")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.25

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    # Procedural crisp drafting grid via Brick texture trick
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = (0.022, 0.028, 0.036, 1.0)
    brick.inputs["Color2"].default_value = (0.025, 0.031, 0.040, 1.0)
    brick.inputs["Mortar"].default_value = (0.075, 0.105, 0.135, 1.0)
    brick.inputs["Scale"].default_value = 1.0 / grid_step_m
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.1
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0

    nt.links.new(texcoord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat_plane.data.materials.append(mat)
    return mat_plane


def add_area_light(name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    direction = Vector(target) - lo.location
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lo


def add_camera(loc, target, lens: float = 55.0):
    cd = bpy.data.cameras.new("StudioCam")
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 50.0
    co = bpy.data.objects.new("StudioCam", cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = Vector(loc)
    direction = Vector(target) - co.location
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def scene_bounds(objs):
    lo = Vector((float("inf"),) * 3)
    hi = Vector((float("-inf"),) * 3)
    for o in objs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def render_single_part(part_id: str):
    gltf = PARTS_DIR / part_id / "part.gltf"
    if not gltf.is_file():
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_cycles(samples=36, width=640, height=480)
    build_studio_world(bg_strength=0.28)

    bpy.ops.import_scene.gltf(filepath=str(gltf))
    part_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    lo, hi = scene_bounds(part_objs)
    center = (lo + hi) * 0.5
    extent = hi - lo
    radius = max(extent.length * 0.5, 0.015)

    # Cutting mat scaled nicely around part
    grid_step = 0.01 if radius < 0.04 else 0.02
    add_cutting_mat(size_m=max(0.8, radius * 14.0), grid_step_m=grid_step)

    # Scaled 3-point softbox lighting proportional to radius^2 so small & large parts have identical exposure
    d = radius * 3.4
    p_scale = (d / 0.35) ** 2
    add_area_light("KeyLight", center + Vector((d * 0.9, -d * 1.1, d * 1.3)), center, 16.0 * p_scale, d * 0.9, (1.0, 0.97, 0.92))
    add_area_light("FillLight", center + Vector((-d * 1.2, -d * 0.5, d * 0.7)), center, 6.5 * p_scale, d * 1.2, (0.86, 0.92, 1.0))
    add_area_light("RimLight", center + Vector((-d * 0.3, d * 1.3, d * 0.95)), center, 11.0 * p_scale, d * 0.8, (0.95, 0.98, 1.0))

    # Crisp 3/4 isometric-ish engineering camera framing with generous margin
    cam_dist = radius * 3.15
    cam_pos = center + Vector((cam_dist * 0.68, -cam_dist * 0.78, cam_dist * 0.64))
    target = Vector((center.x, center.y, center.z * 0.92))
    add_camera(cam_pos, target, lens=54.0)

    out_path = THUMBS_DIR / f"{part_id}.jpg"
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"THUMB_OK {part_id} -> {out_path}", flush=True)


# Curated 4x4 workbench layout (matching src/shared-viewer.js BENCH_LAYOUT in Blender Z-up metres!)
BENCH_LAYOUT = {
    # Row 0 (back): Drone Frames (p001-p004)
    "p001": (-0.28,  0.24,  14.0),
    "p002": (-0.04,  0.25, -8.0),
    "p003": ( 0.15,  0.24,  18.0),
    "p004": ( 0.29,  0.23, -22.0),
    # Row 1: Modular Desk Organizers (p005-p008)
    "p005": (-0.26,  0.07,   8.0),
    "p006": (-0.09,  0.08, -10.0),
    "p007": ( 0.09,  0.07,  10.0),
    "p008": ( 0.27,  0.07, -14.0),
    # Row 2: Synth & Audio Cases (p009-p012)
    "p009": (-0.27, -0.10,  10.0),
    "p010": (-0.07, -0.10,  -6.0),
    "p011": ( 0.08, -0.10,  24.0),
    "p012": ( 0.25, -0.10, -10.0),
    # Row 3 (front): Robotics Brackets (p013-p016)
    "p013": (-0.22, -0.24,  16.0),
    "p014": (-0.08, -0.24, -18.0),
    "p015": ( 0.07, -0.24,  12.0),
    "p016": ( 0.21, -0.24, -14.0),
}


def render_hero_bench():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_cycles(samples=56, width=1600, height=1000)
    build_studio_world(bg_strength=0.26)
    add_cutting_mat(size_m=2.8, grid_step_m=0.02)

    for pid, (bx, by, yaw_deg) in BENCH_LAYOUT.items():
        gltf = PARTS_DIR / pid / "part.gltf"
        if not gltf.is_file():
            continue
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(gltf))
        added = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in added if o.parent is None]
        for r in roots:
            r.location = Vector((bx, by, 0.0))
            r.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    target = Vector((0.0, 0.0, 0.015))
    add_area_light("BenchKey", (0.72, -0.78, 0.95), target, 92.0, 0.75, (1.0, 0.96, 0.90))
    add_area_light("BenchFill", (-0.85, -0.35, 0.58), target, 36.0, 0.95, (0.85, 0.92, 1.0))
    add_area_light("BenchRim", (-0.15, 0.95, 0.65), target, 62.0, 0.80, (0.94, 0.98, 1.0))

    # Desktop 1600x1000 hero shot (cover.jpg & world.jpg) — full 4x4 bench cleanly framed
    add_camera((0.44, -0.94, 0.68), target, lens=42.0)
    world_jpg = SHOTS_DIR / "world.jpg"
    bpy.context.scene.render.filepath = str(world_jpg)
    bpy.ops.render.render(write_still=True)
    (SHOTS_DIR / "cover.jpg").write_bytes(world_jpg.read_bytes())
    print(f"HERO_OK -> {world_jpg} & shots/cover.jpg", flush=True)

    # Mobile 800x1000 vertical hero shot
    bpy.context.scene.render.resolution_x = 800
    bpy.context.scene.render.resolution_y = 1000
    bpy.context.scene.camera.location = Vector((0.36, -0.82, 0.64))
    direction = target - bpy.context.scene.camera.location
    bpy.context.scene.camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera.data.lens = 42.0
    mobile_jpg = SHOTS_DIR / "world-mobile.jpg"
    bpy.context.scene.render.filepath = str(mobile_jpg)
    bpy.ops.render.render(write_still=True)
    print(f"MOBILE_HERO_OK -> {mobile_jpg}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_hero = "--hero-only" in argv
    ids = [a for a in argv if a.startswith("p")]
    if not only_hero:
        targets = ids or sorted(BENCH_LAYOUT.keys())
        for pid in targets:
            render_single_part(pid)
    if not ids or only_hero:
        render_hero_bench()


if __name__ == "__main__":
    main()
