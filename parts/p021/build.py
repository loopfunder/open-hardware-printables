"""Single-cell bit library. Print as one solid, foot on the bed.

All dimensions in mm. BODY_CLEARANCE and BIT_CLEARANCE are diametral.
The color breaks are optional paint or filament assignments on the same skin.
"""
from math import cos, sin, pi, tau, radians
import bpy
from kit.lib.cad import bool_diff, finalize_part
from kit.lib.materials import get_material


def circle(radius, n=48, phase=0):
    return [(radius*cos(i*tau/n+phase), radius*sin(i*tau/n+phase))
            for i in range(n)]


def roundrect(width, depth, radius, segments=12):
    x, y = width/2-radius, depth/2-radius
    out = []
    for k, (cx, cy) in enumerate(((x, y), (-x, y), (-x, -y), (x, -y))):
        for i in range(segments+1):
            t = pi/2*(k+i/segments)
            out.append((cx+radius*cos(t), cy+radius*sin(t)))
    return out


def loft(name, sections, place=lambda x, y, z: (x, y, z)):
    """Closed solid between equal-count CCW rings, dimensions in mm."""
    vs, fs = [], []
    n = len(sections[0][1])
    for z, loop in sections:
        assert len(loop) == n
        a = len(vs)
        vs.extend(tuple(d*.001 for d in place(x, y, z)) for x, y in loop)
        if a:
            for i in range(n):
                b, c = a+i, a+(i+1) % n
                fs.append([b-n, c-n, c, b])
    fs += [list(reversed(range(n))), list(range(len(vs)-n, len(vs)))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], fs)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def finish(obj, title, palette, paint):
    # The library textures include a specific number of simulated layers.
    # Match the 80 mm UV tile to a 0.20 mm layer on walls.
    layers = {"slate_blue_pla": 52, "matte_carbon_pla": 48,
              "signal_orange_petg": 56, "warm_sand_pla": 44}
    finalize_part(obj, title, palette[0], uv_scale=1)
    for slug in palette[1:]:
        obj.data.materials.append(get_material(slug, uv_scale=1))
    uv = obj.data.uv_layers.active.data
    for face in obj.data.polygons:
        x, y, z = (v*1000 for v in face.center)
        face.material_index = paint(x, y, z, face.normal)
        pitch = .42 if abs(face.normal.z) > .85 else .20
        k = 80/(layers[palette[face.material_index]]*pitch)
        for i in face.loop_indices:
            uv[i].uv *= k
        face.use_smooth = True
    obj.data.set_sharp_from_angle(angle=radians(28))
    obj.data.update()
    return obj


GRID = 42
BODY_CLEARANCE = .50
BIT_CLEARANCE = .35
BIT_SIZE = 6.35
WELL_DEPTH = 14.8
H = 21.0
PITCH = 9.55
AF = BIT_SIZE + BIT_CLEARANCE
WIDTH = GRID - BODY_CLEARANCE
EDGE = WIDTH/2
PALETTE = ("slate_blue_pla", "matte_carbon_pla", "signal_orange_petg", "warm_sand_pla")


def hexagon(across, fillet=.22, steps=4):
    # Fillets tangent to all six flats. The gauge size stays at the flats.
    r = (across/2-fillet)/cos(pi/6)
    return [(x+fillet*cos(t), y+fillet*sin(t))
            for i, (x, y) in enumerate(circle(r, 6, pi/6))
            for j in range(steps+1) for t in [tau/6*(i+j/steps)]]


def blank():
    # The foot steps up through two 45 degree tapers, with a straight saddle.
    profile = [(0, 17.8), (.8, 18.6), (2.6, 18.6), (4.75, EDGE),
               (6.2, EDGE), (6.52, EDGE-.32), (7.2, EDGE-.32), (7.52, EDGE),
               (17.9, EDGE), (18.18, EDGE-.28), (18.66, EDGE-.28),
               (18.94, EDGE), (20.0, EDGE)]
    # A true quarter round breaks the top edge without shrinking the walls.
    for i in range(1, 9):
        t = i*pi/16
        profile.append((20+sin(t), EDGE-1+cos(t)))
    sections = [(z, roundrect(2*r, 2*r, r-17, 14)) for z, r in profile]
    return loft("Cradle", sections)


def cut_wells(part):
    # A slight floor radius and a bell mouth guide a bit past the lead-in.
    z0 = H-WELL_DEPTH
    cuts = [(z0, AF-.46), (z0+.07, AF-.14), (z0+.23, AF),
            (H-.73, AF), (H-.55, AF+.14), (H-.08, AF+1.08),
            (H, AF+1.46), (H+1, AF+1.46)]
    sections = [(z, hexagon(w)) for z, w in cuts]
    for i in range(4):
        for j in range(4):
            cx, cy = (i-1.5)*PITCH, (j-1.5)*PITCH
            tool = loft("Bellmouth", sections, lambda x,y,z: (x+cx, y+cy, z))
            bool_diff(part, tool)

    # Recessed 6 by 2 mm magnet seats do not intersect the wells.
    cups = [(z, circle(r, 48)) for z, r in
            ((-1, 3.34), (0, 3.34), (.24, 3.1), (2.05, 3.1), (2.2, 2.95))]
    for x0 in (-13, 13):
        for y0 in (-13, 13):
            tool = loft("Magnet seat", cups, lambda x,y,z: (x+x0, y+y0, z))
            bool_diff(part, tool)


def side(face, cx):
    c, s = cos(face*pi/2), sin(face*pi/2)
    return lambda u, v, w: ((cx+u)*c+w*s, (cx+u)*s-w*c, 12.7+v)


def cut_grips(part):
    # Shallow vertical scallops give purchase when adjacent bins are present.
    sections = [(EDGE-d, roundrect(w, 6+w, w*.49, 5)) for d,w in
                ((.65, .98), (.6, 1.28), (.42, 1.58), (.1, 1.82),
                 (0, 2.04), (-1, 2.04))]
    for face in range(4):
        for i in range(-5, 6):
            if face == 0 and abs(i) <= 3:
                continue
            bool_diff(part, loft("Grip", sections, side(face, 3.05*i)))


def cut_key(part):
    # Draw the unit mark with closed outlines. No font library is needed.
    loops = [
        [(-2.9, 1.25), (-1.4, 2.5), (-.55, 2.5), (-.55, -1.6),
         (.3, -1.6), (.3, -2.5), (-2.7, -2.5), (-2.7, -1.6),
         (-1.55, -1.6), (-1.55, 1.23), (-2.9, .15)],
        [(.95, -2.65), (2.94, 2.65), (4, 2.65), (2.01, -2.65)],
        [(5.75, 2.5), (4.4, -.57), (4.4, -1.42), (6.8, -1.42),
         (6.8, -2.5), (7.8, -2.5), (7.8, -1.42), (8.55, -1.42),
         (8.55, -.51), (7.8, -.51), (7.8, .96), (6.8, .96),
         (6.8, -.51), (5.5, -.51), (6.86, 2.5)]]
    for poly in loops:
        if sum(a*d-b*c for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1])) < 0:
            poly.reverse()
        bool_diff(part, loft("Gauge", [(EDGE-.48, poly), (EDGE+1, poly)], side(0, 0)))
    out = hexagon(5.45, .36)
    inside = hexagon(3.44, .26)
    emblem = loft("Hex key", [(EDGE-.48, out), (EDGE+1, out)], side(0, -7.42))
    bool_diff(emblem, loft("Core", [(EDGE-1, inside), (EDGE+2, inside)], side(0, -7.42)))
    bool_diff(part, emblem)


def paint(x, y, z, normal):
    r = max(abs(x), abs(y))
    if z < 6.201:
        return 1
    if r > 19.1 and (z < 7.51 or 17.9 < z < 18.94):
        return 2 if z > 17.9 else 1
    if abs(x) < 10.6 and y < -20 and 9.4 < z < 16.1 and y > -20.74:
        return 2 if x < -3.7 else 3
    if z >= H-.001:
        return 0
    if r < 18.75 and z > H-.73:
        return 2 if y < -PITCH else 3
    if r < 18.06:
        return 1
    return 0


def build_part():
    part = blank()
    cut_wells(part)
    cut_grips(part)
    cut_key(part)
    return finish(part, "HexLibrary16", PALETTE, paint)
