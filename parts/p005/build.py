"""Gridfinity 2x1 Utility Storage Bin. Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, bool_union, finalize_part
from kit.lib.materials import get_material
from math import cos, pi, radians, sin, sqrt, tau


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


def grid_shell(depth, rows):
    # Keep the 42 mm foot pitch and the existing stepped foot clearances.
    profile = [(4.8,0),(6.5,0),(6.84,.32),(7.76,.32),(8.1,0),
               (34.65,0),(35.05,.36),(36.30,.36),(36.70,0),
               (39.27,0),(RIM,.16),(RIM+.33,.16),(RIM+.56,0),
               (41.63,0),(41.89,.16),(42,.39)]
    tray = loft("Stacking shell",[(z,rounded(83.5-2*d,depth-2*d,3.8-d,10))
                                  for z,d in profile])
    foot = [(0,35.6,1.6),(.8,37.2,2.2),(2.6,37.2,2.2),
            (4.8,41.5,3.8),(5.65,40.8,3.6)]
    for x in (-21,21):
        for y in rows:
            cell = loft("Foot",[(z,rounded(w,w,r,10)) for z,w,r in foot],
                        lambda u,v,h:(x+u,y+v,h))
            bool_union(tray,cell)
            for i in (-13,13):
                for j in (-13,13):
                    if len(rows)>1 and (abs(x+i)<25 or abs(y+j)<25):
                        continue
                    bore(tray,x+i,y+j,[(-1,3.36),(0,3.36),(.26,3.1),(2.2,3.1)],36)
    return tray


def grip_and_label(bin_obj, rows, depth):
    front = lambda x,z,h:(x,h,z)
    y = -depth/2
    # Flat label recess keeps applied labels within the outer envelope.
    label = [(y-1,0),(y,0),(y+.19,.19),(y+.40,.19)]
    seat = loft("Label recess",[(h,move(rounded(50-2*b,13-2*b,2-b,8),10,21))
                                for h,b in label],front)
    bool_diff(bin_obj,seat)
    two = [(-2,2.45),(-1.46,3),(1.44,3),(2,2.45),(2,.32),(1.52,-.17),
           (-1.13,-.97),(-1.13,-2.11),(2,-2.11),(2,-3),(-2,-3),(-2,-.82),
           (-1.60,-.30),(1.13,.56),(1.13,2.11),(-2,2.11)]
    times = [(-1.8,1.2),(-1.18,1.82),(0,.66),(1.18,1.82),(1.8,1.2),(.66,0),
             (1.8,-1.2),(1.18,-1.82),(0,-.66),(-1.18,-1.82),(-1.8,-1.2),(-.66,0)]
    one = [(-1.78,1.96),(-.44,3),(.48,3),(.48,-2.11),(1.75,-2.11),
           (1.75,-3),(-1.75,-3),(-1.75,-2.11),(-.44,-2.11),(-.44,1.96),(-1.32,1.28)]
    for j,path in enumerate((two,times,one if rows==1 else two)):
        inset(bin_obj,move(path,-33+j*6,21),y-1,y+.40,front)
    for side in (-1,1):
        for i in range(-3,4):
            # Ease both edges of each finger flute.
            rows = [(41.31,-.12),(41.43,0),(41.55,0),(41.84,.29)]
            length = 18.5-abs(i)*1.72
            blade = [(h,move(rounded(2.08+2*b,length+2*b,.97+b,6),i*4.25,21))
                     for h,b in rows]
            bool_diff(bin_obj,loft("Grip",blade,lambda u,v,h:(side*h,u,v)))


def bin_finish(x,y,z,n):
    if z<6.50 or abs(x)>41.28 and abs(x)<41.33 and abs(n.x)>.999:
        return 1
    if 35.04<z<36.31 and (abs(x)>39.70 or abs(y)>DEPTH/2-2.05):
        return 2
    if abs(y+DEPTH/2-.40)<.003 and abs(n.y)>.99:
        return 2 if x<-16 else 3
    if abs(z-37.10)<.003 and n.z>.99:
        return 3
    if z>RIM-.003:
        return 1
    return 0


DEPTH = 41.5
RIM = 39.6


def scoop():
    # Roll the front wall into the 8 mm floor with one continuous radius.
    sections = []
    for z in [8,8.04,8.16,8.38,8.69,9.08,9.54,10.0,10.4,11,12,13,14,15,16,17,18,19]:
        t = z-8
        inset_d = 2.4-sqrt(2.4**2-(2.4-min(t,2.4))**2)
        rear = 18.25-inset_d
        front = -7.25-sqrt(11**2-(11-t)**2)
        path = rounded(78.5-2*inset_d,rear-front,2.68-inset_d,9)
        sections.append((z,move(path,0,(rear+front)/2)))
    # A short ledge supports the next bin's feet beneath the 38.6 mm opening.
    for z,w,d,r in [(38.12,78.5,36.5,2.68),(RIM,76.5,34.5,1.68),
                    (RIM,80.6,38.6,3),(41.74,80.6,38.6,3),(42.10,81.3,39.3,3.35),
                    (44,81.3,39.3,3.35)]:
        sections.append((z,rounded(w,d,r,9)))
    return loft("Finger sweep",sections)


def build_part():
    tray = grid_shell(DEPTH,(0,))
    bool_diff(tray,scoop())
    grip_and_label(tray,1,DEPTH)
    return finish(tray,"Gridfinity2x1UtilityBin",(SLATE,CARBON,ORANGE,SAND),bin_finish)
