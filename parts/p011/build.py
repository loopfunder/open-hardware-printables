"""Knurled Rotary Encoder Knob (6mm D-Shaft). Original by ~bench-fab-smith.

CC0 maintainer revision. Dimensions in mm. The glTF shows suggested finishes.
The STL carries the same printable geometry without material assignments.
"""
import bmesh
import bpy
from kit.lib.cad import bool_diff, finalize_part, make_box, make_cylinder, make_slot
from kit.lib.materials import get_material
from math import atan2, cos, hypot, pi, radians, sin, tau


ORANGE = "signal_orange_petg"
CARBON = "matte_carbon_pla"
METAL = "anodized_gunmetal"
BRASS = "satin_brass"


def polar(r, angle):
    return r*cos(angle), r*sin(angle)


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


FLUTES = 28
HEIGHT = 19
BORE = 3.1
FLAT = 1.8


def profile(radius, depth, pointer):
    # Keep the pointer integral to the body, even next to the scallop roots.
    path = []
    n = FLUTES*8
    for i in range(n):
        a = tau*i/n
        r = radius + depth*cos(FLUTES*a)
        if pointer and abs(a-pi/2)<.112:
            edge = min(1,(.112-abs(a-pi/2))/.042)
            r = max(r,r+(pointer-r)*edge)
        path.append(polar(r,a))
    return path


def barrel():
    # One continuous turned body replaces intersecting skirt and flute solids.
    shape = [(0,12.60,0,0),(.52,13.0,0,0),(.84,13,0,13.1),
             (1.07,12.77,0,13.1),(1.66,12.77,0,13.1),(1.89,13,0,13.1),
             (2.31,13,0,13.1),(3.66,12.17,0,13.1),(4.27,11.36,0,13.1),
             (4.71,10.73,0,13.1),(5.35,10.63,.48,13.1),
             (16.62,10.38,.48,13.1),(17.06,10.28,.40,12.73),
             (17.84,9.91,0,10.64),(18.18,9.65,0,9.65),(18.86,8.61,0,0),
             (HEIGHT,8.13,0,0),(HEIGHT,7.60,0,0),(18.81,7.42,0,0),
             (18.81,6.86,0,0),(HEIGHT,6.68,0,0),(HEIGHT,6.10,0,0)]
    # A shallow dished crown follows a parabola, with its lowest point at 18.1 mm.
    for r in (5.75,5.1,4.4,3.5,2.5,1.5,.72):
        shape.append((18.1+.9*(r/6.10)**2,r,0,0))
    return loft("Knob",[(z,profile(r,d,p)) for z,r,d,p in shape])


def finish_knob(x,y,z,normal):
    r = hypot(x,y)
    if z > 17.38 and abs(x)<.91 and 2.03<y<9.56 and (z<18.08 or abs(normal.z)<.01):
        return 2
    if y>9.3 and abs(atan2(x,y))<.112 and 2.31<z<18.18:
        return 2
    if 1.07<z<1.66 or 6.85<r<7.44 and abs(z-18.81)<.002:
        return 3
    if 4.70<z<17.85 or r<3.26 and z<14:
        return 1
    return 0


def build_part():
    grip = barrel()
    # The underside keeps the original 6.2 mm clearance, D flat and 14 mm socket depth.
    tool = make_cylinder("D shaft",2*BORE,16,center_mm=(0,0,6),segs=64)
    bool_diff(tool,make_box("Key",8,3,20,center_mm=(0,FLAT+1.5,6)))
    bool_diff(grip,tool)
    bool_diff(grip,make_slot("Index",7.5,1.8,3,center_mm=(0,5.8,18.96),segs=14,along="Y"))
    return finish(grip,"KnurledRotaryEncoderKnob",(METAL,CARBON,ORANGE,BRASS),
                  finish_knob,layer=.12)
