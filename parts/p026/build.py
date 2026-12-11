"""Pocket patch bay. Dimensions in mm.

This shell is open below. The four output jacks face the player.
Allow up to 12 mm body diameter and 16 mm socket depth behind the panel.
The 2.4 mm spotfaced mounting land accepts threaded panel bushings.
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
    # Isolate the rolled rim normals from the broad planar control surface.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    def on_deck(f):
        return all(abs(C*(1000*v.co.z-H)-S*1000*v.co.y) < .001 for v in f.verts)
    for e in bm.edges:
        if on_deck(e.link_faces[0]) != on_deck(e.link_faces[1]):
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


A = radians(12)
C, S = cos(A), sin(A)
H, WALL, TOP = 28, 2.7, 2.8
PORTS = (-30, -10, 10, 30)
PORT_V = -5
BORE = 6.2
PALETTE = ("slate_blue_pla", "matte_carbon_pla", "signal_orange_petg", "warm_sand_pla")


def deck(u, v, w):
    # Plane origin is above the enclosure centre. Local w is outward.
    return (u, C*v-S*w, H+S*v+C*w)


def folded(x, y, z):
    return (x, y, z+y*S/C if z > 12 else z)


def outline(z, inset):
    return (z, roundrect(102-2*inset, 52-2*inset, 7-inset, 15))


def casing():
    # Low rings use a level datum at the rim. High rings follow the slope.
    rings = [outline(0, .5), outline(.5, 0), outline(2.5, 0),
             outline(2.85, .35), outline(3.5, .35), outline(3.85, 0),
             outline(H-5.8, 0), outline(H-5.5, .3), outline(H-4.5, .3),
             outline(H-4.2, 0), outline(H-1.4, 0)]
    for i in range(1, 9):
        t = i*pi/16
        rings.append(outline(H+1.4*(sin(t)-1), 1.4*(1-cos(t))))
    shell = loft("Slope mould", rings, folded)
    cavity = [outline(-2, WALL+.4), outline(0, WALL+.4),
              outline(.4, WALL), outline(H-TOP/C-.65, WALL),
              outline(H-TOP/C, WALL+.65)]
    bool_diff(shell, loft("Wire space", cavity, folded))
    return shell


def closure(shell):
    for x in (-43, 43):
        for y in (-18, 18):
            # Blend each boss into the corner with a short radial web.
            cap = H+y*S/C-TOP/C
            web = roundrect(7.0, 2.8, .65, 6)
            shift = 2.85 if x > 0 else -2.85
            bool_union(shell, loft("Brace", [(1.6, web), (cap+.9, web)],
                       lambda u,v,w: (x+u+shift, y+v, w)))
            form = [(d, circle(r, 48)) for d,r in
                    ((0, 3.9), (.5, 4.4), (cap-2.8, 4.4), (cap-.7, 4.85), (cap+1.4, 4.85))]
            at = lambda u,v,w: (x+u, y+v, w)
            bool_union(shell, loft("M3 seat", form, at))
            pilot = [(-1, 1.85), (0, 1.85), (.53, 1.32), (11.8, 1.32), (12.3, .82)]
            bool_diff(shell, loft("Plastic pilot", [(d, circle(r, 36)) for d,r in pilot], at))


def jacks(shell):
    r = BORE/2
    profile = [(-TOP-2, r+.28), (-TOP, r+.28), (-TOP+.28, r),
               (-.60, r), (-.4, r+.2), (-.4, 5.3), (-.31, 5.48),
               (-.06, 5.73), (0, 5.86), (1, 5.86)]
    rings = [(w, circle(t, 56)) for w, t in profile]
    for x in PORTS:
        cut = loft("Output", rings, lambda u,v,w: deck(x+u, PORT_V+v, w))
        bool_diff(shell, cut)
    # Rear entry. A generous gap behind this input clears the four outputs.
    rear = [(21, r+.28), (23.30, r+.28), (23.58, r),
            (25.5, r), (25.7, r+.2), (25.7, 5.5),
            (26, 5.8), (28, 5.8)]
    bool_diff(shell, loft("Input", [(d, circle(t, 56)) for d, t in rear],
              lambda u,v,w: (-u, w, 14.5+v)))


def cut_mark(shell, path, x=0, y=0):
    if sum(a*d-b*c for (a,b),(c,d) in zip(path, path[1:]+path[:1])) < 0:
        path = list(reversed(path))
    tool = loft("Legend", [(-.4, path), (1, path)], lambda u,v,w: deck(x+u, y+v, w))
    bool_diff(shell, tool)


def label(shell):
    # Numerals have open counters and at least two 0.4 mm extrusion widths.
    numerals = (
        [(-1.68, 1.22), (-.32, 2.4), (.58, 2.4), (.58, -1.52),
         (1.68, -1.52), (1.68, -2.4), (-1.54, -2.4), (-1.54, -1.52),
         (-.40, -1.52), (-.40, 1.12), (-1.68, .11)],
        [(-1.87, 1.48), (-.9, 2.4), (.98, 2.4), (1.87, 1.48),
         (1.87, .45), (1.42, -.23), (-.91, -1.52), (1.87, -1.52),
         (1.87, -2.4), (-1.87, -2.4), (-1.87, -1.12), (.88, .5),
         (.88, 1.10), (.5, 1.49), (-.45, 1.49), (-1.17, .78)],
        [(-1.81, 2.4), (1.04, 2.4), (1.87, 1.52), (1.87, .70),
         (1.32, .02), (1.87, -.65), (1.87, -1.5), (.96, -2.4),
         (-1.81, -2.4), (-1.81, -1.49), (.55, -1.49), (.91, -1.13),
         (.91, -.86), (.47, -.43), (-.72, -.43), (-.72, .46),
         (.48, .46), (.91, .88), (.91, 1.10), (.5, 1.49), (-1.81, 1.49)],
        [(-.7, 2.4), (-2.05, -.57), (-2.05, -1.42), (.26, -1.42),
         (.26, -2.4), (1.26, -2.4), (1.26, -1.42), (2, -1.42),
         (2, -.51), (1.26, -.51), (1.26, .96), (.26, .96),
         (.26, -.51), (-.93, -.51), (.36, 2.4)])
    for x, poly in zip(PORTS, numerals):
        cut_mark(shell, poly, x, -17.25)

    # One continuous recessed path reads as a splitter even in one colour.
    links = [(-30.5, 9.9), (-.5, 9.9), (-.5, 12.8), (.5, 12.8),
             (.5, 9.9), (30.5, 9.9)]
    for x in reversed(PORTS):
        links.extend([(x+.5, 9.0), (x+.5, 5.75), (x+1.8, 5.75), (x, 3.15),
                      (x-1.8, 5.75), (x-.5, 5.75), (x-.5, 9.0)])
    cut_mark(shell, links)
    cut_mark(shell, roundrect(1, 4.8, .28), -3.05, 18.1)
    cut_mark(shell, [(-1.35, -2.4), (-1.35, 2.4), (-.38, 2.4), (1.7, -.65),
                     (1.7, 2.4), (2.68, 2.4), (2.68, -2.4), (1.68, -2.4),
                     (-.37, .61), (-.37, -2.4)], .84, 18.1)


def cheeks(shell):
    for sign in (-1, 1):
        for j in range(-4, 5):
            y = j*4
            z = (H+y*S/C-1.9)/2
            height = H+y*S/C-13
            levels = [(50.25, 1.16), (50.32, 1.52), (50.54, 1.89),
                      (50.88, 2.17), (51, 2.41), (52, 2.41)]
            tool = loft("Cheek flute",
                        [(d, roundrect(w, height+w, w*.47, 6)) for d,w in levels],
                        lambda u,v,w: (sign*w, y+sign*u, z+v))
            bool_diff(shell, tool)


def soundmark(shell):
    # Shallow, paint-fillable marks also identify the front by touch.
    for i, h in enumerate((1.5, 3.2, 5.6, 3.4, 7.2, 4.7, 2.7, 3.6, 1.5)):
        pattern = roundrect(1.05, h, .49, 5)
        cut = loft("Pulse", [(25.6, pattern), (27, pattern)],
                   lambda u,v,w: ((i-4)*2.1+u, -w, v+10.25))
        bool_diff(shell, cut)


def paint(x, y, z, normal):
    v = C*y+S*(z-H)
    w = C*(z-H)-S*y
    if -25.999 < y < -25.59 and 6 < z < 14.5 and abs(x) < 10:
        return 2 if abs(x) < 1 else 3
    if z < 3.85:
        return 1
    if 25.66 < y < 26 and abs(x) < 6.1 and abs(z-14.5) < 6:
        return 2
    if -5.8*C < w < -4.2*C and (abs(x) > 48 or abs(y) > 23):
        return 2
    if -.402 < w < -.001:
        if abs(x) < 33 and (2 < v < 21 or -21 < v < -13):
            return 3 if v < -13 or v > 14 else 2
        if any((x-p)**2+(v-PORT_V)**2 < 35 for p in PORTS):
            return 1 if w < -.375 else 3
    if -TOP-.01 < w < -.401 and any((x-p)**2+(v-PORT_V)**2 < 14 for p in PORTS):
        return 1
    return 0


def build_part():
    shell = casing()
    closure(shell)
    jacks(shell)
    label(shell)
    cheeks(shell)
    soundmark(shell)
    return finish(shell, "FourChannelShell", PALETTE, paint)
