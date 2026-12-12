"""5-Inch Quadcopter Motor Arm Strut. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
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


def sector(inner, outer, a0, a1, n=24):
    return ([polar(outer,a0+(a1-a0)*i/n) for i in range(n+1)]
            + [polar(inner,a0+(a1-a0)*i/n) for i in range(n,-1,-1)])


def finish(obj, name, palette, paint, layer=.2, skins=()):
    """Preserve single-colour STL relief and calibrate the glTF material preview."""
    points = [v.co for v in obj.data.vertices]
    ox,oy = [500*(min(p[i] for p in points)+max(p[i] for p in points)) for i in (0,1)]
    oz = min(p.z for p in points)*1000
    finalize_part(obj,name,palette[0],uv_scale=1)
    for m in palette[1:]:
        obj.data.materials.append(get_material(m,uv_scale=1))

    if skins:
        from kit.lib.cad import apply_box_uv, clean_and_verify_manifold
        for axis,height,sign,marks in skins:
            inlay(obj,axis,height,sign,marks,(ox,oy,oz))
        clean_and_verify_manifold(obj)
        apply_box_uv(obj)
    # The 80 mm library tile contains a known number of simulated layers.
    periods = {"matte_carbon_pla":48, "slate_blue_pla":52, "signal_orange_petg":56,
               "warm_sand_pla":44, "anodized_gunmetal":12, "satin_brass":64}
    uv = obj.data.uv_layers.active.data
    mesh = obj.data
    for f in mesh.polygons:
        c = 1000*f.center
        if not f.material_index:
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


def slot_shape(length, width, axis="Y", n=22):
    r = width/2
    half = [(length/2-r+r*cos(j*pi/n),r*sin(j*pi/n)) for j in range(-n//2,n//2+1)]
    path = half+[(-x,-y) for x,y in half]
    return path if axis=="X" else [(-y,x) for x,y in path]


def inlay(obj, axis, level, sign, artwork, offset):
    """Partition an existing flat skin into flush paint regions.

    Boundary points are reused in place. The original solid retains its
    exterior, openings, bedding face and the full thickness of each web.
    """
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    bm.verts.index_update()
    i,j = (axis+1)%3,(axis+2)%3
    plane = level-offset[axis]
    faces = [f for f in bm.faces if sign*f.normal[axis]>.999999 and
             all(abs(v.co[axis]*1000-plane)<.00006 for v in f.verts)]
    if not faces:
        raise ValueError("Missing paint surface")
    region = set(faces)
    bounds = [e for e in bm.edges if sum(1 for f in e.link_faces if f in region)==1]
    rim = sorted({v for e in bounds for v in e.verts},key=lambda v:v.index)
    ids = {v:k for k,v in enumerate(rim)}
    uv = [Vector((v.co[i]*1000+offset[i],v.co[j]*1000+offset[j])) for v in rim]
    edges = [tuple(ids[v] for v in e.verts) for e in bounds]
    paths = []
    for _,path in artwork:
        signed = sum(a*d-b*c for (a,b),(c,d) in zip(path,path[1:]+path[:1]))
        if signed<0:
            path = path[::-1]
        paths.append(list(range(len(uv),len(uv)+len(path))))
        uv.extend(Vector(p) for p in path)
    pts,_,tris,source,_,labels = delaunay_2d_cdt(uv,edges,paths,0,.00001)
    segments = [(uv[a].x,uv[a].y,uv[b].x,uv[b].y) for a,b in edges]

    def inside(x,y):
        hit = False
        for a,b,c,d in segments:
            if (b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b):
                hit = not hit
        return hit

    bmesh.ops.delete(bm,geom=faces,context="FACES")
    verts = {}
    def vertex(index):
        if index not in verts:
            orig = [k for k in source[index] if k<len(rim)]
            if orig:
                verts[index] = rim[orig[0]]
            else:
                co = [0,0,0]
                co[axis] = .001*plane
                co[i] = .001*(pts[index].x-offset[i])
                co[j] = .001*(pts[index].y-offset[j])
                verts[index] = bm.verts.new(co)
        return verts[index]

    for tri,src in zip(tris,labels):
        x = sum(pts[a].x for a in tri)/3
        y = sum(pts[a].y for a in tri)/3
        if inside(x,y):
            f = bm.faces.new([vertex(k) for k in tri])
            if src:
                f.material_index = artwork[max(src)][0]
    if not all(e.is_manifold for e in bm.edges):
        raise ValueError("Paint touches an outside edge")
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()


def outline(art, x, y, outer, inner, colour, fill=0, n=48):
    art.extend([(colour,move(ring(outer,n),x,y)),(fill,move(ring(inner,n),x,y))])


def surface():
    art = []
    for x in (-12,10):
        for colour,l,w in ((1,20.3,13.3),(0,18.2,11.2)):
            art.append((colour,move(slot_shape(l,w,"X",32),x,0)))
    for x in (-48,-34):
        outline(art,x,0,4.4,2.48,1)
        outline(art,x,0,3.8,3.14,3)
    outline(art,42,0,5.52,4.68,1)
    for j in range(4):
        a = pi*j/2
        arc = sector(11.74,12.63,.05,pi/2-.05,24)
        art.append((1,move(arc,42,0,a)))
        inner = sector(6.18,10.5,-.21,.21,14)
        art.append((3,move(inner,42,0,a)))
    for s in (-1,1):
        for c,l,w in ((1,9.2,4.86),(0,7.44,3.10)):
            art.append((c,move(slot_shape(l,w,"X"),24,5.5*s)))
        art.append((3,move(rounded(10.4,1.41,.55,6),-41,s*7.04)))
    for j in range(2):
        art.append((1,move(rounded(1.13,13.4-2*j,.49,6),-26+j*2.28,0)))
    return art


def pocket_ink():
    art = []
    for x in (-12,10):
        for i in range(5):
            art.append((1 if i==2 else 3,
                        move(rounded(.76,4.6-abs(i-2)*.78,.36,5),x+(i-2)*2.15,0)))
    return art


def colours(x,y,z,n):
    if abs(z-4.10)<.003 or abs(z-1.90)<.003:
        return 2
    if abs(n.z)<.015 and hypot(x-42,y)<11.42:
        return 1
    if abs(n.z)<.015 and abs(y)<7.1 and x<53 and x>-51:
        return 1
    if .02<abs(n.z)<.99:
        return 2
    return 0


ARM_T = 6.0
CHAMFER = 0.7


def build_part():
    # Main structural beam
    beam = make_box(
        "ArmBeam", 88.0, 18.0, ARM_T,
        center_mm=(0.0, 0.0, ARM_T * 0.5),
        fillet_mm=5.0, chamfer_z_mm=CHAMFER, segs=8,
    )

    # Rounded motor mount bell pad at +X end (28 mm diameter)
    motor_pad = make_cylinder(
        "MotorPad", 28.0, ARM_T,
        center_mm=(42.0, 0.0, ARM_T * 0.5),
        segs=40, chamfer_mm=CHAMFER,
    )
    bool_union(beam, motor_pad)

    # Reinforced frame-root mounting pad at -X end
    root_pad = make_box(
        "RootPad", 28.0, 22.0, ARM_T,
        center_mm=(-42.0, 0.0, ARM_T * 0.5),
        fillet_mm=5.5, chamfer_z_mm=CHAMFER, segs=8,
    )
    bool_union(beam, root_pad)

    # Central brushless motor shaft / C-clip clearance bore (8.2 mm)
    bool_diff(beam, make_cylinder("MotorCenterBore", 8.2, ARM_T + 4.0, center_mm=(42.0, 0.0, ARM_T * 0.5), segs=32))

    # 4 x radial M3 motor mounting slots on 16x16 to 19x19 mm bolt circle
    for angle in (45.0, 135.0, 225.0, 315.0):
        slot = make_slot("MotorSlot", 5.4, 3.2, ARM_T + 4.0, center_mm=(8.5, 0.0, ARM_T * 0.5), segs=10, along="X")
        transform_obj(slot, rotate_deg=(0.0, 0.0, angle), translate_mm=(42.0, 0.0, 0.0))
        bool_diff(beam, slot)

    # Dual M3 frame-root bolt holes (14 mm pitch)
    for rx in (-48.0, -34.0):
        bool_diff(beam, make_cylinder("RootM3", 3.2, ARM_T + 4.0, center_mm=(rx, 0.0, ARM_T * 0.5), segs=24))

    # Recessed I-beam weight-reduction channels (top and bottom, leaving 2.2 mm center web)
    for sx in (-12.0, 10.0):
        for z_pos in (ARM_T, 0.0):
            pocket = make_slot("WebPocket", 16.0, 9.0, 3.8, center_mm=(sx, 0.0, z_pos), segs=10, along="X")
            bool_diff(beam, pocket)

    # Through-hole zip-tie motor wire anchor slots
    for sy in (-5.5, 5.5):
        wire_slot = make_slot("WireTie", 6.5, 2.2, ARM_T + 4.0, center_mm=(24.0, sy, ARM_T * 0.5), segs=6, along="X")
        bool_diff(beam, wire_slot)

    return finish(beam,"QuadcopterMotorArmStrut",(ORANGE,CARBON,SLATE,SAND),colours,
                  layer=.16,skins=[(2,ARM_T,1,surface()),(2,4.10,1,pocket_ink()),
                                   (2,0,-1,surface()),(2,1.90,-1,pocket_ink())])
