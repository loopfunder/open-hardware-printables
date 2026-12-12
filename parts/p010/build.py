"""Angled Desktop Micro-Synth Enclosure Shell. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
    transform_obj,
)
from kit.lib.materials import get_material
from math import cos, pi, radians, sin, tau


ORANGE = "signal_orange_petg"
CARBON = "matte_carbon_pla"
SAND = "warm_sand_pla"
SLATE = "slate_blue_pla"


def polar(r, angle):
    return r*cos(angle), r*sin(angle)


def ring(r, n=48, phase=0):
    return [polar(r,phase+tau*i/n) for i in range(n)]


def rounded(w, h, r, n=7):
    x, y = w/2-r, h/2-r
    pts = []
    for k,(cx,cy) in enumerate(((x,y),(-x,y),(-x,-y),(x,-y))):
        for i in range(n+1):
            u,v = polar(r,pi/2*(k+i/n))
            pts.append((cx+u,cy+v))
    return pts


def move(path, x, y, a=0):
    c,s = cos(a),sin(a)
    return [(x+u*c-v*s,y+u*s+v*c) for u,v in path]


def loft(name, sections, frame=lambda x,y,z: (x,y,z)):
    """Close and orient equal-count cross sections in millimetres."""
    vs,fs = [],[]
    n = len(sections[0][1])
    for h,path in sections:
        if len(path) != n:
            raise ValueError("Unequal ring lengths")
        a = len(vs)
        vs.extend(tuple(v*.001 for v in frame(x,y,h)) for x,y in path)
        if a:
            for i in range(n):
                b,c = a+i,a+(i+1)%n
                fs.append((b-n,c-n,c,b))
    fs.append(list(reversed(range(n))))
    fs.append(list(range(len(vs)-n,len(vs))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], fs)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def inset(obj, path, z0, z1, frame=lambda x,y,z:(x,y,z)):
    return bool_diff(obj,loft("Engrave",[(z0,path),(z1,path)],frame))


def sector(inner, outer, a0, a1, n=24):
    return ([polar(outer,a0+(a1-a0)*i/n) for i in range(n+1)]
            + [polar(inner,a0+(a1-a0)*i/n) for i in range(n,-1,-1)])


def finish(obj, name, palette, paint, layer=.2):
    """Preserve single-colour STL relief and calibrate the glTF material preview."""
    points = [v.co for v in obj.data.vertices]
    ox,oy = [500*(min(p[i] for p in points)+max(p[i] for p in points)) for i in (0,1)]
    oz = min(p.z for p in points)*1000
    finalize_part(obj,name,palette[0],uv_scale=1)
    for m in palette[1:]:
        obj.data.materials.append(get_material(m,uv_scale=1))

    # The 80 mm library tile contains a known number of simulated layers.
    periods = {"matte_carbon_pla":48, "slate_blue_pla":52, "signal_orange_petg":56,
               "warm_sand_pla":44, "anodized_gunmetal":12, "satin_brass":64}
    uv = obj.data.uv_layers.active.data
    mesh = obj.data
    for f in mesh.polygons:
        c = 1000*f.center
        f.material_index = paint(c.x+ox,c.y+oy,c.z+oz,f.normal)
        pitch = .42 if abs(f.normal.z)>.85 else layer
        scale = 80/(periods[palette[f.material_index]]*pitch)
        for i in f.loop_indices:
            uv[i].uv *= scale
        f.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    for e in bm.edges:
        a,b = e.link_faces
        top = abs(a.normal.z)>.99998
        adjacent = abs(b.normal.z)>.99998
        e.smooth = top == adjacent and e.calc_face_angle() < radians(28)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def shell_blank():
    # Preserve the rounded 164 x 106 plan and the original deck cutting plane.
    levels = [(0,1),(.38,.36),(1,0),(3.7,0),(4.10,.38),(5.42,.38),(5.82,0),(52,0)]
    return loft("Shell",[(z,rounded(164-2*b,106-2*b,6-b,16)) for z,b in levels])


def front_panel(shell):
    # One recessed waveform flanked by two flush label strips.
    front = lambda x,z,y:(x,y,z)
    wave = []
    for i in range(145):
        t = i/144
        amp = 3.0*sin(pi*t)**2
        wave.append((-26+52*t,13.3+amp*sin(6*tau*t)))
    trace = [(x,z-.68) for x,z in wave]+[(x,z+.68) for x,z in reversed(wave)]
    inset(shell,trace,-54,-52.6,front)
    for x in (-51,51):
        line = move(rounded(37.4,2.4,1.1,8),x,13.3)
        inset(shell,line,-54,-52.6,front)


def rear_panel(shell):
    # Recessed blank fields support labelling after wiring.
    rear = lambda x,z,y:(x,y,z)
    for x in (-52,-22,0,24,38,56):
        w = 10 if 23<x<40 else 15
        inset(shell,move(rounded(w,3.8,.86,5),x,31.6),52.6,54,rear)
    for x in (-37,12,47):
        inset(shell,move(rounded(1.14,15,.5,5),x,18),52.6,54,rear)
    for x in (-22,0):
        arc = move(sector(8.4,9.4,radians(34),radians(146)),x,18)
        inset(shell,arc,52.6,54,rear)
    for side in (-1,1):
        for y in (-16,0,16):
            inset(shell,move(rounded(10,1.22,.56,5),y,21),81.6,83,
                  lambda u,v,w:(side*w,u,v))


def colour(x,y,z,n):
    if abs(z-3.6)<.005 and n.z>.99:
        return 0
    if z<=3.705:
        return 2
    if z<5.81 and (abs(x)>79 or abs(y)>50):
        return 1
    if abs(abs(y)-52.60)<.004 and abs(n.y)>.999:
        if y<0:
            return 3 if abs(x)<28 else 1
        return 3 if z<29 else 1
    if abs(abs(x)-81.60)<.004 and abs(n.x)>.999:
        return 3
    if y>49.39 and 8<z<28 and abs(x)<68 and abs(n.y)<.14:
        return 2
    if abs(x)>78 and abs(y)<25 and 13.8<z<18.2 and abs(n.x)<.14:
        return 2
    if n.z>.94 and n.y<-.20:
        return 1
    # Identify the paired front and rear insert shoulders.
    if abs(abs(x)-72)<5.4 and abs(abs(y)-43)<5.4:
        if z>(20.5 if y<0 else 42.5):
            return 3
        return 1
    return 0


def build_part():
    shell = shell_blank()

    # Cut 15-degree ergonomic sloped control deck plane
    top_slice = make_box("TopSlice", 190.0, 140.0, 40.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(top_slice, rotate_deg=(15.0, 0.0, 0.0), translate_mm=(0.0, 0.0, 56.5))
    bool_diff(shell, top_slice)

    # Hollow interior electronics cavity (3.6 mm walls, 3.6 mm floor)
    cavity = make_box(
        "InnerCavity", 156.8, 98.8, 56.0,
        center_mm=(0.0, 0.0, 31.6),
        fillet_mm=4.0, segs=14,
    )
    bool_diff(shell, cavity)

    # Mounting lands are at Z 24 and 46, in the exact p028 pad pattern.
    corners = [(-72,-43,22),(72,-43,22),(-72,43,44),(72,43,44)]
    for cx,cy,ch in corners:
        z = ch+2
        shape = [(2.0,5.38),(3.6,5.38),(4.0,4.75),(4.68,4.18),
                 (5.42,4),(z-3.4,4),(z-3.1,4.30),(z-.3,4.30),(z,4)]
        boss = loft("M3 stand",[(h,ring(r,40)) for h,r in shape],
                    lambda u,v,w:(cx+u,cy+v,w))
        bool_union(shell,boss)

    # Re-trim the top plane cleanly so all 4 standoffs align flush with the 15-deg faceplate plane
    top_trim = make_box("TopTrim", 190.0, 140.0, 40.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(top_trim, rotate_deg=(15.0, 0.0, 0.0), translate_mm=(0.0, 0.0, 56.5))
    bool_diff(shell, top_trim)

    # Drill 4.0 mm heat-set M3 insert pilot holes into the 4 corner bosses
    for cx, cy, ch in corners:
        hole = make_cylinder("InsertBore", 4.0, 16.0, center_mm=(cx, cy, ch - 3.0), segs=40)
        bool_diff(shell, hole)

    # Rear I/O panel cutouts (+Y back wall at Y = +53 mm):
    # USB-C port (10.5 x 4.5 mm), Dual 6.35 mm TRS stereo outputs (11.5 mm dia), 3.5 mm MIDI/Sync (7.0 mm dia), Power switch (13 x 8 mm)
    usbc = make_slot("RearUSBC", 10.5, 4.5, 16.0, center_mm=(-52.0, 51.0, 16.0), segs=16, axis="Y", along="X")
    bool_diff(shell, usbc)

    for tx in (-22.0, 0.0):
        trs = make_cylinder("RearTRS", 11.5, 16.0, center_mm=(tx, 51.0, 18.0), segs=48, axis="Y")
        bool_diff(shell, trs)

    for mx in (24.0, 38.0):
        midi = make_cylinder("RearSync", 7.0, 16.0, center_mm=(mx, 51.0, 18.0), segs=40, axis="Y")
        bool_diff(shell, midi)

    pwr = make_box("RearPower", 13.0, 16.0, 8.2, center_mm=(56.0, 51.0, 18.0), fillet_mm=1.0, segs=4)
    bool_diff(shell, pwr)

    # Side ventilation louver slots (3 per side cheek)
    for sx in (-82.0, 82.0):
        for ly in (-16.0, 0.0, 16.0):
            louver = make_slot("SideVent", 12.0, 3.0, 14.0, center_mm=(sx, ly, 16.0), segs=16, axis="X", along="Y")
            bool_diff(shell, louver)

    front_panel(shell)
    rear_panel(shell)
    return finish(shell,"DesktopMicroSynthEnclosure",(SAND,SLATE,CARBON,ORANGE),colour)
