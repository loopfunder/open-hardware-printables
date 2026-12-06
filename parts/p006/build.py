"""p006: Gridfinity 2x2 Divided Parts Bin (83.5 x 83.5 x 42.0 mm, 4-cell organizer + label ledges)."""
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
    # 2x2 Gridfinity baseplate cells (42 mm grid pitch)
    bin_obj = _gridfinity_foot(-21.0, -21.0)
    for cx, cy in ((21.0, -21.0), (-21.0, 21.0), (21.0, 21.0)):
        bool_union(bin_obj, _gridfinity_foot(cx, cy))

    # Main 2x2 outer body
    body = make_box(
        "BinBody", 83.5, 83.5, 37.2,
        center_mm=(0.0, 0.0, 23.4),
        fillet_mm=3.8, chamfer_z_mm=0.45, segs=8,
    )
    bool_union(bin_obj, body)

    # 4 distinct recessed compartments (leaving 2.4 mm outer walls & 2.4 mm internal cross-divider)
    for qx in (-19.8, 19.8):
        for qy in (-19.8, 19.8):
            cell = make_box(
                "CellCavity", 37.2, 37.2, 38.0,
                center_mm=(qx, qy, 27.0),
                fillet_mm=2.5, chamfer_z_mm=0.0, segs=6,
            )
            bool_diff(bin_obj, cell)

    # Top stacking rim step around perimeter
    lip_step = make_box(
        "LipStep", 80.5, 80.5, 3.0,
        center_mm=(0.0, 0.0, 41.2),
        fillet_mm=3.0, chamfer_z_mm=0.0, segs=6,
    )
    bool_diff(bin_obj, lip_step)

    # Front & rear chamfered label shelves protruding cleanly inside the top edge
    for ly in (-34.5, 5.2):
        shelf = make_box(
            "LabelShelf", 78.6, 8.0, 2.6,
            center_mm=(0.0, ly, 36.2),
            fillet_mm=0.6, chamfer_z_mm=0.5, segs=4,
        )
        bool_union(bin_obj, shelf)

    # 4 corner magnet sockets (6.2 mm dia x 2.2 mm deep) on each outer corner cell
    for fx in (-21.0, 21.0):
        for fy in (-21.0, 21.0):
            for mx in (-13.0, 13.0):
                for my in (-13.0, 13.0):
                    if abs(fx + mx) > 25.0 and abs(fy + my) > 25.0:
                        mag = make_cylinder("MagHole", 6.2, 4.4, center_mm=(fx + mx, fy + my, 0.0), segs=24)
                        bool_diff(bin_obj, mag)

    finalize_part(bin_obj, "Gridfinity2x2DividedBin", "warm_sand_pla", uv_scale=6.0)
    return bin_obj
