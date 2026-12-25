"""3-Inch Cinewhoop Prop Duct Shroud. CC0-1.0. All lengths in millimetres.

Z = 0 is the print bed, the air exit and the face that sits on the frame arm.
Air enters at the rounded lip on top. The motor stands on the hub, so the arm
and the hub are clamped together by the four M2 motor screws.

One solid: duct wall, four swept spokes, slotted motor hub and a bumper rim
held off the duct by S-shaped leaves that can bend when the rim is hit.
The colours are a suggested finish; the STL is a single material.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part
from kit.lib.materials import get_material
from math import atan2, cos, hypot, pi, radians, sin, tau

MM = 0.001
SEG = 192                # facets per turn; 0.005 mm sagitta at the throat

# Duct
THROAT_R = 40.0          # 80 mm bore, 1.9 mm around a 76.2 mm (3 in) prop
WALL = 1.0               # two wide lines; printed solid
EXIT_FLARE = 0.8         # radial growth of the exit over EXIT_H
EXIT_H = 8.0
BELL_Z = 16.5            # the bore is exactly 80 mm from EXIT_H to BELL_Z
BELL_A, BELL_B = 3.6, 4.5   # radial and axial half axes of the inlet curve
LIP_R = 1.1
FOOT = 0.3               # edge break on the first layers

# Motor hub
HUB_R, HUB_T = 12.6, 3.0
SHAFT_R = 2.6
SLOT_W = 2.2             # M2 clearance
SLOT_R0 = 6.0            # M2 holes on a 12 mm circle (12 mm between opposite holes)
SLOT_R1 = 6.0 * 2**0.5   # M2 holes on the corners of a 12 mm square

# Spokes
SPOKES, SPOKE_SWEEP = 4, radians(24)
SPOKE_W, SPOKE_H = 3.2, 5.4

# Bumper
RIM_IN, RIM_OUT, RIM_H = 47.5, 48.5, 7.6
RIM_CROWN = 0.8
LEAVES, LEAF_T, LEAF_H, LEAF_SWEEP = 20, 0.9, 6.2, radians(9.5)

PALETTE = ("slate_blue_pla", "signal_orange_petg", "matte_carbon_pla", "satin_brass")
BLUE, ORANGE, CARBON, BRASS = range(4)
# Simulated layer lines in one 80 mm library tile.
TILE_LINES = (52, 56, 48, 64)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def to_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Planar inputs: a boolean on twisted quads leaves folded polygons.
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def lathe(name, profile, seg=SEG):
    """Revolve a closed (r, z) profile that does not touch the axis."""
    n = len(profile)
    verts = [(r * cos(tau * k / seg), r * sin(tau * k / seg), z)
             for k in range(seg) for r, z in profile]
    faces = []
    for k in range(seg):
        a, b = k * n, (k + 1) % seg * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    return to_object(name, verts, faces)


def skin(name, sections):
    """Join closed 3D sections with the same point count and cap both ends."""
    n = len(sections[0])
    verts = [p for s in sections for p in s]
    faces = []
    for k in range(len(sections) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    faces.append(tuple(range(n)))
    faces.append(tuple(range(len(verts) - n, len(verts))))
    return to_object(name, verts, faces)


def duct():
    f = FOOT
    exit_r = THROAT_R + EXIT_FLARE
    # Bore, bottom to top.
    path = [(exit_r + f, 0.0)]
    for i in range(9):
        t = i / 8
        path.append((THROAT_R + EXIT_FLARE * (1 - ease(t)), f + (EXIT_H - f) * t))
    for i in range(19):
        a = pi / 2 * i / 18
        path.append((THROAT_R + BELL_A * (1 - cos(a)), BELL_Z + BELL_B * sin(a)))
    # Over the lip, then back to the wall on a 45 degree underside.
    cr, cz = THROAT_R + BELL_A, BELL_Z + BELL_B - LIP_R
    for i in range(1, 16):
        a = radians(90 - 135 * i / 15)
        path.append((cr + LIP_R * cos(a), cz + LIP_R * sin(a)))
    r, z = path[-1]
    path.append((THROAT_R + WALL, z - (r - THROAT_R - WALL)))
    for i in range(8, 0, -1):
        t = i / 8
        path.append((THROAT_R + WALL + EXIT_FLARE * (1 - ease(t)), f + (EXIT_H - f) * t))
    path.append((exit_r + WALL, f))
    path.append((exit_r + WALL - f, 0.0))
    return lathe("Duct", path)


def bumper():
    path = [(RIM_IN + FOOT, 0.0), (RIM_IN, FOOT), (RIM_IN, RIM_H - .3), (RIM_IN + .3, RIM_H)]
    for i in range(13):
        t = i / 12
        z = RIM_H - .3 - (RIM_H - .3 - FOOT) * t
        path.append((RIM_OUT + RIM_CROWN * sin(pi * t), z))
    path.insert(4, (RIM_OUT - .3, RIM_H))
    path.append((RIM_OUT - FOOT, 0.0))
    return lathe("Bumper", path)


def leaf(phase):
    """Radial at both ends, swept in the middle, constant thickness."""
    r0, r1, steps = 40.9, 48.0, 20
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        r = r0 + (r1 - r0) * t
        centre = phase + LEAF_SWEEP * ease(t)
        slope = r * LEAF_SWEEP * 6 * t * (1 - t) / (r1 - r0)
        half = LEAF_T / 2 * hypot(1, slope) / r
        left.append((r * cos(centre + half), r * sin(centre + half)))
        right.append((r * cos(centre - half), r * sin(centre - half)))
    plan = right + left[::-1]
    return skin("Leaf", [[(x, y, z) for x, y in plan] for z in (0.0, LEAF_H)])


def spoke_section(width, height, n=14):
    """Flat 1.6 mm trailing foot, widest at 60 % height, round leading edge."""
    top = height * .6
    side = [(width / 2 * cos(pi * i / n), top + (height - top) * sin(pi * i / n))
            for i in range(n + 1)]
    foot = 1.6 / 2 + (width - SPOKE_W) / 2
    left = [(-(foot + (width / 2 - foot) * ease(t)), top * t) for t in (.8, .6, .4, .2, 0)]
    return side + left + [(-x, z) for x, z in left[::-1]]


def spoke(phase):
    r0, r1, steps = 10.9, 40.95, 30
    rows = []
    for i in range(steps + 1):
        t = i / steps
        r = r0 + (r1 - r0) * t
        centre = phase + SPOKE_SWEEP * (ease(t) - .5)
        slope = r * SPOKE_SWEEP * 6 * t * (1 - t) / (r1 - r0)
        # Low under the motor bell, wider where it meets the hub and the duct.
        height = HUB_T - .2 + (SPOKE_H - HUB_T + .2) * ease((r - 12.8) / 7)
        root = max(0.0, 1 - (r - HUB_R) / 4) if r > HUB_R else 1.0
        tip = max(0.0, 1 - (40.4 - r) / 4) if r < 40.4 else 1.0
        width = SPOKE_W + 2.6 * root**2 + 2.6 * tip**2
        row = []
        for u, z in spoke_section(width, height):
            a = centre + u * hypot(1, slope) / r
            row.append((r * cos(a), r * sin(a), z))
        rows.append(row)
    return skin("Spoke", rows)


def slot_path(r0, r1, half, angle, n=14):
    pts = [(r1 + half * cos(a), half * sin(a))
           for a in (pi * (i / n - .5) for i in range(n + 1))]
    pts += [(r0 - half * cos(a), -half * sin(a))
            for a in (pi * (i / n - .5) for i in range(n + 1))]
    c, s = cos(angle), sin(angle)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def cut(obj, outline, z0, z1, edge=.25):
    """Cut an outline(grow) prism and break both mouths by `edge` at 45 degrees."""
    levels = [(z0 - 1, edge), (z0, edge), (z0 + edge, 0), (z1 - edge, 0), (z1, edge), (z1 + 1, edge)]
    bool_diff(obj, skin("Cut", [[(x, y, z) for x, y in outline(g)] for z, g in levels]))


def hub():
    f = .4
    disc = lambda r: [(r * cos(tau * i / 96), r * sin(tau * i / 96)) for i in range(96)]
    levels = [(0, HUB_R - f), (f, HUB_R), (HUB_T - f, HUB_R), (HUB_T, HUB_R - f)]
    return skin("Hub", [[(x, y, z) for x, y in disc(r)] for z, r in levels])


def drill(obj):
    cut(obj, lambda g: [((SHAFT_R + g) * cos(tau * i / 64), (SHAFT_R + g) * sin(tau * i / 64))
                        for i in range(64)], 0, HUB_T)
    for k in range(4):
        a = pi / 4 + k * pi / 2
        cut(obj, lambda g: slot_path(SLOT_R0, SLOT_R1, SLOT_W / 2 + g, a), 0, HUB_T)


def paint(x, y, z, n):
    r = hypot(x, y)
    if r < HUB_R + .02:
        on_face = n.z > .99 or n.z < -.99
        outside = r > HUB_R - .45
        return CARBON if on_face or outside or z < .01 else BRASS
    flare = EXIT_FLARE * (1 - ease((z - FOOT) / (EXIT_H - FOOT)))
    if r < THROAT_R + flare - .06 and z < SPOKE_H + .01:
        return CARBON
    if r > RIM_IN - 1 or (z < LEAF_H + .01 and r > THROAT_R + WALL + flare + .03):
        return ORANGE
    return BLUE


def dress(obj):
    """Assign materials, layer-line UVs that wrap the duct, and crease shading."""
    finalize_part(obj, "CinewhoopDuct3in", PALETTE[0], uv_scale=1)
    obj.data.name = obj.name
    for slug in PALETTE[1:]:
        obj.data.materials.append(get_material(slug, uv_scale=1))
    mesh = obj.data
    uv = mesh.uv_layers.active.data
    for face in mesh.polygons:
        c = face.center / MM
        kind = paint(c.x, c.y, c.z, face.normal)
        face.material_index = kind
        face.use_smooth = True
        flat = abs(face.normal.z) > .85
        per_mm = 1 / (TILE_LINES[kind] * (.42 if flat else .2))
        round_wall = hypot(c.x, c.y) > THROAT_R - .05 and not flat
        turns = round(tau * 44 * per_mm)
        base = atan2(c.y, c.x)
        for li in face.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co / MM
            if round_wall:
                d = (atan2(p.y, p.x) - base + pi) % tau - pi
                uv[li].uv = ((base + d) / tau * turns, p.z * per_mm)
            else:
                uv[li].uv *= 80 * per_mm
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    for e in bm.edges:
        a, b = e.link_faces
        e.smooth = e.calc_face_angle() < radians(28) and a.material_index == b.material_index
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def build_part():
    body = duct()
    bool_union(body, bumper())
    for k in range(LEAVES):
        bool_union(body, leaf(tau * k / LEAVES))
    centre = hub()
    for k in range(SPOKES):
        bool_union(centre, spoke(k * tau / SPOKES))
    drill(centre)
    bool_union(body, centre)
    return dress(body)
