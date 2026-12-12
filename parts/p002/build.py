"""5-Inch Quadcopter Top Camera Plate. Original by ~bench-fab-smith.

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


def deck_ink():
    art = []
    for side in (-1,1):
        x = 36*side
        for colour,l,w in ((2,30.5,7.56),(0,27.9,5.14)):
            art.append((colour,move(slot_shape(l,w),x,0)))
        y = side*22.54
        for i in range(3):
            for sign in (-1,1):
                art.append((3 if i==0 else 1,move(rounded(4.5,1.46,.70,6),
                                                   sign*(26.4+i*6.1),y)))
        art.append((1,move(rounded(44,1.46,.70,9),0,y)))
        for colour,l,w in ((1,17.6,6.84),(0,15.6,4.84)):
            art.append((colour,move(slot_shape(l,w,"X"),-48,6*side)))
        for colour,l,w in ((1,9.6,5.92),(0,7.4,3.72)):
            art.append((colour,move(slot_shape(l,w,"X"),50,8.5*side)))
        outline(art,58,side*13,3.7,2.42,3)
        for colour,l,w in ((3,17.6,6.8),(0,15.90,5.0)):
            art.append((colour,move(slot_shape(l,w,"X"),-63.19,12.70*side)))
    outline(art,64,0,5.23,4.21,3)
    for i in range(4):
        arc = sector(6.43,7.46,.16,pi/2-.16,16)
        art.append((2,move(arc,64,0,i*pi/2)))
    return art


def rib_ink():
    art = []
    for x in (-26,-14,-2,10,22):
        for j in (-1,0,1):
            art.append((2 if j==0 else 3,move(rounded(1.38,6.5,.66,6),x,j*9.2)))
    return art


def colours(x,y,z,n):
    if z>PLATE_T+.01 or .03<abs(n.z)<.99:
        return 1
    return 0


PLATE_T = 3.2
CHAMFER = 0.45


def build_part():
    # Main tapered top deck + wider center battery pad
    deck = make_box(
        "TopDeck", 148.0, 40.0, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=7.0, chamfer_z_mm=CHAMFER, segs=8,
    )
    mid_pad = make_box(
        "MidPad", 94.0, 52.0, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=8.0, chamfer_z_mm=CHAMFER, segs=8,
    )
    bool_union(deck, mid_pad)

    # Subtle raised LiPo anti-slip ribs along top surface (0.8 mm tall)
    for rx in (-26.0, -14.0, -2.0, 10.0, 22.0):
        rib = make_box(
            "GripRib", 3.6, 36.0, 0.9,
            center_mm=(rx, 0.0, PLATE_T + 0.35),
            fillet_mm=1.0, chamfer_z_mm=0.25, segs=4,
        )
        bool_union(deck, rib)

    # 8 x M3 standoff mounting holes (front, mid 30.5 mm, rear)
    standoff_coords = [
        (-58.0, -13.0), (-58.0, 13.0),
        (-15.25, -18.5), (-15.25, 18.5),
        (15.25, -18.5), (15.25, 18.5),
        (58.0, -13.0), (58.0, 13.0),
    ]
    for sx, sy in standoff_coords:
        h = make_cylinder("StandoffM3", 3.2, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=24)
        bool_diff(deck, h)

    # Front FPV camera cage keyway tab slots
    for sy in (-12.5, 12.5):
        tab_slot = make_slot("CamTab", 12.0, 3.2, PLATE_T + 4.0, center_mm=(-64.0, sy, PLATE_T * 0.5), segs=8, along="X")
        bool_diff(deck, tab_slot)

    # Dual LiPo battery strap slots
    for sx in (-36.0, 36.0):
        slot = make_slot("BatteryStrap", 26.0, 3.8, PLATE_T + 4.0, center_mm=(sx, 0.0, PLATE_T * 0.5), segs=10, along="Y")
        bool_diff(deck, slot)

    # Rear SMA/RP-SMA antenna mast bore (6.6 mm) + zip-tie slots
    bool_diff(deck, make_cylinder("SMABore", 6.6, PLATE_T + 4.0, center_mm=(64.0, 0.0, PLATE_T * 0.5), segs=28))
    for sy in (-8.5, 8.5):
        zt = make_slot("ZipSlot", 6.0, 2.4, PLATE_T + 4.0, center_mm=(50.0, sy, PLATE_T * 0.5), segs=6, along="X")
        bool_diff(deck, zt)

    # Front GoPro/action-cam mount relief slots
    for sy in (-6.0, 6.0):
        act = make_slot("ActionSlot", 14.0, 3.4, PLATE_T + 4.0, center_mm=(-48.0, sy, PLATE_T * 0.5), segs=8, along="X")
        bool_diff(deck, act)

    return finish(deck,"QuadcopterTopCameraPlate",(CARBON,SLATE,ORANGE,SAND),
                  colours,skins=[(2,PLATE_T,1,deck_ink()),(2,4,1,rib_ink()),
                                 (2,0,-1,deck_ink())])
