"""FPV Micro Camera Cage Mount. Original by ~bench-fab-smith.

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


def cheek_ink():
    art = []
    outline(art,-2,15,2.54,1.68,1)
    outline(art,-2,15,2.40,2.06,3)
    a = radians(28)
    x,y = 5.5*cos(a)-19.5*sin(a),5.5*sin(a)+19.5*cos(a)
    for c,l,w in ((1,13.25,4.65),(0,12.1,3.5)):
        art.append((c,move(slot_shape(l,w,"X",32),x,y,a)))
    for i in range(4):
        motif = rounded(1.22,10.5-1.62*i,.54,7)
        art.append((2 if i else 3,move(motif,3.1+2.27*i,17.2,.12)))
    art.append((1,move(rounded(13.7,1.04,.39,8),-1.12,9.4)))
    return art


def crown():
    art = []
    for c,w,h in ((1,22,7.8),(0,19.72,5.56)):
        art.append((c,move(rounded(w,h,h/2-.18,12),0,-5)))
    for s in (-1,1):
        for j in range(3):
            art.append((2 if j else 3,move(rounded(1.07,3.2,.44,6),s*(2.65+j*2.16),-5)))
    art.append((1,move(rounded(18.6,1.66,.74,8),0,11)))
    return art


def brow_ink():
    art = [(1,move(ring(.94,32),27.75,0))]
    for side in (-1,1):
        art.append((3,move(rounded(.96,5.84,.46,8),27.75,side*5.31)))
    return art


def sole_ink():
    art = []
    for j in range(4):
        stroke = move(sector(8.12,9.46,.12,pi/2-.12,24),0,0,j*pi/2)
        art.append((2,stroke))
        t = j*pi/2
        x,y = polar(9.03,t)
        art.append((3,move(rounded(3.01,.93,.36,6),x,y,t)))
    for sx in (-1,1):
        for sy in (-1,1):
            outline(art,14.5*sx,9*sy,3.38,2.31,3,1)
        art.append((2,move(rounded(1.43,8.6,.64,8),14.50*sx,0)))
    return art


def colours(x,y,z,n):
    if z<4.01:
        return 1
    if abs(n.x)>.99 and abs(x)<10:
        return 2
    if .12<abs(n.z)<.94:
        return 1
    return 0


def build_part():
    # Base mounting plate with 28 mm standoff ears
    cage = make_box(
        "BasePlate", 38.0, 32.0, 4.0,
        center_mm=(0.0, 0.0, 2.0),
        fillet_mm=4.0, chamfer_z_mm=0.45, segs=8,
    )

    # Left and right protective camera cheek plates (19.6 mm clear inner gap for 19 mm micro cam)
    for sx in (-12.3, 12.3):
        cheek = make_box(
            "SideCheek", 5.0, 28.0, 28.0,
            center_mm=(sx, 0.0, 16.0),
            fillet_mm=2.0, chamfer_z_mm=0.5, segs=6,
        )
        bool_union(cage, cheek)

    # Top lens-guard protective brow bar
    brow = make_box(
        "LensBrow", 29.6, 12.0, 4.5,
        center_mm=(0.0, -5.0, 27.75),
        fillet_mm=2.0, chamfer_z_mm=0.5, segs=6,
    )
    bool_union(cage, brow)

    # Rear stabilizing bridge bar
    rear_bar = make_box(
        "RearBridge", 29.6, 6.0, 5.0,
        center_mm=(0.0, 11.0, 27.5),
        fillet_mm=1.5, chamfer_z_mm=0.4, segs=6,
    )
    bool_union(cage, rear_bar)

    # M2 camera pivot holes + slotted uptilt adjustment tracks through both cheeks
    pivot = make_cylinder("CamPivotM2", 2.3, 36.0, center_mm=(0.0, -2.0, 15.0), segs=24, axis="X")
    bool_diff(cage, pivot)

    tilt_slot = make_slot("TiltSlotM2", 11.0, 2.4, 36.0, center_mm=(0.0, 5.5, 19.5), segs=10, axis="X", along="Y")
    transform_obj(tilt_slot, rotate_deg=(28.0, 0.0, 0.0))
    bool_diff(cage, tilt_slot)

    # Base standoff M3 mounting holes (28 mm X spacing, 18 mm Y spacing)
    for sx in (-14.5, 14.5):
        for sy in (-9.0, 9.0):
            h = make_cylinder("BaseM3", 3.2, 10.0, center_mm=(sx, sy, 2.0), segs=24)
            bool_diff(cage, h)

    # Center weight-reduction & lens cooling cutout in base plate
    bool_diff(cage, make_slot("BaseVent", 14.0, 14.0, 10.0, center_mm=(0.0, 0.0, 2.0), segs=12, along="X"))

    # Sloped front lens chamfer cut for unobstructed 160-deg FOV
    lens_clear = make_cylinder("FOVClear", 17.5, 18.0, center_mm=(0.0, -14.0, 15.0), segs=32, axis="Y")
    bool_diff(cage, lens_clear)

    return finish(cage,"FPVMicroCameraCageMount",(ORANGE,CARBON,SLATE,SAND),colours,
                  layer=.16,skins=[(0,14.8,1,cheek_ink()),(0,-14.8,-1,cheek_ink()),
                                   (0,9.8,-1,cheek_ink()),(0,-9.8,1,cheek_ink()),
                                   (2,30,1,crown()),(2,0,-1,sole_ink()),
                                   (1,-11,-1,brow_ink())])
