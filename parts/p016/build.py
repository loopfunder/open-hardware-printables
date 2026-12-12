"""Modular Cable Drag-Chain Link. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part, make_box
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


PITCH = 25
EAR = -PITCH/2
PIN = PITCH/2
HINGE_Z = 9
CLEAR = 7.10
FACE = 9.90
EAR_IN = 10.26


def eye_path(dir_x, inset_mm):
    """Straight web terminating in a circular eye concentric with the hinge."""
    r = (8.4 if dir_x<0 else 7.4)-inset_mm
    edge = -3.35+inset_mm
    b = 1.1-inset_mm
    pts = []
    for j in range(49):
        a = (j-24)*pi/48
        pts.append((PIN+r*cos(a),HINGE_Z+r*sin(a)))
    for s in (1,-1):
        for j in range(7):
            a = ((1 if s>0 else 2)+j/6)*pi/2
            pts.append((edge+b+b*cos(a),HINGE_Z+s*(r-b)+b*sin(a)))
    return [(dir_x*x,z) for x,z in pts]


def eye(side, end):
    lo,hi = (EAR_IN,14) if end<0 else (CLEAR,FACE)
    # Roll the cheek edges into the two bearing faces.
    levels = [(lo,.34),(lo+.046,.17),(lo+.17,.046),(lo+.34,0),
              (hi-.34,0),(hi-.17,.046),(hi-.046,.17),(hi,.34)]
    return loft("Ear" if end<0 else "Tongue",
                [(d,eye_path(end,b)) for d,b in levels],
                lambda x,z,d:(x,side*d,z))


def spindle(x,side,stations):
    return loft("Pivot",[(d,ring(r,48)) for d,r in stations],
                lambda u,v,h:(x+u,side*h,HINGE_Z+v))


def arm(side):
    # A 0.36 mm lateral gap separates the outer eyes from a nested tongue.
    cheek = eye(side,-1)
    bridge = make_box("Transition",7.94,5.1,14.6,
                      center_mm=(-.69,side*9.85,HINGE_Z),
                      fillet_mm=.40,chamfer_z_mm=.24,segs=6)
    bool_union(cheek,bridge)
    bool_union(cheek,eye(side,1))
    pin = [(9.4,2.2),(13.03,2.2),(13.60,1.63),(13.70,1.4)]
    bool_union(cheek,spindle(PIN,side,pin))
    # The hinge pin stays Ø4.4 through the Ø4.8 bearing land. Bell mouths
    # leave a clear entrance on the inner face and a recessed outer index.
    socket = [(9.5,3.25),(EAR_IN,3.25),(11.11,2.4),(13.14,2.4),
              (13.44,2.7),(13.44,4.54),(13.70,4.8),(14.25,4.8)]
    bool_diff(cheek,spindle(EAR,side,socket))
    # Chamfered side windows retain the 6 x 3.8 clear opening.
    contour = [(6,0),(13.6,0),(14.08,.48),(16,.48)]
    rings = []
    for d,relief in contour:
        half = [(1.1+(1.9+relief)*cos(j*pi/24),(1.9+relief)*sin(j*pi/24))
                for j in range(-12,13)]
        rings.append((d,half+[(-u,-v) for u,v in half]))
    slot = loft("Inspection",rings,lambda u,v,h:(u-1,side*h,HINGE_Z+v))
    bool_diff(cheek,slot)
    # Cup the pin ends so the centre is easy to find from either side.
    cup = [(13.25,.72),(13.46,.90),(13.70,.98),(14,.98)]
    bool_diff(cheek,spindle(PIN,side,cup))
    return cheek


def bar(z):
    # The common bridge ends stay outside the swept arc of the adjacent eye.
    levels = [(0,.35),(.35,0),(2.65,0),(3,.35)]
    section = [(z+h,move(rounded(9.10-2*b,25.90-2*b,1.08-b,8),-1.20,0))
               for h,b in levels]
    bridge = loft("Retention" if z else "Floor",section)
    # Round the cable entry over the tongue extensions. The narrower tips
    # bridge the gap along the run while remaining between the inner eyes.
    span = 12 if z else 16
    taper = [(0,.72),(.19,.30),(.41,.12),(.72,0),
             (2.28,0),(2.59,.12),(2.81,.30),(3,.72)]
    tongue = [(z+h,rounded(span-2*b,13.38-2*b,2.1-b,9)) for h,b in taper]
    bool_union(bridge,loft("Cable saddle",tongue))
    return bridge


def colour(x,y,z,n):
    ay = abs(y)
    if abs(z-17.52)<.004 and n.z>.99:
        return 3 if x< -1 else 2
    if 13.433<ay<13.447 and abs(n.y)>.999:
        return 2
    if x>9.9 and ay>FACE+.01:
        return 2
    if x>3.35 and ay<10.1:
        return 1
    if abs(x+1)<3.02 and abs(z-9)<1.91 and abs(n.y)<.05:
        return 1
    return 0


def build_part():
    link = bar(0)
    for side in (-1,1):
        bool_union(link,arm(side))
    bool_union(link,bar(15))
    for x in (-3.15,.36):
        arrow = [(x,-5.6),(x+1.24,-5.6),(x+2.14,0),
                 (x+1.24,5.6),(x,5.6),(x+.90,0)]
        inset(link,arrow,17.52,19)
    return finish(link,"ModularCableDragChainLink",(CARBON,SLATE,ORANGE,SAND),
                  colour,layer=.16)
