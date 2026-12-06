"""p001: 5-Inch Quadcopter Main Bottom Plate (156 x 156 x 4.0 mm, M3 30.5x30.5 & 20x20 FC stacks)."""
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

    # Four diagonal X-frame arm root tabs extending to 156 x 156 mm envelope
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

    finalize_part(plate, "QuadcopterMainBottomPlate", "matte_carbon_pla", uv_scale=8.0)
    return plate
