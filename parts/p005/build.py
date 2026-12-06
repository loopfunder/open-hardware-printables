"""p005: Gridfinity 2x1 Utility Storage Bin (83.5 x 41.5 x 42.0 mm, 42 mm pitch + 6 mm magnet sockets)."""
from kit.lib.cad import (
    MM,
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_lofted_solid,
    rounded_rect_2d,
)


def _gridfinity_foot(cx_mm: float, cy_mm: float):
    """Build one authentic 41.5 x 41.5 mm stepped Gridfinity base foot (0 to 5.0 mm Z)."""
    def ring(s_mm, r_mm):
        pts = rounded_rect_2d(s_mm, s_mm, r_mm, segs=6)
        return [(cx_mm + x / MM, cy_mm + y / MM) for (x, y) in pts]

    return make_lofted_solid(
        "GFFoot",
        [
            (0.0, ring(35.6, 1.6)),
            (0.8, ring(37.2, 2.2)),
            (2.6, ring(37.2, 2.2)),
            (4.8, ring(41.5, 3.8)),
            (5.6, ring(41.5, 3.8)),
        ],
    )


def build_part():
    # Two 42 mm pitch Gridfinity baseplate feet
    bin_obj = _gridfinity_foot(-21.0, 0.0)
    bool_union(bin_obj, _gridfinity_foot(21.0, 0.0))

    # Main 2x1 outer body shell (83.5 x 41.5 mm, z = 4.8 to 40.0 mm)
    body = make_box(
        "BinBody", 83.5, 41.5, 35.4,
        center_mm=(0.0, 0.0, 22.5),
        fillet_mm=3.8, chamfer_z_mm=0.35, segs=8,
    )
    bool_union(bin_obj, body)

    # Top stacking lip flange (z = 39.2 to 42.0 mm)
    lip_outer = make_box(
        "StackLip", 83.5, 41.5, 3.0,
        center_mm=(0.0, 0.0, 40.5),
        fillet_mm=3.8, chamfer_z_mm=0.5, segs=8,
    )
    bool_union(bin_obj, lip_outer)

    # Hollow interior cavity (2.4 mm walls, solid 7.5 mm floor over baseplate feet)
    cavity = make_box(
        "Cavity", 78.5, 36.5, 38.0,
        center_mm=(0.0, 0.0, 27.0),
        fillet_mm=2.6, chamfer_z_mm=0.0, segs=8,
    )
    bool_diff(bin_obj, cavity)

    # Stepped inner lip relief for Gridfinity bin stacking
    lip_step = make_box(
        "LipStep", 80.6, 38.6, 3.2,
        center_mm=(0.0, 0.0, 41.2),
        fillet_mm=3.0, chamfer_z_mm=0.0, segs=8,
    )
    bool_diff(bin_obj, lip_step)

    # Interior finger-scoop ramp on front wall (-Y) for small hardware pickup
    scoop_block = make_box(
        "ScoopFill", 78.8, 12.0, 12.0,
        center_mm=(0.0, -13.0, 13.5),
        fillet_mm=1.2, chamfer_z_mm=0.0, segs=4,
    )
    scoop_cyl = make_cylinder(
        "ScoopArc", 22.0, 82.0,
        center_mm=(0.0, -7.2, 19.2),
        segs=36, axis="X",
    )
    bool_diff(scoop_block, scoop_cyl)
    bool_union(bin_obj, scoop_block)

    # 8 x 6.2 mm diameter x 2.2 mm deep bottom magnet sockets (4 per foot, 26 mm pitch)
    for fx in (-21.0, 21.0):
        for mx in (-13.0, 13.0):
            for my in (-13.0, 13.0):
                mag = make_cylinder(
                    "MagnetHole", 6.2, 4.4,
                    center_mm=(fx + mx, my, 0.0),
                    segs=28,
                )
                bool_diff(bin_obj, mag)

    finalize_part(bin_obj, "Gridfinity2x1UtilityBin", "slate_blue_pla", uv_scale=6.5)
    return bin_obj
