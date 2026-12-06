"""p014: 2020 Aluminum Extrusion Corner Gusset (40 x 40 x 20 mm, 6 mm T-slot keys + M5 slots)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_slot,
    transform_obj,
)


def build_part():
    # Base 40 x 40 x 20 mm right-triangle gusset body (extrusion contact along Z=0 and Y=+20)
    gusset = make_box(
        "GussetBlock", 20.0, 40.0, 40.0,
        center_mm=(0.0, 0.0, 20.0),
        fillet_mm=1.2, chamfer_z_mm=0.5, segs=6,
    )

    # Slice the 45-degree diagonal hypotenuse face leaving sturdy 8 mm mounting flanges at both ends
    diag = make_box("HypotenuseCut", 30.0, 60.0, 60.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(diag, rotate_deg=(-45.0, 0.0, 0.0), translate_mm=(0.0, -16.0, 38.0))
    bool_diff(gusset, diag)

    # Carve central pocket behind the side reinforcement webs (leaving 3.6 mm twin side gusset walls)
    pocket = make_box(
        "InnerPocket", 12.8, 34.0, 34.0,
        center_mm=(0.0, -4.5, 24.5),
        fillet_mm=1.0, segs=4,
    )
    bool_diff(gusset, pocket)

    # Bottom 2020 T-slot alignment keyway tab protruding 1.6 mm down (5.8 mm wide for 6 mm V/T-slot)
    bot_key = make_box(
        "BottomTSlotKey", 5.8, 32.0, 1.8,
        center_mm=(0.0, 0.0, -0.8),
        fillet_mm=0.5, chamfer_z_mm=0.35, segs=4,
    )
    bool_union(gusset, bot_key)

    # Vertical 2020 T-slot alignment keyway tab protruding 1.6 mm on +Y face (5.8 mm wide)
    vert_key = make_box(
        "VertTSlotKey", 5.8, 1.8, 32.0,
        center_mm=(0.0, 20.8, 20.0),
        fillet_mm=0.5, chamfer_z_mm=0.35, segs=4,
    )
    bool_union(gusset, vert_key)

    # Horizontal M5 oblong mounting slot through bottom leg (12 x 5.4 mm)
    bot_slot = make_slot("BottomM5", 12.0, 5.4, 22.0, center_mm=(0.0, -5.0, 2.0), segs=12, along="Y")
    bool_diff(gusset, bot_slot)

    # Vertical M5 oblong mounting slot through +Y leg (12 x 5.4 mm)
    vert_slot = make_slot("VertM5", 12.0, 5.4, 22.0, center_mm=(0.0, 18.0, 25.0), segs=12, axis="Y", along="Z")
    bool_diff(gusset, vert_slot)

    finalize_part(gusset, "Extrusion2020CornerGusset", "signal_orange_petg", uv_scale=9.0)
    return gusset
