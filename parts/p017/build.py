"""GPS & Compass Folding Mast Pedestal. Original by ~studio-vet-gamma-r2.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
import math
from kit.lib.cad import (
    apply_bevel,
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)
from kit.lib.materials import get_material
from math import cos, pi, radians, sin, tau
from mathutils import Matrix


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
    for sx in (-1,1):
        x = sx*10
        for y in (15,35):
            outline(art,x,y,3.76,3.34,2)
        for c,w,h in ((3,3.48,5.28),(0,2.48,4.28)):
            art.append((c,move(slot_shape(h,w),sx*4.6,22)))
        art.append((1,move(rounded(1.1,10,.5,6),x,25)))
    for c,w,h in ((2,10.6,7.0),(0,9,5.4)):
        art.append((c,move(slot_shape(w,h,"X"),0,29)))
    for i in range(3):
        art.append((3 if i==1 else 1,move(rounded(1.19,3.46,.54,6),(i-1)*2.55,35.75)))
    return art


def eye_ink():
    art = []
    outline(art,0,PIVOT_Z,4.72,3.68,2,n=64)
    for j in range(4):
        arc = sector(5.03,5.46,.1,pi/2-.1,20)
        art.append((3,move(arc,0,PIVOT_Z,j*pi/2)))
    return art


def arm_ink():
    art = []
    for s in (-1,1):
        x = s*3.02
        for c,w,h in ((1,2.76,11.56),(0,1.36,10.15)):
            art.append((c,move(rounded(w,h,w/2-.08,9),x,-17.94)))
    for j in range(2):
        art.append((3 if j else 1,move(rounded(8.72,1.03,.46,6),0,-5.90+2.31*j)))
    return art


def foot_tint(x,y,z,n):
    if abs(z-2.0)<.004 and n.z>.99:
        return 3
    if abs(y)<4 and abs(n.x)>.999 and abs(x)<9.75:
        return 3
    if .05<abs(n.z)<.985:
        return 1
    return 0


def arm_tint(x,y,z,n):
    if -10.51<y<-7.49:
        return 1
    if abs(x-5)<.004 and n.x>.99:
        return 3
    if abs(x)<.51 and y<-11:
        return 1
    if .05<abs(n.z)<.985 and y<-1:
        return 2
    return 0


PIVOT_Z = 6.5            # knuckle radius == pivot height, so the folded arm sits on the bed
KNUCKLE_W = 12.0         # swing arm / knuckle width (X)
SIDE_GAP = 0.4           # print-in-place clearance between knuckle and clevis ears
EAR_T = 4.0              # clevis ear thickness
EAR_IN = KNUCKLE_W * 0.5 + SIDE_GAP
EAR_OUT = EAR_IN + EAR_T
FRONT_GAP = 0.4          # clearance between knuckle nose and stop wall / base plate
PLATE_T = 3.0
PLATE_W = 29.0
PLATE_Y0 = PIVOT_Z + FRONT_GAP          # 6.9 mm
PLATE_Y1 = 40.0
STACK = 20.0
STACK_Y = 25.0                          # stack pattern centre (holes at Y = 15 and 35)
M3_CLEAR = 3.3
M3_HEAD_CB = 6.2
WALL_T = 3.0
WALL_H = 16.0
ARM_LEN = 27.0                          # from pivot to arm tip (along -Y when folded)
TUBE_BORE = 4.2                         # 4 mm carbon tube + 0.2 mm print allowance
TUBE_Z = 5.5                            # bore axis height when folded
SOCKET_DEPTH = 18.0
SLIT_W = 1.0
M2_CLEAR = 2.3
M2_PILOT = 1.8
M2_HEAD_CB = 4.4


def _translate(obj, dx_mm, dy_mm, dz_mm):
    obj.data.transform(Matrix.Translation((dx_mm * 0.001, dy_mm * 0.001, dz_mm * 0.001)))


def _bbox_mm(obj):
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return (
        (min(xs) * 1000.0, max(xs) * 1000.0),
        (min(ys) * 1000.0, max(ys) * 1000.0),
        (min(zs) * 1000.0, max(zs) * 1000.0),
    )


def _smooth_by_angle(obj, angle_deg=32.0):
    """Smooth-shade curved surfaces while keeping crisp CAD edges sharp."""
    mesh = obj.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(angle_deg))


def build_pedestal():
    plate = make_box(
        "BasePlate", PLATE_W, PLATE_Y1 - PLATE_Y0, PLATE_T,
        center_mm=(0.0, 0.5 * (PLATE_Y0 + PLATE_Y1), PLATE_T * 0.5),
        fillet_mm=4.0, segs=8,
    )

    # Hinge clevis ears: D-profile (rounded rear around the pivot, flat front into the wall)
    for side in (-1.0, 1.0):
        ex = side * (EAR_IN + EAR_T * 0.5)
        ear_round = make_cylinder("EarRound", 2.0 * PIVOT_Z, EAR_T, center_mm=(ex, 0.0, PIVOT_Z), segs=56, axis="X")
        ear_web = make_box(
            "EarWeb", EAR_T, PLATE_Y0 + WALL_T, 2.0 * PIVOT_Z,
            center_mm=(ex, 0.5 * (PLATE_Y0 + WALL_T), PIVOT_Z),
        )
        bool_union(ear_round, ear_web)
        bool_union(plate, ear_round)

    # Upright stop wall spanning the clevis
    wall = make_box(
        "StopWall", 2.0 * EAR_OUT, WALL_T, WALL_H,
        center_mm=(0.0, PLATE_Y0 + WALL_T * 0.5, WALL_H * 0.5),
    )
    bool_union(plate, wall)

    # Front gusset ribs behind the stop wall (they also form a cable channel)
    for gx in (-4.2, 4.2):
        rib = make_box("WallRib", 3.0, 8.0, WALL_H - 2.0, center_mm=(gx, PLATE_Y0 + WALL_T + 3.0, (WALL_H - 2.0) * 0.5))
        trim = make_box("RibTrim", 6.0, 30.0, 30.0)
        trim.data.transform(Matrix.Rotation(math.radians(-50.0), 4, "X"))
        _translate(trim, gx, PLATE_Y0 + WALL_T + 13.0, WALL_H + 3.5)
        bool_diff(rib, trim)
        bool_union(plate, rib)

    # Crisp printable chamfers on every hard edge (bed edges included: elephant-foot relief)
    apply_bevel(plate, width_mm=0.5, segments=1, angle_deg=40.0)

    # M3 pivot bore through both ears + nylock hex pocket on the -X ear
    bool_diff(plate, make_cylinder("PivotM3", M3_CLEAR, 2.0 * EAR_OUT + 4.0, center_mm=(0.0, 0.0, PIVOT_Z), segs=32, axis="X"))
    hex_nut = make_cylinder("NylockPocket", 6.5, 5.0, center_mm=(-EAR_OUT, 0.0, PIVOT_Z), segs=6, axis="X")
    hex_nut.data.transform(Matrix.Translation((0.0, 0.0, -PIVOT_Z * 0.001)))
    hex_nut.data.transform(Matrix.Rotation(math.radians(30.0), 4, "X"))
    hex_nut.data.transform(Matrix.Translation((0.0, 0.0, PIVOT_Z * 0.001)))
    bool_diff(plate, hex_nut)
    # Shallow socket-head seat on the +X ear
    bool_diff(plate, make_cylinder("HeadSeat", 6.0, 2.0, center_mm=(EAR_OUT, 0.0, PIVOT_Z), segs=32, axis="X"))

    # Cable notch through the top of the stop wall
    notch = make_slot("WallCableNotch", 9.0, 5.0, 10.0, center_mm=(0.0, PLATE_Y0 + WALL_T * 0.5, WALL_H), segs=12, axis="Y", along="Y")
    bool_diff(plate, notch)

    # 20 x 20 mm M3 stack holes with socket-head counterbores
    for sx in (-STACK * 0.5, STACK * 0.5):
        for sy in (STACK_Y - STACK * 0.5, STACK_Y + STACK * 0.5):
            bool_diff(plate, make_cylinder("StackM3", M3_CLEAR, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=28))
            bool_diff(plate, make_cylinder("StackCB", M3_HEAD_CB, 2.0, center_mm=(sx, sy, PLATE_T), segs=36))

    # Twin zip-tie strain-relief slots (for 2.5 mm ties) straddling the GPS lead
    for zx in (-4.6, 4.6):
        bool_diff(plate, make_slot("ZipTieSlot", 3.6, 1.8, PLATE_T + 4.0, center_mm=(zx, STACK_Y - 3.0, PLATE_T * 0.5), segs=8, along="Y"))

    # GPS lead pass-through down into the frame
    bool_diff(plate, make_slot("CablePass", 8.0, 4.4, PLATE_T + 4.0, center_mm=(0.0, STACK_Y + 4.0, PLATE_T * 0.5), segs=12, along="X"))

    return plate


def build_swing_arm():
    # Flat arm body (folded along -Y) with a rounded tip; square root block where the knuckle takes over
    arm = make_box(
        "ArmBody", KNUCKLE_W, ARM_LEN - 3.0, 2.0 * PIVOT_Z,
        center_mm=(0.0, -0.5 * (ARM_LEN + 3.0), PIVOT_Z), fillet_mm=3.0, segs=10,
    )
    root = make_box("ArmRoot", KNUCKLE_W, PIVOT_Z, 2.0 * PIVOT_Z, center_mm=(0.0, -0.5 * PIVOT_Z, PIVOT_Z))
    bool_union(arm, root)
    knuckle = make_cylinder("Knuckle", 2.0 * PIVOT_Z, KNUCKLE_W, center_mm=(0.0, 0.0, PIVOT_Z), segs=64, axis="X")
    bool_union(arm, knuckle)

    apply_bevel(arm, width_mm=0.5, segments=1, angle_deg=40.0)

    # M3 pivot bore
    bool_diff(arm, make_cylinder("KnucklePivot", M3_CLEAR, KNUCKLE_W + 4.0, center_mm=(0.0, 0.0, PIVOT_Z), segs=32, axis="X"))

    # 4.2 mm carbon tube socket with a lead-in chamfer at the mouth
    sock_y = -ARM_LEN + SOCKET_DEPTH * 0.5 - 1.0
    bool_diff(arm, make_cylinder("TubeSocket", TUBE_BORE, SOCKET_DEPTH + 2.0, center_mm=(0.0, sock_y, TUBE_Z), segs=40, axis="Y"))
    bool_diff(arm, make_cylinder("TubeLeadIn", TUBE_BORE + 1.2, 1.2, center_mm=(0.0, -ARM_LEN, TUBE_Z), segs=40, axis="Y", chamfer_mm=0.4))

    # Split-collar clamp slit (vertical when printed, so it prints without bridging)
    slit_len = SOCKET_DEPTH - 2.0
    slit = make_box(
        "ClampSlit", SLIT_W, slit_len + 1.0, 2.0 * PIVOT_Z,
        center_mm=(0.0, -ARM_LEN + (slit_len - 1.0) * 0.5, TUBE_Z + PIVOT_Z),
    )
    bool_diff(arm, slit)

    # Twin M2 pinch screws across the slit: clearance + head seat on +X, pilot on -X
    screw_z = TUBE_Z + TUBE_BORE * 0.5 + 2.0
    for sy in (-ARM_LEN + 4.5, -ARM_LEN + 12.5):
        bool_diff(arm, make_cylinder("M2Clear", M2_CLEAR, KNUCKLE_W * 0.5 + 1.0, center_mm=(KNUCKLE_W * 0.25 + 0.5, sy, screw_z), segs=24, axis="X"))
        bool_diff(arm, make_cylinder("M2Pilot", M2_PILOT, 5.0, center_mm=(-2.5, sy, screw_z), segs=24, axis="X"))
        bool_diff(arm, make_cylinder("M2Head", M2_HEAD_CB, 2.0, center_mm=(KNUCKLE_W * 0.5, sy, screw_z), segs=28, axis="X"))

    # Zip-tie groove wrapped around the arm (GPS lead strain relief at the mast foot)
    groove_y = -9.0
    for gz in (-0.2, 2.0 * PIVOT_Z + 0.2):
        bool_diff(arm, make_box("TieGrooveTB", KNUCKLE_W + 2.0, 3.0, 1.8, center_mm=(0.0, groove_y, gz)))
    for gx in (-KNUCKLE_W * 0.5 - 0.2, KNUCKLE_W * 0.5 + 0.2):
        bool_diff(arm, make_box("TieGrooveSide", 1.8, 3.0, 2.0 * PIVOT_Z + 2.0, center_mm=(gx, groove_y, PIVOT_Z)))

    return arm


def build_part():
    pedestal = build_pedestal()
    arm = build_swing_arm()

    # Remember the assembled (print-in-place) layout before finalize_part re-centres each shell
    (px0, px1), (py0, py1), _ = _bbox_mm(pedestal)
    (ax0, ax1), (ay0, ay1), _ = _bbox_mm(arm)
    gx = 0.5 * (min(px0, ax0) + max(px1, ax1))
    gy = 0.5 * (min(py0, ay0) + max(py1, ay1))
    ped_off = (0.5 * (px0 + px1) - gx, 0.5 * (py0 + py1) - gy)
    arm_off = (0.5 * (ax0 + ax1) - gx, 0.5 * (ay0 + ay1) - gy)

    finish(pedestal,"GPSMastPedestal",(CARBON,SLATE,ORANGE,SAND),foot_tint,
           skins=[(2,3,1,deck_ink()),(0,EAR_OUT,1,eye_ink()),(0,-EAR_OUT,-1,eye_ink())])
    finish(arm,"GPSMastSwingArm",(ORANGE,CARBON,SLATE,SAND),arm_tint,
           skins=[(2,13,1,arm_ink())])

    # Restore both shells to their shared assembled frame (centred on the combined footprint)
    _translate(pedestal, ped_off[0], ped_off[1], 0.0)
    _translate(arm, arm_off[0], arm_off[1], 0.0)

    for obj in (pedestal, arm):
        _smooth_by_angle(obj)
    return pedestal
