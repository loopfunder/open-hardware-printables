"""Eurorack Patch Cable Desktop Comb Holder. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
import math
from kit.lib.cad import bool_diff, bool_union, finalize_part, make_box, make_slot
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


CENTRES = [-61.6 + i*11.2 for i in range(12)]
MOUNT_Y = 20.5
PITCH = 11.2


def throat(relief):
    # Meet the circular seat at its true chord. All dimensions are local to
    # the cable axis, so the flare stays centred at each entry across the row.
    half,seat = 2.2+relief,3.4+relief
    edge = half+2.18
    a = math.acos(half/seat)
    pts = [(-edge,-33),(edge,-33),(edge,-29),(half,-26.82)]
    for i in range(41):
        x,y = polar(seat,-a+(pi+2*a)*i/40)
        pts.append((x,9.5+y))
    pts.extend([(-half,-26.82),(-edge,-29)])
    return pts


def shelf():
    sections = [(23,.58),(23.22,.2),(23.60,0),(29.4,0),(29.78,.2),(30,.58)]
    deck = loft("Cantilever",[(z,rounded(144-2*b,58-2*b,3.5-b,9)) for z,b in sections])
    flange = make_box("Flange",144,8.5,25,center_mm=(0,24.75,12.5),
                      fillet_mm=2.5,chamfer_z_mm=.5,segs=10)
    bool_union(deck,flange)
    for x in (-56,0,56):
        # The shallow central gusset clears the countersunk M4 head and driver.
        z = 17.2 if x==0 else 4.8
        section = [(-10,22.5),(20.5,z),(23,z),(23,24.3),(-10,24.3)]
        rib = loft("Web",[(-1.82,section),(1.82,section)],lambda u,v,w:(x+w,u,v))
        bool_union(deck,rib)
    for x in (-46,0,46):
        # Ø4.4 clearance with a 90 degree, Ø8.2 countersink at the front.
        drill = [(18,4.1),(MOUNT_Y,4.1),(MOUNT_Y+1.9,2.2),
                 (28.68,2.2),(29,2.52),(32,2.52)]
        tool = loft("M4",[(y,ring(r)) for y,r in drill],lambda u,v,w:(x+u,w,11+v))
        bool_diff(deck,tool)
    return deck


def bank_marks(deck):
    for i in range(4):
        x = (i-1.5)*3*PITCH
        bool_diff(deck,make_slot("Cable bank",30.5,1.28,1.8,
                                 center_mm=(x,16.78,30.5),segs=12))
        for j in range(i+1):
            dx = 4*(j-.5*i)
            bore(deck,x+dx,22.4,[(29.6,1.06),(29.82,1.06),(30.1,1.34)],24)


def colour(x,y,z,normal):
    if abs(z-29.60)<.005:
        return 1 if y>20 else 3
    if z>29.39 and abs(normal.z)<.995:
        return 3
    if 23.59<z<29.41 and abs(normal.z)<.01:
        dx = min(abs(x-u) for u in CENTRES)
        if 6.89<y<13.2 and dx<3.42:
            return 1
        if -26.82<y<6.91 and 2.19<dx<2.21 and abs(normal.x)>.99:
            return 2
        return 0
    if z<23.01 and (y>17 or abs(x)<58.1):
        if z<17 and 20.49<y<29.01 and abs(normal.y)<.99 and abs(x)<52:
            return 3 if abs(normal.y)>.1 else 1
        return 1
    return 0


def build_part():
    deck = shelf()
    path = [(22.6,.85),(23.45,0),(29.55,0),(30.4,.85)]
    for x in CENTRES:
        cutter = loft("Cord seat",[(z,throat(b)) for z,b in path],
                      lambda u,v,w:(x+u,v,w))
        bool_diff(deck,cutter)
    bank_marks(deck)
    return finish(deck,"EurorackPatchCableComb",(ORANGE,CARBON,SLATE,SAND),colour)
