"""Watertight parametric CAD helpers for Open Hardware Printables (Blender 5.3.0).

All dimensions are passed in millimetres (mm) and converted to 1:1 metres (1 mm = 0.001 m)
for glTF/GLB/USDZ, then scaled by 1000x on binary STL export for 3D slicers.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from kit.lib.materials import get_material

MM = 0.001


def _link_obj(name: str, mesh, mat=None):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def _bm_to_obj(name: str, bm: bmesh.types.BMesh, mat=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link_obj(name, mesh, mat)


def rounded_rect_2d(sx_mm: float, sy_mm: float, r_mm: float, segs: int = 8) -> list[tuple[float, float]]:
    """Return CCW 2D polygon vertices (in metres) for a rounded rectangle centered at (0,0)."""
    hx = sx_mm * 0.5 * MM
    hy = sy_mm * 0.5 * MM
    r = min(r_mm * MM, hx * 0.95, hy * 0.95)
    if r <= 1e-6:
        return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    pts: list[tuple[float, float]] = []
    corners = [
        (hx - r, -hy + r, -math.pi * 0.5, 0.0),
        (hx - r, hy - r, 0.0, math.pi * 0.5),
        (-hx + r, hy - r, math.pi * 0.5, math.pi),
        (-hx + r, -hy + r, math.pi, math.pi * 1.5),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def stadium_2d(length_mm: float, width_mm: float, segs: int = 16, along: str = "X") -> list[tuple[float, float]]:
    """Return CCW 2D polygon vertices (in metres) for a slot/stadium centered at (0,0)."""
    r = width_mm * 0.5 * MM
    span = max(0.0, (length_mm - width_mm) * 0.5 * MM)
    pts: list[tuple[float, float]] = []
    if span <= 1e-6:
        for i in range(segs * 2):
            a = 2.0 * math.pi * i / (segs * 2)
            pts.append((r * math.cos(a), r * math.sin(a)))
        return pts
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts.append((span + r * math.cos(a), r * math.sin(a)))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        pts.append((-span + r * math.cos(a), r * math.sin(a)))
    if along.upper() == "Y":
        pts = [(-y, x) for (x, y) in pts]
    return pts


def make_extruded_poly(
    name: str,
    pts_m: list[tuple[float, float]],
    z0_mm: float,
    z1_mm: float,
    *,
    center_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
    chamfer_top_mm: float = 0.0,
    chamfer_bottom_mm: float = 0.0,
    mat=None,
):
    """Build a watertight extruded solid from a 2D CCW loop (pts in metres), with optional top/bottom chamfers."""
    z0 = (z0_mm + center_mm[2]) * MM
    z1 = (z1_mm + center_mm[2]) * MM
    ox = center_mm[0] * MM
    oy = center_mm[1] * MM
    n = len(pts_m)
    assert n >= 3 and z1 > z0

    cx = sum(p[0] for p in pts_m) / n
    cy = sum(p[1] for p in pts_m) / n

    def _inset(inset_mm: float):
        if inset_mm <= 0.0:
            return [(ox + x, oy + y) for (x, y) in pts_m]
        d = inset_mm * MM
        out = []
        for x, y in pts_m:
            dx = x - cx
            dy = y - cy
            dist = math.hypot(dx, dy)
            if dist > 1e-6:
                scale = max(0.25, (dist - d) / dist)
                out.append((ox + cx + dx * scale, oy + cy + dy * scale))
            else:
                out.append((ox + x, oy + y))
        return out

    layers: list[tuple[float, list[tuple[float, float]]]] = []
    cb = min(chamfer_bottom_mm, (z1_mm - z0_mm) * 0.35)
    ct = min(chamfer_top_mm, (z1_mm - z0_mm) * 0.35)
    if cb > 0.0:
        layers.append((z0, _inset(cb)))
        layers.append((z0 + cb * MM, _inset(0.0)))
    else:
        layers.append((z0, _inset(0.0)))
    if ct > 0.0:
        layers.append((z1 - ct * MM, _inset(0.0)))
        layers.append((z1, _inset(ct)))
    else:
        layers.append((z1, _inset(0.0)))

    bm = bmesh.new()
    rings = []
    for z, ring_xy in layers:
        rings.append([bm.verts.new((x, y, z)) for (x, y) in ring_xy])

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return _bm_to_obj(name, bm, mat)


def make_lofted_solid(name: str, rings_mm: list[tuple[float, list[tuple[float, float]]]], mat=None):
    """Build a watertight lofted solid from ordered (z_mm, [(x_mm, y_mm), ...]) rings of identical length."""
    bm = bmesh.new()
    n = len(rings_mm[0][1])
    v_rings = []
    for z_mm, pts in rings_mm:
        assert len(pts) == n
        v_rings.append([bm.verts.new((x * MM, y * MM, z_mm * MM)) for (x, y) in pts])
    for r_idx in range(len(v_rings) - 1):
        r0 = v_rings[r_idx]
        r1 = v_rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return _bm_to_obj(name, bm, mat)


def make_box(
    name: str,
    sx_mm: float,
    sy_mm: float,
    sz_mm: float,
    *,
    center_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
    fillet_mm: float = 0.0,
    chamfer_z_mm: float = 0.0,
    segs: int = 6,
    mat=None,
):
    pts = rounded_rect_2d(sx_mm, sy_mm, fillet_mm, segs=segs)
    return make_extruded_poly(
        name,
        pts,
        -sz_mm * 0.5,
        sz_mm * 0.5,
        center_mm=center_mm,
        chamfer_top_mm=chamfer_z_mm,
        chamfer_bottom_mm=chamfer_z_mm,
        mat=mat,
    )


def make_cylinder(
    name: str,
    diameter_mm: float,
    height_mm: float,
    *,
    center_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segs: int = 36,
    axis: str = "Z",
    chamfer_mm: float = 0.0,
    mat=None,
):
    r = diameter_mm * 0.5 * MM
    pts = [(r * math.cos(2.0 * math.pi * i / segs), r * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]
    obj = make_extruded_poly(
        name,
        pts,
        -height_mm * 0.5,
        height_mm * 0.5,
        chamfer_top_mm=chamfer_mm,
        chamfer_bottom_mm=chamfer_mm,
        mat=mat,
    )
    rot = Matrix.Identity(4)
    if axis.upper() == "X":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis.upper() == "Y":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    if axis.upper() != "Z":
        obj.data.transform(rot)
    obj.data.transform(Matrix.Translation((center_mm[0] * MM, center_mm[1] * MM, center_mm[2] * MM)))
    return obj


def make_slot(
    name: str,
    length_mm: float,
    width_mm: float,
    height_mm: float,
    *,
    center_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segs: int = 16,
    axis: str = "Z",
    along: str = "X",
    mat=None,
):
    pts = stadium_2d(length_mm, width_mm, segs=segs, along=along)
    obj = make_extruded_poly(name, pts, -height_mm * 0.5, height_mm * 0.5, mat=mat)
    if axis.upper() == "X":
        obj.data.transform(Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    elif axis.upper() == "Y":
        obj.data.transform(Matrix.Rotation(math.pi * 0.5, 4, "X"))
    obj.data.transform(Matrix.Translation((center_mm[0] * MM, center_mm[1] * MM, center_mm[2] * MM)))
    return obj


def transform_obj(obj, *, translate_mm=(0.0, 0.0, 0.0), rotate_deg=(0.0, 0.0, 0.0)):
    """Bake rotation (XYZ Euler degrees) and translation (mm) directly into mesh vertices."""
    rx, ry, rz = (math.radians(a) for a in rotate_deg)
    m_rot = (
        Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
    )
    m_tr = Matrix.Translation((translate_mm[0] * MM, translate_mm[1] * MM, translate_mm[2] * MM))
    obj.data.transform(m_tr @ m_rot)
    return obj


def _apply_boolean(target, other, operation: str, *, delete_other: bool = True):
    mod = target.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "MANIFOLD"
    mod.object = other
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = target.evaluated_get(depsgraph)
    new_mesh = bpy.data.meshes.new_from_object(eval_obj)
    old_mesh = target.data
    target.modifiers.remove(mod)
    target.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    if delete_other:
        omesh = other.data
        bpy.data.objects.remove(other, do_unlink=True)
        if omesh and omesh.users == 0:
            bpy.data.meshes.remove(omesh)
    return target


def bool_union(target, other, *, delete_other: bool = True):
    return _apply_boolean(target, other, "UNION", delete_other=delete_other)


def bool_diff(target, cutter, *, delete_other: bool = True):
    return _apply_boolean(target, cutter, "DIFFERENCE", delete_other=delete_other)


def bool_intersect(target, other, *, delete_other: bool = True):
    return _apply_boolean(target, other, "INTERSECT", delete_other=delete_other)


def apply_bevel(obj, width_mm: float = 0.5, segments: int = 2, angle_deg: float = 35.0):
    """Apply clamped bevel modifier cleanly for machined/printed chamfers."""
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width_mm * MM
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.use_clamp_overlap = True
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    new_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
    old_mesh = obj.data
    obj.modifiers.remove(mod)
    obj.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    return obj


def apply_box_uv(obj, tile_m: float = 0.08):
    """Assign deterministic triplanar box UV coordinates so PBR textures never stretch."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    inv = 1.0 / max(tile_m, 1e-4)
    for face in bm.faces:
        nx, ny, nz = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
        for loop in face.loops:
            co = loop.vert.co
            if nz >= nx and nz >= ny:
                u, v = co.x * inv, co.y * inv
            elif nx >= ny:
                u, v = co.y * inv, co.z * inv
            else:
                u, v = co.x * inv, co.z * inv
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(obj.data)
    bm.free()


def clean_and_verify_manifold(obj, merge_dist_m: float = 1e-6) -> dict:
    """Triangulate, merge micro-duplicates, fix outward normals, and assert watertight manifold."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist_m)
    bmesh.ops.dissolve_degenerate(bm, dist=merge_dist_m * 0.5, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    vol = bm.calc_volume(signed=True)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        vol = bm.calc_volume(signed=True)

    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    tris = len(bm.faces)
    verts = len(bm.verts)

    bm.to_mesh(obj.data)
    bm.free()

    if non_manifold != 0 or boundary != 0 or vol <= 0.0:
        raise RuntimeError(
            f"Mesh '{obj.name}' failed watertight manifold check: "
            f"non_manifold={non_manifold}, boundary={boundary}, vol_m3={vol}"
        )
    return {
        "triangles": tris,
        "vertices": verts,
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
        "volume_cm3": round(vol * 1e6, 3),
    }


def finalize_part(obj, name: str, material_slug: str = "matte_carbon_pla", *, uv_scale: float = 6.0):
    """Ground min_z=0, center X/Y at 0, assign shared PBR material + box UVs, and assert manifold."""
    obj.name = name
    # Center X/Y and ground min_z at 0
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    obj.data.transform(Matrix.Translation((-cx, -cy, -min_z)))

    stats = clean_and_verify_manifold(obj)
    apply_box_uv(obj)

    mat = get_material(material_slug, uv_scale=uv_scale)
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    # Sharp shading on hard CAD angles (>35 deg), smooth on curved fillets/cylinders
    for poly in obj.data.polygons:
        poly.use_smooth = False

    # Recompute exact bounding box in mm
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    stats["size_mm"] = [
        round((max(xs) - min(xs)) * 1000.0, 2),
        round((max(ys) - min(ys)) * 1000.0, 2),
        round((max(zs) - min(zs)) * 1000.0, 2),
    ]
    stats["min_z_mm"] = round(min(zs) * 1000.0, 4)
    return stats
