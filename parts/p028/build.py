"""Eight-channel performance deck, sized for the p010 enclosure.

Dimensions in mm. The local sloping control surface is (u,v,0).
The four fasteners and the p010 insert axes are vertical in assembly space.
To assemble, translate the grounded deck by BASE + (EDGE-53)*tan(15 deg) in Z.
To print, lay the display face on the bed. Use low-profile switches only.
"""
from math import cos, sin, pi, tau, radians
import bpy
import bmesh
from kit.lib.cad import bool_diff, bool_union, finalize_part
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
    # Isolate the chamfer from the engraved control surface.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    def panel(f):
        return all(abs(C*(1000*v.co.z-D)-S*1000*v.co.y) < .001 for v in f.verts)
    for e in bm.edges:
        if panel(e.link_faces[0]) != panel(e.link_faces[1]):
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


A = radians(15)
C, S = cos(A), sin(A)
T = S/C
BASE = 56.5-20/C             # p010's 40 mm thick tilted trimming block
THICKNESS = 3.2
EDGE = .32                   # inset at the lower edge
OFFSET = BASE+(EDGE-53)*T    # assembly translation after grounding
D = BASE+THICKNESS/C-OFFSET
POTS = (5.5, 35.5)
X = (-54, -18, 18, 54)
BUTTON = -29.5
PALETTE = ("slate_blue_pla", "matte_carbon_pla", "signal_orange_petg", "warm_sand_pla")


def point(u, v, w):
    return u, C*v-S*w, BASE+THICKNESS/C+S*v+C*w


def panel_blank():
    # Vertical outside edges match the rounded 164 x 106 mm projection.
    levels = [(0, EDGE), (.36, 0), (.85, 0), (1.10, .24),
              (1.62, .24), (1.87, 0), (2.55, 0), (2.94, .16),
              (3.14, .40), (THICKNESS, .69)]
    rings = [(h, roundrect(164-2*i, 106-2*i, 6-i, 15)) for h,i in levels]
    return loft("Console", rings, lambda x,y,h: (x, y, BASE+T*y+h/C))


def mounting(panel):
    # p010 bosses end at Z=24/46 before the 15-degree trim.
    # Integral landing pads bridge the gap without lowering the rim.
    for x in (-72, 72):
        for y in (-43, 43):
            at = lambda u,v,z: (x+u, y+v, z)
            z0 = 24.00 if y < 0 else 46.00
            z1 = BASE+y*T
            pad = [(z0, 3.60), (z0+.18, 3.78), (z1+1.35, 3.78)]
            bool_union(panel, loft("Boss landing", [(z,circle(r, 32)) for z,r in pad], at))
            seat = z1+THICKNESS/C-1.10
            tap = [(z0-3, 1.78), (seat-.16, 1.78), (seat, 1.94),
                   (seat, 3.60), (seat+4, 3.60)]
            bool_diff(panel, loft("M3 clearance", [(z,circle(r, 36)) for z,r in tap], at))


def stamp(panel, shape, x, y, depth=.4):
    area = sum(a*d-b*c for (a,b),(c,d) in zip(shape, shape[1:]+shape[:1]))
    if area < 0:
        shape = list(reversed(shape))
    tool = loft("Engraving", [(-depth, shape), (1, shape)],
                lambda u,v,w: point(x+u, y+v, w))
    bool_diff(panel, tool)


def dial(panel, x, y):
    at = lambda u,v,w: point(x+u, y+v, w)
    profile = [(-5, 4.0), (-3.30, 4.0), (-2.9, 3.6), (-.82, 3.6),
               (-.60, 3.82), (-.60, 7.65), (-.36, 7.89),
               (-.08, 8.05), (.08, 8.35), (1, 8.35)]
    bool_diff(panel, loft("Bush", [(w, circle(r, 36)) for w,r in profile], at))
    # 270 degree scale, 10 intervals. Index at 12 o'clock.
    def xy(r, t):
        return r*cos(t), r*sin(t)
    def arc(r, a, b, n):
        return [xy(r, a+(b-a)*j/n) for j in range(n+1)]
    a0, a1 = -pi/4, 5*pi/4
    ticks = [a0+(a1-a0)*j/10 for j in range(11)]
    path = []
    for j,t in enumerate(ticks):
        half = .063 if j in (0, 5, 10) else .046
        stop = 9.84 if j in (0, 5, 10) else 11.03
        if j:
            path.extend(arc(12.58, last, t-half, 5)[1:-1])
        path.extend([xy(12.58, t-half), xy(stop, t-half),
                     xy(stop, t+half), xy(12.58, t+half)])
        last = t+half
    path.extend(arc(13.86, a1+.063, a0-.063, 64))
    stamp(panel, path, x, y)
    stamp(panel, [(-1.95, -11.15), (0, -13.5), (1.95, -11.15)], x, y)


def key(panel, x):
    at = lambda u,v,w: point(x+u, BUTTON+v, w)
    profile = [(-5, 12.58), (-3.3, 12.58), (-2.82, 12.10),
               (-.75, 12.10), (-.54, 12.31), (-.54, 14.42),
               (-.11, 14.85), (.11, 15.25), (1, 15.25)]
    bool_diff(panel, loft("Pushbutton", [(w,circle(r, 60)) for w,r in profile], at))
    # Play, pause, stop, record. All markings are recessed geometry.
    if x == X[0]:
        stamp(panel, [(-1.71, -2.25), (2.21, 0), (-1.71, 2.25)], x, -49.25)
    elif x == X[1]:
        for delta in (-1.30, 1.30):
            stamp(panel, roundrect(1.48, 4.2, .21, 3), x+delta, -49.25)
    elif x == X[2]:
        stamp(panel, roundrect(4.08, 4.08, .46, 5), x, -49.25)
    else:
        stamp(panel, circle(2.28, 28), x, -49.25)


def rail(panel):
    # Side stripes break into tactile rhythm marks at the centre.
    for side in (-1, 1):
        for y in (-21.2, 21.2):
            stamp(panel, roundrect(1.2, 26, .55, 5), 74*side, y)
        for i in range(-2, 3):
            stamp(panel, roundrect(6.0-abs(i)*1.8, 1.13, .52, 5),
                  74*side, 2.46*i)
    stamp(panel, roundrect(126, 1.08, .49, 5), 0, -11.68)


def paint(x, y, z, normal):
    w = C*(z-D)-S*y
    v = C*y+S*(z-D)
    if abs(x)>79.8 or abs(y)>51.1:
        if -2.35 < w < -1.33:
            return 2
        return 1
    if abs(abs(x)-72)<3.7 and abs(abs(y)-43)<3.7 and w < -.005:
        return 1
    if w >= -.001:
        return 0
    if w < -3.19:
        return 1
    if abs(x) > 69 and abs(v)<35 and w > -.43:
        return 2 if abs(v)<7 else 3
    if -12.3 < v < -11.0 and abs(x)<64 and w > -.43:
        return 2
    if v < -46 and w > -.43:
        return 2 if x>36 else 3
    for cx in X:
        d = (x-cx)**2 + (v-BUTTON)**2
        if d < 15.10**2:
            return (2 if cx>36 else 3) if w > -.53 else 1
        for cy in POTS:
            d = (x-cx)**2+(v-cy)**2
            if d < 8.25**2:
                return 1
            if d < 14**2:
                return 2 if v < cy-10 and abs(x-cx)<2.2 else 3
    return 0


def build_part():
    panel = panel_blank()
    mounting(panel)
    for x in X:
        for v in POTS:
            dial(panel, x, v)
        key(panel, x)
    rail(panel)
    return finish(panel, "EightPotConsole", PALETTE, paint)
