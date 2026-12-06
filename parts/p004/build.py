"""p004: FPV Micro Camera Cage Mount (38 x 32 x 30 mm, 19 mm micro camera M2 tilt slots)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
    transform_obj,
)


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

    finalize_part(cage, "FPVMicroCameraCageMount", "signal_orange_petg", uv_scale=8.0)
    return cage
