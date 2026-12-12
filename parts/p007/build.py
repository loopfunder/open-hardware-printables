"""Angled USB-C & SD Card Desk Caddy. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, finalize_part, make_box, transform_obj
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


A = radians(18)
C = cos(A)
S = sin(A)
DECK = 47*C+6*S-20
ROWS = [(4,26,-21,11.8,1.8,.3,11.5,-16.3),
        (3,34,-11.5,25,2.8,.4,13.5,-6.6),
        (4,24,.5,9.4,3.6,1.2,16.5,6.1),
        (4,25,14.5,12.8,5.2,.6,19,21.7)]


def plane(x,v,h):
    return x,C*v-S*h,S*v+C*h


def blank():
    levels = [(0,1),(.38,.36),(1,0),(3,0),(3.45,.42),(4.65,.42),(5.1,0),(42,0)]
    outline = [(z,rounded(116-2*b,64-2*b,5.5-b,12)) for z,b in levels]
    block = loft("Caddy",outline)
    cut = make_box("Slope",140,90,40)
    transform_obj(cut,rotate_deg=(18,0,0),translate_mm=(0,-6,47))
    bool_diff(block,cut)
    for x in (-44,44):
        for y in (-20,20):
            bore(block,x,y,[(-1,5.34),(0,5.34),(.24,5.1),(1.50,5.1)],40)
    return block


def pocket(obj,x,y,width,thick,r,floor):
    # A lead-in and a narrow colour land surround each opening.
    entry = [(floor,0),(DECK-.78,0),(DECK-.43,.35),(DECK-.43,1.02),
             (DECK-.16,1.29),(DECK+.18,1.41)]
    sections = [(h,rounded(width+2*b,thick+2*b,r+b,7)) for h,b in entry]
    tool = loft("Media socket",sections,lambda a,b,c:plane(x+a,y+b,c))
    bool_diff(obj,tool)


def tray(obj):
    # The original 96 x 8.5 mm adapter pocket has a vertical wall and flat floor.
    wall = move(rounded(96,8.5,2.2,10),0,25.5)
    inset(obj,wall,26,45)


def colour(x,y,z,n):
    v,h = C*y+S*z,C*z-S*y
    alignment = -S*n.y+C*n.z
    if z<3.01:
        return 1
    if z<5.1:
        return 2
    if abs(h-DECK+.40)<.002 and alignment>.999:
        return 3
    if abs(h-DECK+.43)<.002 and alignment>.999:
        return 2 if v< -16 or 10<v<20 else 3
    if abs(h-DECK)<.002 and alignment>.999:
        return 0
    if y>21.23 and y<29.78 and abs(x)<48.02 and z>25.99:
        return 1
    if h<DECK-.36 and abs(x)<49 and -26<v<19 and z>6.90 and y> -31.99:
        return 1
    return 0


def build_part():
    caddy = blank()
    for count,pitch,y,w,t,r,floor,marks in ROWS:
        for i in range(count):
            x = (i-(count-1)/2)*pitch
            pocket(caddy,x,y,w,t,r,floor)
            # Each original microSD socket keeps its depth. A transverse
            # finger scallop exposes the card at the otherwise flush lip.
            if y==-21:
                cut = loft("Thumb access",[(-31,ring(4.96,48)),(-18.52,ring(4.96,48))],
                           lambda u,v,h:plane(x+u,h,DECK+1.5+v))
                bool_diff(caddy,cut)
            for j in range(i+1):
                u = x+(j-i/2)*2.95
                spot = [(DECK-.40,ring(.77,18)),(DECK+.2,ring(.91,18))]
                bool_diff(caddy,loft("Index",spot,lambda a,b,h:plane(u+a,marks+b,h)))
    tray(caddy)
    return finish(caddy,"AngledUSBCAndSDCaddy",(SLATE,CARBON,ORANGE,SAND),colour)
