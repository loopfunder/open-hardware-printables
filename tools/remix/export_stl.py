"""Convert one glTF/GLB piece into a watertight millimetre-scale binary STL with Blender 5.3.

    blender -b --factory-startup -noaudio --python tools/remix/export_stl.py -- IN.gltf OUT.stl

Scales 1:1 metres -> millimetres (1000x), merges all visible mesh bodies, checks watertight
manifold topology (non_manifold_edges == 0, boundary_edges == 0, positive volume, grounded Z=0),
writes binary STL, and re-imports the written STL to verify header, byte length, and manifoldness.
"""
import json
import pathlib
import struct
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
if len(args) != 2 or not args[1].endswith(".stl"):
    sys.exit("usage: ... -- IN.gltf OUT.stl")
src, dst = args
dst_path = pathlib.Path(dst).resolve()
dst_path.parent.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
if src.endswith((".gltf", ".glb")):
    bpy.ops.import_scene.gltf(filepath=src)
else:
    sys.exit(f"unsupported input format: {src}")

meshes = [
    o for o in bpy.context.scene.objects
    if o.type == "MESH"
    and not o.hide_render
    and not any(c.name == "glTF_not_exported" or c.hide_render for c in o.users_collection)
]
if not meshes:
    sys.exit(f"no mesh objects found in {src}")

depsgraph = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new()
for obj in meshes:
    eval_obj = obj.evaluated_get(depsgraph)
    tmp_mesh = bpy.data.meshes.new_from_object(eval_obj)
    tmp_mesh.transform(obj.matrix_world)
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)

# Scale from metres to millimetres (1 m = 1000 mm)
bmesh.ops.scale(bm, vec=(1000.0, 1000.0, 1000.0), verts=bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
bmesh.ops.triangulate(bm, faces=bm.faces)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

# Check grounding and snap tiny floating-point jitter (< 0.05 mm)
zs = [v.co.z for v in bm.verts]
min_z = min(zs)
if abs(min_z) > 0.5:
    sys.exit(f"part is not grounded on Z=0 (min_z={min_z:.3f} mm)")
if abs(min_z) > 1e-6:
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -min_z))

vol_mm3 = bm.calc_volume(signed=True)
if vol_mm3 < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    vol_mm3 = bm.calc_volume(signed=True)

non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
boundary = sum(1 for e in bm.edges if e.is_boundary)
if non_manifold != 0 or boundary != 0 or vol_mm3 <= 0.0:
    sys.exit(
        f"STL pre-export manifold check failed: non_manifold={non_manifold}, "
        f"boundary={boundary}, volume_mm3={vol_mm3:.2f}"
    )

xs = [v.co.x for v in bm.verts]
ys = [v.co.y for v in bm.verts]
zs = [v.co.z for v in bm.verts]
size_mm = [
    round(max(xs) - min(xs), 2),
    round(max(ys) - min(ys), 2),
    round(max(zs) - min(zs), 2),
]

# Replace scene with single clean millimetre-scale mesh for STL export
for obj in list(bpy.context.scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
out_mesh = bpy.data.meshes.new("PrintablePart")
bm.to_mesh(out_mesh)
bm.free()
out_obj = bpy.data.objects.new("PrintablePart", out_mesh)
bpy.context.scene.collection.objects.link(out_obj)

bpy.ops.wm.stl_export(
    filepath=str(dst_path),
    ascii_format=False,
    global_scale=1.0,
    apply_modifiers=True,
)

# Verify binary STL header and exact byte size: 80 header + 4 count + 50 * count
raw = dst_path.read_bytes()
if len(raw) < 84:
    sys.exit(f"STL file too short: {len(raw)} bytes")
(tri_count,) = struct.unpack_from("<I", raw, 80)
expected_bytes = 84 + 50 * tri_count
if len(raw) != expected_bytes or tri_count < 4:
    sys.exit(f"STL binary size mismatch: got {len(raw)} bytes, expected {expected_bytes} ({tri_count} tris)")

# Re-import STL into clean Blender scene and assert watertight manifoldness
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=str(dst_path))
re_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not re_objs:
    sys.exit("STL re-import produced no mesh")
rbm = bmesh.new()
for o in re_objs:
    rbm.from_mesh(o.data)
bmesh.ops.remove_doubles(rbm, verts=rbm.verts, dist=0.001)
re_non_manifold = sum(1 for e in rbm.edges if not e.is_manifold)
re_boundary = sum(1 for e in rbm.edges if e.is_boundary)
re_vol_mm3 = abs(rbm.calc_volume(signed=True))
rbm.free()

if re_non_manifold != 0 or re_boundary != 0 or re_vol_mm3 <= 0.0:
    sys.exit(
        f"STL re-import manifold check failed: non_manifold={re_non_manifold}, "
        f"boundary={re_boundary}, volume_mm3={re_vol_mm3:.2f}"
    )

vol_cm3 = round(re_vol_mm3 / 1000.0, 2)
# Realistic FDM estimate: PLA density 1.24 g/cm3 at ~45% effective fill (3 walls + 20% gyroid infill)
filament_g = round(max(1.0, vol_cm3 * 1.24 * 0.48), 1)
report = {
    "file": str(dst_path),
    "bytes": len(raw),
    "triangles": tri_count,
    "non_manifold_edges": re_non_manifold,
    "boundary_edges": re_boundary,
    "watertight": True,
    "size_mm": size_mm,
    "volume_cm3": vol_cm3,
    "filament_g": filament_g,
}
print("STL_VERIFIED " + json.dumps(report), flush=True)
