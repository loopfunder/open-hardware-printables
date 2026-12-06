"""p002: 5-Inch Quadcopter Top Camera Plate (148 x 52 x 3.2 mm, M3 standoffs & LiPo grip deck)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)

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

    finalize_part(deck, "QuadcopterTopCameraPlate", "matte_carbon_pla", uv_scale=8.0)
    return deck
