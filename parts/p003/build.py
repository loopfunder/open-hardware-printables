"""p003: 5-Inch Quadcopter Motor Arm Strut (112 x 28 x 6.0 mm, 16x16 M3 motor pattern)."""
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

ARM_T = 6.0
CHAMFER = 0.7


def build_part():
    # Main structural beam
    beam = make_box(
        "ArmBeam", 88.0, 18.0, ARM_T,
        center_mm=(0.0, 0.0, ARM_T * 0.5),
        fillet_mm=5.0, chamfer_z_mm=CHAMFER, segs=8,
    )

    # Rounded motor mount bell pad at +X end (28 mm diameter)
    motor_pad = make_cylinder(
        "MotorPad", 28.0, ARM_T,
        center_mm=(42.0, 0.0, ARM_T * 0.5),
        segs=40, chamfer_mm=CHAMFER,
    )
    bool_union(beam, motor_pad)

    # Reinforced frame-root mounting pad at -X end
    root_pad = make_box(
        "RootPad", 28.0, 22.0, ARM_T,
        center_mm=(-42.0, 0.0, ARM_T * 0.5),
        fillet_mm=5.5, chamfer_z_mm=CHAMFER, segs=8,
    )
    bool_union(beam, root_pad)

    # Central brushless motor shaft / C-clip clearance bore (8.2 mm)
    bool_diff(beam, make_cylinder("MotorCenterBore", 8.2, ARM_T + 4.0, center_mm=(42.0, 0.0, ARM_T * 0.5), segs=32))

    # 4 x radial M3 motor mounting slots on 16x16 to 19x19 mm bolt circle
    for angle in (45.0, 135.0, 225.0, 315.0):
        slot = make_slot("MotorSlot", 5.4, 3.2, ARM_T + 4.0, center_mm=(8.5, 0.0, ARM_T * 0.5), segs=10, along="X")
        transform_obj(slot, rotate_deg=(0.0, 0.0, angle), translate_mm=(42.0, 0.0, 0.0))
        bool_diff(beam, slot)

    # Dual M3 frame-root bolt holes (14 mm pitch)
    for rx in (-48.0, -34.0):
        bool_diff(beam, make_cylinder("RootM3", 3.2, ARM_T + 4.0, center_mm=(rx, 0.0, ARM_T * 0.5), segs=24))

    # Recessed I-beam weight-reduction channels (top and bottom, leaving 2.2 mm center web)
    for sx in (-12.0, 10.0):
        for z_pos in (ARM_T, 0.0):
            pocket = make_slot("WebPocket", 16.0, 9.0, 3.8, center_mm=(sx, 0.0, z_pos), segs=10, along="X")
            bool_diff(beam, pocket)

    # Through-hole zip-tie motor wire anchor slots
    for sy in (-5.5, 5.5):
        wire_slot = make_slot("WireTie", 6.5, 2.2, ARM_T + 4.0, center_mm=(24.0, sy, ARM_T * 0.5), segs=6, along="X")
        bool_diff(beam, wire_slot)

    finalize_part(beam, "QuadcopterMotorArmStrut", "signal_orange_petg", uv_scale=7.0)
    return beam
