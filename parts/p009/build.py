"""12HP Eurorack Control Faceplate. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part, make_box, make_slot
from kit.lib.materials import get_material
from math import cos, pi, radians, sin, tau


ORANGE = "signal_orange_petg"
CARBON = "matte_carbon_pla"
SAND = "warm_sand_pla"
METAL = "anodized_gunmetal"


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


def plate(width,thickness,corner):
    """Flat display face on the bed, mounting ribs behind it."""
    edge = min(.35,corner*.5)
    profile = [(0,edge),(.17,.10),(.38,0),(thickness-.38,0),
               (thickness-.17,.10),(thickness,edge)]
    return loft("Panel",[(z,rounded(width-2*b,128.5-2*b,corner-b,8))
                         for z,b in profile])


def rail(panel,x,y,thickness):
    # 5.6 x 3.2 mounting slot, preserving its 2.4 mm of horizontal travel.
    edge = [(-1,.28),(0,.28),(.28,0),(thickness-.24,0),(thickness+.04,.28),(thickness+1,.28)]
    sections = [(z,rounded(5.6+2*b,3.2+2*b,1.59+b,10)) for z,b in edge]
    bool_diff(panel,loft("M3 slot",sections,lambda u,v,w:(x+u,y+v,w)))


def port(panel,x,y,diameter,thickness):
    r = diameter/2
    bore(panel,x,y,[(-1,r+.29),(0,r+.29),(.29,r),
                     (thickness-.2,r),(thickness,r+.2),(thickness+1,r+.2)])


def face_line(panel,x,y,length,width,depth):
    bool_diff(panel,make_slot("Channel",length,width,depth+1,
                              center_mm=(x,y,(depth-1)/2),segs=12))


PLATE_T = 3.2
POTS = [(x,y) for x in (-14,14) for y in (34,6)]
JACKS = [(x,y) for x in (-16,0,16) for y in (-28,-45)]


def dial(panel,x,y):
    port(panel,x,y,7.2,PLATE_T)
    bore(panel,x,y-7.5,[(-1,1.1),(4,1.1)],32)
    # Recessed arcs leave an open sector over the anti-rotation pin.
    arc = sector(8.84,9.64,radians(-40),radians(220),44)
    inset(panel,move(arc,x,y),-1,.32)
    for k in range(11):
        a = radians(-40+k*26)
        length = 2.36 if k%5==0 else 1.36
        dx,dy = polar(10.30+length/2,a)
        tick = rounded(length,1.28 if k==5 else .84,.22,2)
        inset(panel,move(tick,x+dx,y+dy,a),-1,.32)


def legends(panel):
    # Header inset with a waveform centred above the title channel.
    face_line(panel,0,51,34,2.4,.6)
    left = [(-14+i*.5,56+1.38*sin(i*tau/28)) for i in range(57)]
    trace = [(x,y-.52) for x,y in left]+[(x,y+.52) for x,y in reversed(left)]
    inset(panel,trace,-1,.32)
    for x in (-10,10):
        bore(panel,x,-14,[(-1,3.86),(.32,3.86),(.32,2.88),(.60,2.60),(4,2.60)])
    for x,y in JACKS:
        port(panel,x,y,6.2,PLATE_T)
        sector_shape = sector(5.20,6.10,radians(-66),radians(246),36)
        inset(panel,move(sector_shape,x,y),-1,.32)
    # The grouped row markings are also visible on the wiring side.
    for y in (-28,-45):
        for x in (-8,8):
            inset(panel,move(rounded(6,1.25,.5,5),x,y),PLATE_T-.32,5)
    for x in (-16,0,16):
        face_line(panel,x,-54,7.2,.96,.32)


def colour(x,y,z,n):
    if abs(z-.32)<.004 and abs(n.z)>.999:
        if y>52 or -20<y<-8 or -53<y<-36:
            return 2
        if any(abs(x-a)<.66 and 10.1<y-b<12.8 for a,b in POTS):
            return 2
        return 3
    if abs(z-.60)<.004 or z>PLATE_T+.01:
        return 1
    if abs(z-PLATE_T+.32)<.004 and abs(n.z)>.999:
        return 2 if y<-36 else 3
    if abs(n.z)<.1:
        if abs(x)>28.5 or abs(y)>63.4:
            return 1
        return 0
    if .08<abs(n.z)<.98:
        return 1
    return 0


def build_part():
    panel = plate(60.6,PLATE_T,.8)
    for x in (-26.8,26.8):
        rib = make_box("Rear stiffener",3.2,98,2.8,center_mm=(x,0,4.30),
                       fillet_mm=.60,chamfer_z_mm=.40,segs=8)
        bool_union(panel,rib)
    for x in (-22.8,22.8):
        for y in (-61.25,61.25):
            rail(panel,x,y,PLATE_T)
    for x,y in POTS:
        dial(panel,x,y)
    legends(panel)
    return finish(panel,"Eurorack12HPControlFaceplate",(METAL,CARBON,ORANGE,SAND),
                  colour,layer=.16)
