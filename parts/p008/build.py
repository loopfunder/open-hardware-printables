"""Vertical Laptop & Tablet Desk Stand. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part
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


def bore(obj, x, y, levels, n=48):
    return bool_diff(obj,loft("Drill",[(z,ring(r,n)) for z,r in levels],
                              lambda u,v,w:(x+u,y+v,w)))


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


def numerals():
    """Outlines for small engraved capacity marks."""
    two = [(-2,2.45),(-1.46,3),(1.44,3),(2,2.45),(2,.32),(1.52,-.17),
           (-1.13,-.97),(-1.13,-2.11),(2,-2.11),(2,-3),(-2,-3),(-2,-.82),
           (-1.60,-.30),(1.13,.56),(1.13,2.11),(-2,2.11)]
    times = [(-1.8,1.2),(-1.18,1.82),(0,.66),(1.18,1.82),(1.8,1.2),(.66,0),
             (1.8,-1.2),(1.18,-1.82),(0,-.66),(-1.18,-1.82),(-1.8,-1.2),(-.66,0)]
    one = [(-1.78,1.96),(-.44,3),(.48,3),(.48,-2.11),(1.75,-2.11),
           (1.75,-3),(-1.75,-3),(-1.75,-2.11),(-.44,-2.11),(-.44,1.96),(-1.32,1.28)]
    return {"1":one,"2":two,"x":times,"5":[(-x,y) for x,y in two],
            ".":move(ring(.64,16),0,-2.35)}


CHANNELS = ((-13.5,22),(17.5,12.50))


def stand_blank():
    edges = [(0,1.2),(.5,.44),(1.25,0),(4.64,0),(5.05,.41),(6.8,.41),
             (7.21,0),(12.75,0),(13.56,.44),(14,1.2)]
    foot = loft("Weighted foot",[(z,rounded(144-2*d,94-2*d,8-d,11))
                                 for z,d in edges])
    # Roll the full 136 mm entry span, preserving the original 66 mm height.
    profile = [(10,0),(63.9,0)]
    for i in range(1,9):
        t = i*pi/16
        profile.append((63.9+2.1*sin(t),2.1*(1-cos(t))))
    mass = loft("Backs",[(z,rounded(136-2*b,74-2*b,7-b,12)) for z,b in profile])
    bool_union(foot,mass)
    return foot


def channel(body,y,gap):
    # Both clear widths start exactly at the 14 mm seating plane.
    rows = [(14,0),(63.0,0),(64.1,.26),(64.95,.78),(65.69,1.6),(66.1,2.8),(70,2.8)]
    section = [(z,rounded(150,gap+2*b,1,3)) for z,b in rows]
    bool_diff(body,loft("Channel",section,lambda u,v,w:(u,y+v,w)))
    for side in (-1,1):
        yc = y+side*gap/2
        for x in (-55,55):
            # Optional flush pad seats. The opening between the unaffected
            # lands remains at the stated width even without any pads.
            shape = move(rounded(7,39.6,3.30,8),x,39.20)
            inset(body,shape,-1,.65,lambda u,v,w:(u,yc+side*w,v))
    # Break both edges of the underside ventilation slot.
    throat = [(-1,.48),(0,.48),(.48,0),(13.52,0),(13.89,.24),
              (14.12,.65),(15,.65)]
    rings = []
    for z,b in throat:
        half = [(52+(3+b)*cos(k*pi/24),(3+b)*sin(k*pi/24)) for k in range(-12,13)]
        rings.append((z,half+[(-u,-v) for u,v in half]))
    bool_diff(body,loft("Air path",rings,lambda u,v,w:(u,y+v,w)))


def airflow(body,x):
    # Match the two 28 by 18 openings through all three fins, with a
    # stepped reveal on the two outside entry edges.
    levels = [(35.95,0),(36.40,.45),(36.40,1.72),(37,2.32),(40,2.32)]
    rings = []
    for y,d in [(-h,b) for h,b in reversed(levels)] + levels:
        right = [(5+(9+d)*cos(k*pi/24),(9+d)*sin(k*pi/24)) for k in range(-12,13)]
        rings.append((y,right+[(-u,-v) for u,v in right]))
    frame = lambda u,v,w:(x+u,w,38+v)
    bool_diff(body,loft("Air arch",rings,frame))


def widths(dock):
    # Keep the clearances legible from above, including with a single filament.
    digit = numerals()
    for y,labels in [(-31,[(-2.7,"2"),(2.7,"2")]),
                     (30.6,[(-7.0,"1"),(-1.6,"2"),(2.12,"."),(5.9,"5")])]:
        for x,key in labels:
            path = [(u*.88,v*.88) for u,v in digit[key]]
            inset(dock,move(path,x,y),65.52,67)


def colour(x,y,z,n):
    if abs(z-65.52)<.002 and n.z>.999:
        return 1
    if z<5.05:
        return 1
    if z<6.8:
        return 2
    if z<=14.004:
        if abs(z-14)<.004 and abs(n.z)>.98:
            return 0
        return 1
    if 19<z<59.3 and 51.4<abs(x)<58.6 and abs(n.y)>.997:
        for mid,gap in CHANNELS:
            if abs(abs(y-mid)-gap/2-.65)<.005:
                return 1
    dx = abs(abs(x)-34)
    if dx<16.5 and abs(z-38)<11.5:
        if abs(abs(y)-36.40)<.005 and abs(n.y)>.999:
            return 3
        if abs(n.y)<.999:
            return 1
    if z>63 and n.z>.1:
        return 3
    return 0


def build_part():
    dock = stand_blank()
    for y,gap in CHANNELS:
        channel(dock,y,gap)
    for x in (-34,34):
        airflow(dock,x)
    for x in (-54,54):
        for y in (-32,32):
            bore(dock,x,y,[(-1,6.35),(0,6.35),(.25,6.1),(1.5,6.1)],40)
    widths(dock)
    return finish(dock,"VerticalLaptopTabletStand",(SAND,CARBON,ORANGE,SLATE),
                  colour,layer=.24)
