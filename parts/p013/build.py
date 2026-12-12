"""NEMA-17 Stepper Motor L-Bracket Mount. Original by ~bench-fab-smith.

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
METAL = "anodized_gunmetal"
BRASS = "satin_brass"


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


WALL_T = 5
PILOT = 11.25
AXIS_Z = 29
BOLT = 15.5


def cheeks(obj):
    # The two 5 mm webs leave 44 mm between the inside faces.
    for side in (-1,1):
        frame = lambda y,z,h:(side*h,y,z)
        rows = []
        for h,b in [(22,.50),(22.17,.18),(22.5,0),(26.5,0),(26.83,.18),(27,.50)]:
            path = [(-18+b,3.6),(24,3.6),(24,45.2-b),
                    (21.3,45.2-b),(-18+b,5.9)]
            rows.append((h,eased(path,.95,8)))
        bool_union(obj,loft("Web",rows,frame))
        triangle = [(-8.30,9.1),(17.7,9.1),(17.7,35.1)]
        inset(obj,eased(triangle,3,12),26.62,28,frame)
        stripe = move(rounded(40,1.30,.55,7),1.7,22.7,pi/4)
        inset(obj,stripe,26.62,28,frame)


def motor_face(obj):
    journal(obj,0,AXIS_Z,PILOT,22,27,84)
    for x in (-BOLT,BOLT):
        for z in (AXIS_Z-BOLT,AXIS_Z+BOLT):
            journal(obj,x,z,1.7,22,27,44)
    # Four registration quadrants sit outside the pilot without changing
    # the mounting pattern or the opposite seating surface.
    face = lambda x,z,y:(x,y,z)
    for i in range(4):
        a = i*pi/2
        arc = move(sector(13.2,14.16,radians(7),radians(83),24),0,AXIS_Z,a)
        inset(obj,arc,21,22.40,face)
        x,z = polar(14.24,a)
        mark = move(rounded(3.2,1.38,.46,6),x,AXIS_Z+z,a)
        inset(obj,mark,21,22.40,face)


def slide(obj):
    clear_slot(obj,14,8,0,WALL_T,lambda x,y,z:(x,y-6,z))
    for side in (-1,1):
        clear_slot(obj,18,5.4,0,WALL_T,lambda x,y,z:(x+side*15,y-6,z))
        for i in range(-6,7):
            # One-millimetre index across the available 12.6 mm M5 travel.
            l = 2.74 if i%3==0 else 1.50
            tick = move(rounded(l,.54,.21,3),side*(9.83-.5*l),-6+i)
            inset(obj,tick,4.60,6)


def colour(x,y,z,n):
    if abs(abs(x)-26.62)<.003 and abs(n.x)>.99:
        return 3 if z-y>19 else 1
    if abs(y-22.40)<.003 and abs(n.y)>.99:
        return 2 if abs(x)<.78 or abs(z-AXIS_Z)<.78 else 3
    if abs(z-4.60)<.003 and n.z>.99:
        return 2 if abs(y+6)<.28 else 3
    if y>21 and abs(x)<20 and 11<z<47 and abs(n.y)<.99:
        return 1
    if z<5 and abs(x)<19 and -16<y<4 and abs(n.z)<.99:
        return 1
    return 0


def build_part():
    bracket = make_box("Sole",54,54,WALL_T,center_mm=(0,0,2.5),
                       fillet_mm=3.5,chamfer_z_mm=.50,segs=12)
    wall = make_box("Motor plate",54,WALL_T,52,center_mm=(0,24.5,26),
                    fillet_mm=2,chamfer_z_mm=.5,segs=12)
    bool_union(bracket,wall)
    cheeks(bracket)
    motor_face(bracket)
    slide(bracket)
    return finish(bracket,"NEMA17StepperLBracket",(METAL,CARBON,ORANGE,BRASS),colour)
