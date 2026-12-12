"""MG996R Standard Servo Pan U-Bracket. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part, make_box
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


def bore(obj, x, y, levels, n=48):
    return bool_diff(obj,loft("Drill",[(z,ring(r,n)) for z,r in levels],
                              lambda u,v,w:(x+u,y+v,w)))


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


def clear_slot(obj, length, width, lo, hi, frame, direction="Y"):
    # Preserve the nominal bearing width through the web. The two mouths
    # have a narrow 45 degree edge break.
    steps = [(lo-2,.32),(lo,.32),(lo+.32,0),(hi-.32,0),(hi,.32),(hi+2,.32)]
    rows = [(z,slot_shape(length+2*b,width+2*b,direction)) for z,b in steps]
    bool_diff(obj,loft("Slotted clearance",rows,frame))


def journal(obj,x,z,r,lo,hi,n=48):
    rows = [(lo-1,.32),(lo,.32),(lo+.32,0),(hi-.32,0),(hi,.32),(hi+1,.32)]
    shape = [(y,ring(r+b,n)) for y,b in rows]
    bool_diff(obj,loft("Bore",shape,lambda u,v,w:(x+u,w,z+v)))


HUB_X = 10
AXIS = 22


def walls():
    foot = make_box("Saddle",60,34,5.5,center_mm=(0,0,2.75),
                    fillet_mm=4,chamfer_z_mm=.60,segs=12)
    for w,y,r in [(60,17,2.5),(36,-17,3)]:
        flange = make_box("Tower",w,6,38,center_mm=(0,y,19),
                          fillet_mm=r,chamfer_z_mm=.60,segs=12)
        bool_union(foot,flange)
    # Sweep the ribs below the tool clearance at the lower pair of M3 holes.
    for side in (-1,1):
        path = [(4,3),(17,3),(17,13.14),(13.8,13.14),(4,6)]
        sections = [(x,eased(path,.76,7)) for x in (22,28)]
        bool_union(foot,loft("Web",sections,lambda u,v,w:(side*w,u,v)))
    return foot


def pivot(obj):
    # Original Ø14 boss and Ø6.2 bore, with rolled shoulders.
    profile = [(-21.25,6.48),(-21.13,6.76),(-20.79,7),
               (-13.21,7),(-12.87,6.76),(-12.75,6.48)]
    hub = loft("Bearing",[(y,ring(r,72)) for y,r in profile],
               lambda u,v,w:(HUB_X+u,w,AXIS+v))
    bool_union(obj,hub)
    journal(obj,HUB_X,AXIS,3.10,-21.25,-12.75,64)
    # Keep the 12 x 6 weight-relief slot horizontal in the pivot face.
    clear_slot(obj,12,6,-20,-14,lambda u,v,w:(-7+u,w,AXIS+v),"X")
    face = lambda u,v,w:(HUB_X+u,w,AXIS+v)
    for k in (0,1):
        sector_arc = sector(7.78,8.60,pi/2*(1+k)+.056,pi/2*(2+k)-.056,28)
        inset(obj,sector_arc,-21,-19.6,face)
    for i in range(13):
        a = radians(90+15*i)
        r = 9.54
        x,z = polar(r,a)
        tick = rounded(1.56 if i%3==0 else .90,.76,.25,3)
        inset(obj,move(tick,x,z,a),-21,-19.60,face)


def mounting(obj):
    # Keep full square corners at the original 40.6 x 20.6 through section.
    aperture = []
    for y,d in [(12,.46),(14,.46),(14.46,0),(19.54,0),(20,.46),(22,.46)]:
        pts = [(sx*(20.3+d),sz*(10.3+d)) for sx,sz in
               ((1,1),(-1,1),(-1,-1),(1,-1))]
        aperture.append((y,pts))
    bool_diff(obj,loft("Servo seat",aperture,lambda x,z,y:(x,y,AXIS+z)))
    for x in (-24.75,24.75):
        for z in (17,27):
            journal(obj,x,z,1.60,14,20,44)
    # Retain the actual 20 x 16 mounting pattern and the Ø8 centre port.
    for x,y,r in [(0,0,4)]+[(x,y,1.60) for x in (-10,10) for y in (-8,8)]:
        bore(obj,x,y,[(-1,r+.32),(0,r+.32),(.32,r),(5.18,r),
                      (5.5,r+.32),(6.5,r+.32)],48)
    # Four segments leave the wire-port axis easy to locate.
    for k in range(4):
        a = k*pi/2
        inset(obj,sector(5.5,6.42,a+.10,a+pi/2-.10,16),5.10,6.5)


def colour(x,y,z,n):
    if abs(y+19.60)<.004 and abs(n.y)>.99:
        return 2 if abs(z-AXIS)<.42 else 3
    if abs(z-5.10)<.004 and n.z>.99:
        return 2
    r = hypot(x-HUB_X,z-AXIS)
    if y<-12.6 and r<7.01 and (y<-20.001 or y>-13.999 or abs(n.y)<.99):
        return 2 if r>5.97 else 3
    if y<-13 and abs(z-22)<3.4 and abs(x+7)<6.4 and abs(n.y)<.99:
        return 1
    if y>=13.98 and 10.90<z<33.10 and abs(n.y)<.99:
        return 1
    if z>37.35:
        return 1
    if z<5.49 and abs(x)<12 and abs(y)<10 and abs(n.z)<.99:
        return 1
    return 0


def build_part():
    obj = walls()
    pivot(obj)
    mounting(obj)
    return finish(obj,"MG996RServoPanUBracket",(CARBON,SLATE,ORANGE,SAND),colour)
