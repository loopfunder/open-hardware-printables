"""2020 Aluminum Extrusion Corner Gusset. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part
from kit.lib.materials import get_material
from math import cos, hypot, pi, radians, sin, tau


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


def eased(path, radius=.7, n=5):
    """Quadratic corner rounds on the original straight spans."""
    out = []
    for i,b in enumerate(path):
        a,c = path[i-1],path[(i+1)%len(path)]
        def tangent(p):
            d = hypot(p[0]-b[0],p[1]-b[1])
            m = min(radius/d,.45)
            return b[0]+m*(p[0]-b[0]),b[1]+m*(p[1]-b[1])
        p,q = tangent(a),tangent(c)
        for k in range(n+1):
            t = k/n
            out.append(tuple((1-t)**2*p[j]+2*t*(1-t)*b[j]+t*t*q[j] for j in (0,1)))
    return out


def slot_shape(length, width, axis="Y", n=22):
    r = width/2
    half = [(length/2-r+r*cos(j*pi/n),r*sin(j*pi/n)) for j in range(-n//2,n//2+1)]
    path = half+[(-x,-y) for x,y in half]
    return path if axis=="X" else [(-y,x) for x,y in path]


def clear_slot(obj, length, width, lo, hi, frame, direction="Y", n=22):
    # Preserve the nominal bearing width through the web. The two mouths
    # have a narrow 45 degree edge break.
    steps = [(lo-2,.32),(lo,.32),(lo+.32,0),(hi-.32,0),(hi,.32),(hi+2,.32)]
    rows = [(z,slot_shape(length+2*b,width+2*b,direction,n)) for z,b in steps]
    bool_diff(obj,loft("Slotted clearance",rows,frame))


WIDTH = 20
WEB = 3.60
KEY = 5.80


def body():
    # The two lands remain 7.5 mm thick throughout the bolt travel.
    def profile(b):
        return eased([(-16+b,b),(20-b,b),(20-b,36-b),
                      (12.5+.4142*b,36-b),(-16+b,7.5-.4142*b)],.72,7)
    steps = [(-10,.46),(-9.85,.17),(-9.54,0),(9.54,0),(9.85,.17),(10,.46)]
    gusset = loft("Gusset",[(x,profile(d)) for x,d in steps],lambda y,z,x:(x,y,z))
    # Blend the inside corner of the two flanges.
    path = [(-20,7.5),(10.82,7.5)]
    for j in range(1,13):
        u,v = polar(1.68,(j/12-1)*pi/2)
        path.append((10.82+u,9.18+v))
    path.extend([(12.5,40),(-20,40)])
    # Blend both web roots into the bearing lands. The central 11.6 mm
    # remains flat across the washer seats.
    half = WIDTH/2-WEB
    arc = [(half-.60+.60*sin(j*pi/10),.60*(1-cos(j*pi/10))) for j in range(6)]
    levels = [(-x,b) for x,b in reversed(arc)]+arc
    cut = [(x,move(path,-b,b)) for x,b in levels]
    bool_diff(gusset,loft("Filleted pocket",cut,lambda y,z,x:(x,y,z)))
    return gusset


def keyed_faces(obj):
    # Interrupt the 5.8 mm locating keys above each 5.4 mm slot to avoid
    # fragile single-line slivers alongside the openings.
    for upright in (False,True):
        mid = 25 if upright else -5
        def frame(x,t,h):
            return (x,20-h,t) if upright else (x,t,h)
        for a,b in ((mid-11,mid-7.25),(mid+7.25,mid+21)):
            if upright:
                a,b = 2*mid-b,2*mid-a
            steps = [(-1.7,.32),(-1.38,0),(0,0),(.35,.14)]
            key = [(h,move(rounded(KEY-2*d,b-a-2*d,.58-d,7),0,(a+b)/2))
                   for h,d in steps]
            bool_union(obj,loft("Alignment key",key,frame))
        clear_slot(obj,12,5.4,0,7.5,lambda u,v,h:frame(u,mid+v,h),n=32)


def size_mark(obj,side):
    # Mark the 20 mm series on both outside webs.
    frame = lambda y,z,h:(side*h,y,z)
    two = numerals()["2"]
    digit = [(4.665+side*(-2.115+.77*u),14.0+.77*v) for u,v in two]
    inset(obj,digit,9.40,10,frame)
    def zero(w,h,r):
        return move(rounded(w,h,r,8),4.665+side*2.115,14)
    outside = zero(3.25,4.62,1.50)
    inside = zero(1.83,3.22,.85)
    cutter = loft("Zero",[(9.40,outside),(10,outside)],frame)
    inset(cutter,inside,9,11,frame)
    bool_diff(obj,cutter)


def register(obj):
    # Index marks follow the actual +/-3.3 mm screw travel on each leg.
    for side in (-1,1):
        frame = lambda y,z,h:(side*h,y,z)
        panel = [(-7.9,10.04),(9.77,10.04),(9.77,27.71)]
        base = eased(panel,2.14,10)
        top = [(3+(y-3)*1.054,16+(z-16)*1.054) for y,z in base]
        bool_diff(obj,loft("Web pocket",[(9.66,base),(9.80,base),(10.14,top)],frame))
        size_mark(obj,side)
        stripe = move(rounded(29.4,1.10,.47,7),.3,21.1,pi/4)
        inset(obj,stripe,9.66,11,frame)
        for i in range(-3,4):
            length = 3.0 if i==0 else 1.68
            tick = rounded(.52,length,.23,5)
            mouth = rounded(.66,length+.14,.30,5)
            for y,z,a in [(-5+i,3.80,0),(16.2,25+i,pi/2)]:
                cut = [(h,move(shape,y,z,a)) for h,shape in
                       [(9.66,tick),(9.85,tick),(10.05,mouth)]]
                bool_diff(obj,loft("Graduation",cut,frame))


def colour(x,y,z,n):
    if abs(abs(x)-9.40)<.004 and abs(n.x)>.999:
        return 2
    if abs(abs(x)-9.66)<.005 and abs(n.x)>.999:
        if y<-1.5 and z<6:
            return 3 if abs(y+5)<.30 else 2
        if y>14.5:
            return 3 if abs(z-25)<.30 else 2
        return 3 if z-y>19 else 1
    if z<-.002 or y>20.002:
        return 1
    if abs(x)<3.06 and (abs(y+5)<6.4 or abs(z-25)<6.4):
        if abs(x)>.01 and abs(n.x)>.02:
            return 1
    return 0


def build_part():
    obj = body()
    keyed_faces(obj)
    register(obj)
    return finish(obj,"Extrusion2020CornerGusset",(ORANGE,CARBON,SAND,SLATE),colour)
