"""p015: MG996R Standard Servo Pan U-Bracket (60 x 44 x 38 mm, 40.6x20.6 cutout + 6 mm pivot)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)


def build_part():
    # Main U-bracket base saddle (60 x 34 x 5.5 mm)
    yoke = make_box(
        "BaseSaddle", 60.0, 34.0, 5.5,
        center_mm=(0.0, 0.0, 2.75),
        fillet_mm=4.0, chamfer_z_mm=0.6, segs=8,
    )

    # Servo mounting flange wall on +Y side (60 x 6.0 x 38.0 mm)
    servo_wall = make_box(
        "ServoWall", 60.0, 6.0, 38.0,
        center_mm=(0.0, 17.0, 19.0),
        fillet_mm=2.5, chamfer_z_mm=0.6, segs=6,
    )
    bool_union(yoke, servo_wall)

    # Opposite pivot bearing support wall on -Y side (36 x 6.0 x 38.0 mm)
    pivot_wall = make_box(
        "PivotWall", 36.0, 6.0, 38.0,
        center_mm=(0.0, -17.0, 19.0),
        fillet_mm=3.0, chamfer_z_mm=0.6, segs=6,
    )
    bool_union(yoke, pivot_wall)

    # Raised circular bearing boss on opposite pivot wall (14 mm OD, centered X=10 mm to align with servo output spline)
    boss = make_cylinder("BearingBoss", 14.0, 8.5, center_mm=(10.0, -17.0, 22.0), segs=32, axis="Y", chamfer_mm=0.5)
    bool_union(yoke, boss)

    # Reinforcing side gusset ears along base-to-wall junctions
    for sx in (-25.0, 25.0):
        ear = make_box("CornerEar", 6.0, 14.0, 14.0, center_mm=(sx, 11.0, 9.0), fillet_mm=1.2, segs=4)
        bool_union(yoke, ear)

    # Standard MG996R / S3003 servo body rectangular cutout (40.6 x 20.6 mm) in +Y wall
    servo_cut = make_box(
        "ServoCutout", 40.6, 16.0, 20.6,
        center_mm=(0.0, 17.0, 22.0),
        fillet_mm=1.0, segs=4,
    )
    bool_diff(yoke, servo_cut)

    # 4 x M3 servo flange mounting holes (49.5 x 10.0 mm pattern around servo cutout)
    for mx in (-24.75, 24.75):
        for mz in (17.0, 27.0):
            h = make_cylinder("ServoM3", 3.2, 16.0, center_mm=(mx, 17.0, mz), segs=24, axis="Y")
            bool_diff(yoke, h)

    # 6.2 mm pivot bearing / M6 bushing bore on -Y wall aligned with servo output shaft
    bool_diff(yoke, make_cylinder("PivotBore", 6.2, 18.0, center_mm=(10.0, -17.0, 22.0), segs=32, axis="Y"))

    # Bottom pan-plate M3 mounting bolt circle (4 holes on 16 mm square) + center 8 mm wire port
    bool_diff(yoke, make_cylinder("CenterWire", 8.0, 12.0, center_mm=(0.0, 0.0, 2.75), segs=28))
    for bx in (-10.0, 10.0):
        for by in (-8.0, 8.0):
            bh = make_cylinder("BaseM3", 3.2, 12.0, center_mm=(bx, by, 2.75), segs=24)
            bool_diff(yoke, bh)

    # Weight-reduction slot on opposite pivot wall
    bool_diff(yoke, make_slot("PivotVent", 12.0, 6.0, 16.0, center_mm=(-7.0, -17.0, 22.0), segs=8, axis="Y", along="Z"))

    finalize_part(yoke, "MG996RServoPanUBracket", "matte_carbon_pla", uv_scale=8.0)
    return yoke
