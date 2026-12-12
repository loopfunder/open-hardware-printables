"""5-Inch Quadcopter Main Bottom Plate. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
import math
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


def plate(width,thickness,corner):
    """Flat display face on the bed, mounting ribs behind it."""
    edge = min(.35,corner*.5)
    profile = [(0,edge),(.17,.10),(.38,0),(thickness-.38,0),
               (thickness-.17,.10),(thickness,edge)]
    return loft("Panel",[(z,rounded(width-2*b,128.5-2*b,corner-b,8))
                         for z,b in profile])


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


def artwork():
    marks = []
    for i in range(4):
        a = pi/4+i*pi/2
        badge = 2 if i in (0,3) else 3
        def align(shape):
            return move(shape,0,0,a)
        # A fine frame follows the outline of each carbon tab.
        for colour,w,h,r in ((1,35.4,11.2,5.3),(0,33.4,9.2,4.3)):
            marks.append((colour,align(move(rounded(w,h,r,10),75,0))))
        for d in (64,86):
            x,y = polar(d,a)
            outline(marks,x,y,3.64,2.38,badge)
        for j in range(3):
            x = 95.2+j*2.18
            marks.append((badge if j==0 else 1,align(move(rounded(1.18,11-2*j,.38,5),x,0))))
        for sign in (-1,1):
            marks.append((1,align(move(rounded(22.8,1.62,.65,8),43,sign*7.52))))
        arc = sector(7.18,9.35,.09,pi/2-.09,18)
        marks.append((badge,move(arc,0,0,a-pi/4)))
    for s in (-1,1):
        for t in (-1,1):
            outline(marks,s*10,t*10,3.02,2.16,3)
            outline(marks,s*15.25,t*15.25,3.02,2.16,2)
            outline(marks,s*46,t*14,3.0,2.25,1)
        for x,h in ((32,18.6),(56,14)):
            marks.append((1,move(rounded(1.66,h,.72,6),s*x,0)))
    return marks


def colours(x,y,z,n):
    if .08<abs(n.z)<.99:
        return 1
    if abs(n.z)<.01 and abs(x)<31 and abs(y)<12.6:
        return 2 if abs(x)>25 else 1
    return 0


PLATE_T = 4.0
CHAMFER = 0.55


def build_part():
    # Central fuselage spine + waist
    plate = make_box(
        "Spine", 126.0, 48.0, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=8.0, chamfer_z_mm=CHAMFER, segs=8,
    )
    center_hub = make_box(
        "CenterHub", 62.0, 62.0, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=10.0, chamfer_z_mm=CHAMFER, segs=8,
    )
    bool_union(plate, center_hub)

    # Four diagonal X-frame arm root tabs extending to rounded outer envelope
    for angle in (45.0, 135.0, 225.0, 315.0):
        arm = make_box(
            "ArmRoot", 104.0, 24.0, PLATE_T,
            center_mm=(52.0, 0.0, PLATE_T * 0.5),
            fillet_mm=6.0, chamfer_z_mm=CHAMFER, segs=8,
        )
        transform_obj(arm, rotate_deg=(0.0, 0.0, angle))
        bool_union(plate, arm)

    # 30.5 x 30.5 mm main flight-controller stack M3 through-holes (3.2 mm)
    for sx in (-15.25, 15.25):
        for sy in (-15.25, 15.25):
            h = make_cylinder("FC30", 3.2, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=24)
            bool_diff(plate, h)

    # 20 x 20 mm auxiliary VTX / ESC stack M3 holes (3.2 mm)
    for sx in (-10.0, 10.0):
        for sy in (-10.0, 10.0):
            h = make_cylinder("FC20", 3.2, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=24)
            bool_diff(plate, h)

    # Central wiring pass-through port
    bool_diff(plate, make_cylinder("CenterPort", 10.0, PLATE_T + 4.0, center_mm=(0.0, 0.0, PLATE_T * 0.5), segs=32))

    # Front & rear standoff M3 holes (42 mm longitudinal, 28 mm width)
    for sx in (-46.0, 46.0):
        for sy in (-14.0, 14.0):
            h = make_cylinder("Standoff", 3.2, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=24)
            bool_diff(plate, h)

    # Arm-root dual M3 clamp bolts + lightening slot on each diagonal leg
    for angle in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(angle)
        ca, sa = math.cos(rad), math.sin(rad)
        for dist in (64.0, 86.0):
            hx = dist * ca
            hy = dist * sa
            h = make_cylinder("ArmBolt", 3.2, PLATE_T + 4.0, center_mm=(hx, hy, PLATE_T * 0.5), segs=24)
            bool_diff(plate, h)
        pocket = make_slot("ArmPocket", 24.0, 9.0, PLATE_T + 4.0, center_mm=(44.0, 0.0, PLATE_T * 0.5), segs=12)
        transform_obj(pocket, rotate_deg=(0.0, 0.0, angle))
        bool_diff(plate, pocket)

    # Battery strap pass-through slots (front and rear)
    for sx in (-28.0, 28.0):
        slot = make_slot("StrapSlot", 22.0, 3.6, PLATE_T + 4.0, center_mm=(sx, 0.0, PLATE_T * 0.5), segs=10, along="Y")
        bool_diff(plate, slot)

    # Front/rear electronics lightening cutouts
    for sx in (-48.0, 48.0):
        cut = make_slot("EndSlot", 18.0, 10.0, PLATE_T + 4.0, center_mm=(sx, 0.0, PLATE_T * 0.5), segs=10, along="Y")
        bool_diff(plate, cut)

    return finish(plate,"QuadcopterMainBottomPlate",(CARBON,SLATE,ORANGE,SAND),
                  colours,skins=[(2,PLATE_T,1,artwork())])
