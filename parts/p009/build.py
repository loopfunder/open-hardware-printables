"""p009: 12HP Eurorack Control Faceplate (60.6 x 128.5 x 3.2 mm, Doepfer 3U spec with pot/jack bores)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)

PLATE_W = 60.6
PLATE_H = 128.5
PLATE_T = 3.2


def build_part():
    # Exact Doepfer 3U 12HP panel body (60.6 x 128.5 x 3.2 mm)
    panel = make_box(
        "EurorackPanel", PLATE_W, PLATE_H, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=0.8, chamfer_z_mm=0.35, segs=4,
    )

    # Subtle rear stiffening side ribs (clearing the 10 mm top/bottom rail lips)
    for sx in (-26.8, 26.8):
        rib = make_box(
            "StiffenerRib", 3.2, 98.0, 2.8,
            center_mm=(sx, 0.0, PLATE_T + 1.1),
            fillet_mm=0.6, chamfer_z_mm=0.4, segs=4,
        )
        bool_union(panel, rib)

    # 4 x Doepfer M3 oblong rail-mounting slots (5.6 x 3.2 mm at +/- 61.25 mm Y, +/- 22.8 mm X)
    for sx in (-22.8, 22.8):
        for sy in (-61.25, 61.25):
            slot = make_slot("RailM3", 5.6, 3.2, 12.0, center_mm=(sx, sy, 2.0), segs=10, along="X")
            bool_diff(panel, slot)

    # 4 x 7.2 mm potentiometer / rotary encoder shaft bores (2x2 upper control section)
    for sx in (-14.0, 14.0):
        for sy in (34.0, 6.0):
            pot = make_cylinder("PotBore", 7.2, 12.0, center_mm=(sx, sy, 2.0), segs=32)
            bool_diff(panel, pot)
            # Small 2.2 mm anti-rotation index dimple beside each pot
            anti = make_cylinder("AntiRot", 2.2, 12.0, center_mm=(sx, sy - 7.5, 2.0), segs=16)
            bool_diff(panel, anti)

    # 2 x 5.2 mm LED indicator bores between upper and lower rows
    for sx in (-10.0, 10.0):
        led = make_cylinder("LEDBore", 5.2, 12.0, center_mm=(sx, -14.0, 2.0), segs=24)
        bool_diff(panel, led)

    # 6 x 6.2 mm 3.5 mm Thonkiconn / PJ398SM patch jack bores (3x2 lower patchbay)
    for sx in (-16.0, 0.0, 16.0):
        for sy in (-28.0, -45.0):
            jack = make_cylinder("JackBore", 6.2, 12.0, center_mm=(sx, sy, 2.0), segs=28)
            bool_diff(panel, jack)

    # Crisp recessed top title channel groove on front face (Z = 0 side becomes top when flipped; here Z=0 is flat back)
    groove = make_slot("TitleGroove", 34.0, 2.4, 1.2, center_mm=(0.0, 51.0, 0.0), segs=8, along="X")
    bool_diff(panel, groove)

    finalize_part(panel, "Eurorack12HPControlFaceplate", "anodized_gunmetal", uv_scale=7.0)
    return panel
