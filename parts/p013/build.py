"""p013: NEMA-17 Stepper Motor L-Bracket Mount (54 x 54 x 52 mm, 31x31 M3 pattern + M5 base slots)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
    transform_obj,
)

WALL_T = 5.0


def build_part():
    # Horizontal slotted base flange (54 x 54 x 5.0 mm)
    bracket = make_box(
        "BaseFlange", 54.0, 54.0, WALL_T,
        center_mm=(0.0, 0.0, WALL_T * 0.5),
        fillet_mm=3.5, chamfer_z_mm=0.5, segs=6,
    )

    # Vertical NEMA-17 motor face flange (54 x 5.0 x 52.0 mm at Y = +24.5 mm)
    vert = make_box(
        "MotorFlange", 54.0, WALL_T, 52.0,
        center_mm=(0.0, 24.5, 26.0),
        fillet_mm=2.0, chamfer_z_mm=0.5, segs=6,
    )
    bool_union(bracket, vert)

    # Twin triangular structural side gusset ribs (X = +/- 24.5 mm)
    for gx in (-24.5, 24.5):
        gusset = make_box("Gusset", 5.0, 44.0, 44.0, center_mm=(gx, 4.0, 24.0), fillet_mm=0.6, segs=4)
        trim = make_box("GussetTrim", 12.0, 70.0, 70.0, center_mm=(0.0, 0.0, 0.0))
        transform_obj(trim, rotate_deg=(-44.0, 0.0, 0.0), translate_mm=(gx, -16.0, 46.0))
        bool_diff(gusset, trim)
        bool_union(bracket, gusset)

    # Genuine NEMA-17 central 22.5 mm pilot boss cutout on vertical flange (centered Z = 29.0 mm)
    pilot = make_cylinder("NEMA17Pilot", 22.5, 16.0, center_mm=(0.0, 24.5, 29.0), segs=40, axis="Y")
    bool_diff(bracket, pilot)

    # Genuine NEMA-17 31.0 x 31.0 mm M3 motor mounting holes (3.4 mm dia, centered Z = 29.0 mm)
    for mx in (-15.5, 15.5):
        for mz in (13.5, 44.5):
            bolt = make_cylinder("NEMA17M3", 3.4, 16.0, center_mm=(mx, 24.5, mz), segs=24, axis="Y")
            bool_diff(bracket, bolt)

    # Dual M5 oblong adjustment mounting slots on horizontal base flange (18 x 5.4 mm, 30 mm spacing)
    for sx in (-15.0, 15.0):
        slot = make_slot("BaseM5Slot", 18.0, 5.4, 12.0, center_mm=(sx, -6.0, WALL_T * 0.5), segs=12, along="Y")
        bool_diff(bracket, slot)

    # Central base lightening / cable routing slot
    bool_diff(bracket, make_slot("BaseVent", 14.0, 8.0, 12.0, center_mm=(0.0, -6.0, WALL_T * 0.5), segs=10, along="Y"))

    finalize_part(bracket, "NEMA17StepperLBracket", "anodized_gunmetal", uv_scale=8.0)
    return bracket
